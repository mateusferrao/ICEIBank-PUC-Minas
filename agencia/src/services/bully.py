"""Eleição de líder com o algoritmo de Bully (Sprint 3, Partes A e B).

Segue o roteiro (Garcia-Molina, 1982): vence sempre a agência de maior ID entre as
ativas.

1. Para eleger, a agência manda ELEICAO para todas as de ID maior.
2. Se nenhuma responde, ela vira líder e manda COORDENADOR para todas.
3. Se alguma maior responde, quem conduz é essa agência, e esta só espera o
   COORDENADOR.
4. Quem recebe ELEICAO de um ID menor responde 200 (o "OK") e começa a própria
   eleição, porque também é candidata.

O heartbeat (Parte B) roda a cada 3 s. Ele pergunta à líder conhecida se ela
continua no ar. Se ela não responde, a agência esquece essa líder e faz uma nova
eleição.

Comparado ao exemplo em Node do roteiro, a revisão do plano pediu alguns cuidados
a mais (detalhes em docs/sprint3/DECISOES.md):

- Heartbeat sem efeito colateral. Um heartbeat bem-sucedido não grava evento e não
  mexe no relógio vetorial. Só a falha vira o evento LIDER_NAO_RESPONDEU.
- Eleição inicial com atraso. O uvicorn roda o lifespan antes de abrir a porta, e
  um COORDENADOR enviado a uma agência que ainda não escuta se perderia.
- Espera com prazo. Quem recebeu OK espera o COORDENADOR por `t_coord`. Se ele não
  chega (a maior caiu no meio), faz outra eleição.
- COORDENADOR de ID menor que o meu é recusado, e eu faço a minha eleição. Um
  anúncio atrasado de um ID menor (comum na "tempestade" da subida) é ignorado se
  não for de uma época mais nova.
- O heartbeat confere se a líder ainda se diz líder. Isso evita que uma agência
  fique para sempre com uma visão diferente das outras.
- Relógio. Um `ao_enviar` por difusão, gravado no log ANTES de enviar. Assim a
  reconstrução do relógio a partir do log (main.py) continua correta.
- Época. Cada líder nova recebe um número de época (1, 2, 3...), igual em todas
  as agências. Mostra quantas lideranças já houve e ajuda a descartar anúncios
  atrasados.

Tudo roda no event loop do FastAPI. O estado (líder, época, flag) só muda entre
`await`s, então não precisa de lock.
"""
from __future__ import annotations

import asyncio
import random
from typing import Callable

import httpx

from .. import config
from . import auth_service

# Tipos de evento do Bully no log. O historico_lideranca.py usa esta mesma lista.
TIPOS_BULLY = (
    "ELEICAO_INICIADA",
    "ELEICAO_ENVIADA",
    "ELEICAO_RECEBIDA",
    "ELEICAO_SEM_COORDENADOR",
    "TORNOU_LIDER",
    "COORDENADOR_ENVIADO",
    "LIDER_ANUNCIADO",
    "COORDENADOR_REJEITADO",
    "COORDENADOR_IGNORADO",
    "LIDER_NAO_RESPONDEU",
    "LIDER_DIVERGENTE",
    "BULLY_TOKEN_RECUSADO",
)


class ServicoBully:
    def __init__(
        self,
        id_agencia: int,
        relogio,
        registro,
        *,
        urls: dict[int, str] | None = None,
        criar_cliente: Callable[[], httpx.AsyncClient] | None = None,
        timeout: float = config.BULLY_TIMEOUT_S,
        intervalo_heartbeat: float = config.BULLY_HEARTBEAT_S,
        atraso_inicial: float = config.BULLY_ATRASO_INICIAL_S,
        t_coord: float | None = None,
        epoca_inicial: int = 0,
        emitir_token: Callable[[int], str] | None = None,
    ) -> None:
        self.id = id_agencia
        self.relogio = relogio
        self.registro = registro
        self.urls = urls or {a["id"]: a["url"] for a in config.AGENCIAS}
        self._criar_cliente = criar_cliente or (lambda: httpx.AsyncClient(trust_env=False))
        self.timeout = timeout
        self.intervalo_heartbeat = intervalo_heartbeat
        self.atraso_inicial = atraso_inicial
        self.t_coord = t_coord if t_coord is not None else 2 * timeout
        self._emitir_token = emitir_token or auth_service.emitir_token_servico

        self.lider: int | None = None
        self.epoca = epoca_inicial          # maior época conhecida
        self.eleicao_em_andamento = False
        self._coordenadores_aceitos = 0     # conta os COORDENADOR aceitos (para o prazo)
        self._aguardando_coordenador = False
        self._cliente: httpx.AsyncClient | None = None
        self._tarefas: set[asyncio.Task] = set()
        self._parado = False

    # ------------------------------------------------------------------ ciclo
    async def iniciar(self) -> None:
        """Chamado no lifespan: cria o cliente HTTP e agenda a eleição inicial e o heartbeat."""
        self._cliente = self._criar_cliente()
        self._agendar(self._subida())

    async def parar(self) -> None:
        # A flag garante que nenhum laço continue depois daqui, mesmo que um
        # cancelamento se perca (o asyncio.wait_for do Python 3.11 pode engolir um
        # cancel que chega junto com o fim da operação; por isso uso asyncio.timeout).
        self._parado = True
        while self._tarefas:
            tarefas = list(self._tarefas)
            for t in tarefas:
                t.cancel()
            await asyncio.wait(tarefas, timeout=1)
        if self._cliente is not None:
            await self._cliente.aclose()
            self._cliente = None

    def _agendar(self, coro) -> asyncio.Task | None:
        if self._parado:
            coro.close()
            return None
        tarefa = asyncio.get_running_loop().create_task(coro)
        self._tarefas.add(tarefa)
        tarefa.add_done_callback(self._fim_tarefa)
        return tarefa

    def _fim_tarefa(self, tarefa: asyncio.Task) -> None:
        self._tarefas.discard(tarefa)
        if not tarefa.cancelled() and tarefa.exception() is not None:
            print(f"[Bully {self.id}] erro em tarefa: {tarefa.exception()!r}")

    async def _subida(self) -> None:
        # Espera a porta abrir (o lifespan roda antes) mais um pouco de jitter.
        await asyncio.sleep(self.atraso_inicial + random.uniform(0, self.atraso_inicial))
        await self._descobrir_epoca()
        if self.lider is None:
            await self.iniciar_eleicao()
        await self._laco_heartbeat()

    async def _laco_heartbeat(self) -> None:
        while not self._parado:
            await asyncio.sleep(self.intervalo_heartbeat)
            try:
                await self.verificar_lider()
            except Exception as erro:  # o heartbeat nunca pode morrer
                print(f"[Bully {self.id}] erro no heartbeat: {erro!r}")

    async def _descobrir_epoca(self) -> None:
        """Pergunta às outras agências (GET /bully/lider, que não mexe no relógio)
        qual é a época atual. Uma agência que acabou de subir ainda não sabe quantas
        lideranças já houve. Sem isso, ao vencer, ela anunciaria uma época repetida,
        e as agências mostrariam números diferentes."""
        async def consultar(i: int) -> int:
            try:
                async with asyncio.timeout(self.timeout):
                    r = await self._cliente.get(f"{self.urls[i]}/bully/lider", timeout=self.timeout)
                epoca = r.json().get("epoca", 0) if r.status_code == 200 else 0
                return epoca if isinstance(epoca, int) else 0
            except (httpx.HTTPError, asyncio.TimeoutError, ValueError):
                return 0
        outras = [i for i in self.urls if i != self.id]
        epocas = await asyncio.gather(*(consultar(i) for i in outras))
        self.epoca = max([self.epoca, *epocas])

    # ------------------------------------------------------------- consultas
    def estado(self) -> dict:
        return {
            "idAgencia": self.id,
            "liderAtual": self.lider,
            "epoca": self.epoca,
            "emEleicao": self.eleicao_em_andamento or self._aguardando_coordenador,
        }

    # -------------------------------------------------------------- eleição
    async def iniciar_eleicao(self) -> None:
        if self.eleicao_em_andamento:
            return
        self.eleicao_em_andamento = True
        coordenadores_antes = self._coordenadores_aceitos
        try:
            self.registro.registrar(
                "ELEICAO_INICIADA", self.relogio.evento_local(), {"idAgencia": self.id, "epoca": self.epoca}
            )
            maiores = sorted(i for i in self.urls if i > self.id)
            alguem_respondeu = False
            if maiores:
                vetor_envio = self.relogio.ao_enviar()
                self.registro.registrar(
                    "ELEICAO_ENVIADA", vetor_envio, {"de": self.id, "para": maiores, "epoca": self.epoca}
                )
                corpo = {"origemId": self.id, "vetorEnvio": vetor_envio, "epoca": self.epoca}
                respostas = await asyncio.gather(
                    *(self._post(i, "/bully/eleicao", corpo) for i in maiores)
                )
                alguem_respondeu = any(r is not None for r in respostas)
        finally:
            self.eleicao_em_andamento = False

        if not alguem_respondeu:
            await self._tornar_me_lider()
        elif self._coordenadores_aceitos == coordenadores_antes:
            # Uma maior respondeu: é ela quem conduz. Fico esperando o anúncio dela.
            self._agendar(self._vigiar_coordenador(coordenadores_antes))

    async def _vigiar_coordenador(self, coordenadores_antes: int) -> None:
        self._aguardando_coordenador = True
        try:
            await asyncio.sleep(self.t_coord)
        finally:
            self._aguardando_coordenador = False
        if self._coordenadores_aceitos == coordenadores_antes:
            self.registro.registrar(
                "ELEICAO_SEM_COORDENADOR", self.relogio.evento_local(),
                {"agencia": self.id, "esperouSegundos": self.t_coord},
            )
            await self.iniciar_eleicao()

    async def _tornar_me_lider(self) -> None:
        self.epoca += 1
        self.lider = self.id
        self.registro.registrar(
            "TORNOU_LIDER", self.relogio.evento_local(), {"idAgencia": self.id, "epoca": self.epoca}
        )
        outras = sorted(i for i in self.urls if i != self.id)
        vetor_envio = self.relogio.ao_enviar()
        self.registro.registrar(
            "COORDENADOR_ENVIADO", vetor_envio, {"liderId": self.id, "para": outras, "epoca": self.epoca}
        )
        corpo = {"liderId": self.id, "vetorEnvio": vetor_envio, "epoca": self.epoca}
        await asyncio.gather(*(self._post(i, "/bully/coordenador", corpo) for i in outras))

    # --------------------------------------------------- mensagens recebidas
    def receber_eleicao(self, origem_id: int, vetor_recebido: list[int], epoca: int) -> dict:
        vetor = self.relogio.ao_receber(vetor_recebido)
        self.epoca = max(self.epoca, epoca)
        self.registro.registrar("ELEICAO_RECEBIDA", vetor, {"de": origem_id, "minhaId": self.id})
        # O 200 desta resposta é o "OK". Também sou candidata, então faço a minha
        # eleição, agendada para não segurar a resposta.
        self._agendar(self.iniciar_eleicao())
        return {"ok": True, **self.estado()}

    def receber_coordenador(self, lider_id: int, vetor_recebido: list[int], epoca: int) -> dict:
        vetor = self.relogio.ao_receber(vetor_recebido)
        detalhes = {"liderId": lider_id, "agencia": self.id, "epoca": epoca}

        if lider_id < self.id:
            # Estou viva e tenho ID maior: esse anúncio fere o Bully. Recuso e elejo.
            # Guardo a época dele, para o meu próximo anúncio ser de uma época mais nova.
            self.epoca = max(self.epoca, epoca)
            self.registro.registrar("COORDENADOR_REJEITADO", vetor, {**detalhes, "motivo": "id menor que o meu"})
            self._agendar(self.iniciar_eleicao())
            return {"aceito": False, **self.estado()}

        if self.lider is not None and lider_id < self.lider and epoca <= self.epoca:
            # Anúncio atrasado de um ID menor que a líder atual, sem época mais nova.
            self.registro.registrar("COORDENADOR_IGNORADO", vetor, {**detalhes, "liderAtual": self.lider})
            return {"aceito": False, **self.estado()}

        self.lider = lider_id
        self.epoca = max(self.epoca, epoca)
        self._coordenadores_aceitos += 1
        self.registro.registrar("LIDER_ANUNCIADO", vetor, detalhes)
        return {"aceito": True, **self.estado()}

    # ------------------------------------------------------------ heartbeat
    async def verificar_lider(self) -> None:
        if self.eleicao_em_andamento or self._aguardando_coordenador:
            return
        lider = self.lider
        if lider is None:
            await self.iniciar_eleicao()
            return
        if lider == self.id:
            # O roteiro diz que a líder não verifica nada. O E2E mostrou um caso que
            # isso deixa passar: a líder congela (pausa do processo, sem cair), as
            # outras elegem outra, e quando ela volta continua se achando líder, sem
            # ninguém avisá-la. Então a líder também pergunta às outras (GET, sem
            # mexer no relógio) e, se alguma conhece uma líder diferente numa época
            # mais nova, ela se candidata de novo.
            await self._conferir_minha_lideranca()
            return

        try:
            async with asyncio.timeout(self.timeout):
                resposta = await self._cliente.get(f"{self.urls[lider]}/bully/lider", timeout=self.timeout)
            resposta.raise_for_status()
            visao = resposta.json().get("liderAtual")
        except (httpx.HTTPError, asyncio.TimeoutError, ValueError) as erro:
            if self.lider != lider:
                return  # a líder mudou enquanto eu esperava a resposta
            self.registro.registrar(
                "LIDER_NAO_RESPONDEU", self.relogio.evento_local(),
                {"liderAtual": lider, "agencia": self.id, "erro": type(erro).__name__},
            )
            self.lider = None
            await self.iniciar_eleicao()
            return

        # A líder respondeu (caminho normal: nada é registrado, AC-HB).
        if visao is not None and visao != lider and self.lider == lider:
            self.registro.registrar(
                "LIDER_DIVERGENTE", self.relogio.evento_local(),
                {"agencia": self.id, "euAchava": lider, "elaDiz": visao},
            )
            await self.iniciar_eleicao()

    async def _conferir_minha_lideranca(self) -> None:
        async def visao(i: int) -> dict | None:
            try:
                async with asyncio.timeout(self.timeout):
                    r = await self._cliente.get(f"{self.urls[i]}/bully/lider", timeout=self.timeout)
                return r.json() if r.status_code == 200 else None
            except (httpx.HTTPError, asyncio.TimeoutError, ValueError):
                return None
        outras = [i for i in self.urls if i != self.id]
        for i, v in zip(outras, await asyncio.gather(*(visao(i) for i in outras))):
            if not v or self.lider != self.id:
                continue
            outra_lider, epoca = v.get("liderAtual"), v.get("epoca", 0)
            # Só uma época MAIOR prova que houve uma eleição sem mim. Uma seguidora
            # com visão errada na mesma época é corrigida pelo heartbeat dela.
            if outra_lider is not None and outra_lider != self.id and isinstance(epoca, int) and epoca > self.epoca:
                self.registro.registrar(
                    "LIDER_DIVERGENTE", self.relogio.evento_local(),
                    {"agencia": self.id, "euAchava": self.id, "elaDiz": outra_lider, "fonte": i, "epocaDela": epoca},
                )
                self.epoca = max(self.epoca, epoca)
                self.lider = None
                await self.iniciar_eleicao()
                return

    # -------------------------------------------------------------- envio
    async def _post(self, destino: int, caminho: str, corpo: dict) -> dict | None:
        """POST com token de serviço. Devolve o JSON da resposta, ou None se a
        agência não respondeu a tempo (fora do ar)."""
        token = self._emitir_token(self.id)
        try:
            async with asyncio.timeout(self.timeout):
                resposta = await self._cliente.post(
                    f"{self.urls[destino]}{caminho}", json=corpo,
                    headers={"Authorization": f"Bearer {token}"}, timeout=self.timeout,
                )
        except (httpx.HTTPError, asyncio.TimeoutError):
            return None
        if resposta.status_code in (401, 403):
            # A agência está viva, mas recusou o token (JWT_SECRET diferente?). Conta
            # como "respondeu", para não virar duas líderes, e deixa o problema no log.
            self.registro.registrar(
                "BULLY_TOKEN_RECUSADO", self.relogio.evento_local(),
                {"destino": destino, "caminho": caminho, "status": resposta.status_code},
            )
            return {}
        if resposta.status_code >= 400:
            return {}
        try:
            return resposta.json()
        except ValueError:
            return {}
