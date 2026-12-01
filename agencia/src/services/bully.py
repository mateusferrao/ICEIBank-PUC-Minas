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

Funcionalidade adicional (decisão D23): renúncia da líder. Um operador pede, a
líder deixa a liderança e passa N segundos recusando-a. Enquanto recusa, ela é uma
exceção deliberada ao Bully: responde ELEICAO com "não sou candidata" (ok=false),
não faz a própria eleição e aceita COORDENADOR de ID menor. As outras percebem pelo
heartbeat e elegem a maior entre elas. No fim do prazo, ela volta a ser candidata,
faz uma eleição e, como tem o maior ID, retoma a liderança numa época nova.

Tudo roda no event loop do FastAPI. O estado (líder, época, flag) só muda entre
`await`s, então não precisa de lock.
"""
from __future__ import annotations

import asyncio
import random
from datetime import datetime, timezone
from typing import Callable

import httpx

from .. import config


# Tipos de evento do Bully no log. O historico_lideranca.py usa esta mesma lista.
TIPOS_BULLY = (
    "ELEICAO_INICIADA",
    "ELEICAO_ENVIADA",
    "ELEICAO_RECEBIDA",
    "ELEICAO_SEM_COORDENADOR",
    "TORNOU_LIDER",
    "LIDER_REANUNCIADO",
    "COORDENADOR_ENVIADO",
    "LIDER_ANUNCIADO",
    "COORDENADOR_REJEITADO",
    "COORDENADOR_IGNORADO",
    "LIDER_NAO_RESPONDEU",
    "LIDER_DIVERGENTE",
    "BULLY_TOKEN_RECUSADO",
    "LIDER_RENUNCIOU",
    "RENUNCIA_DETECTADA",
    "RENUNCIA_ENCERRADA",
    "RENUNCIA_RESTAURADA",
    "LIDER_ADOTADO",
)


class RenunciaRecusada(Exception):
    """Pedido de renúncia que não pode ser atendido agora (vira 409 ou 429)."""

    def __init__(self, status: int, mensagem: str, tentar_em: float | None = None) -> None:
        super().__init__(mensagem)
        self.status = status
        self.mensagem = mensagem
        self.tentar_em = tentar_em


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
        token_interno: Callable[[], str] | None = None,
        renuncia_s: float = config.BULLY_RENUNCIA_S,
        intervalo_renuncia_s: float = config.BULLY_RENUNCIA_INTERVALO_S,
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
        self._token_interno = token_interno or config.token_interno
        # Sprint 4: o coordenador do 2PC troca isto (renúncia espera a votação).
        self.votacao_aberta: Callable[[], bool] = lambda: False

        self.lider: int | None = None
        # Duas épocas: a maior que esta agência já viu (para o próximo anúncio dela
        # ser mais novo) e a da líder atual (para recusar anúncios atrasados).
        self.epoca = epoca_inicial
        self.epoca_lider = 0
        self.eleicao_em_andamento = False
        self._coordenadores_aceitos = 0     # conta os COORDENADOR aceitos (para o prazo)
        self._aguardando_coordenador = 0    # quantas esperas por COORDENADOR estão ativas
        self._recusas_token = 0             # recusas seguidas do token interno
        self._eleicao_bloqueada_ate = 0.0   # backoff depois de recusas
        self._cliente: httpx.AsyncClient | None = None
        self._tarefas: set[asyncio.Task] = set()
        self._parado = False
        # Renúncia (D23): até quando (relógio do loop) esta agência recusa a
        # liderança, e a partir de quando aceita um novo pedido (cooldown).
        self.renuncia_s = renuncia_s
        self.intervalo_renuncia_s = intervalo_renuncia_s
        self._recusa_ate: float | None = None
        self._proxima_renuncia = 0.0
        self._renuncia_n = 0              # identifica a renúncia em curso (para o timer)
        self._restaurar: tuple[float, float] | None = None   # (resta, resta_cooldown) lidos do log

    # ------------------------------------------------------------------ ciclo
    async def iniciar(self) -> None:
        """Chamado no lifespan: cria o cliente HTTP e agenda a eleição inicial e o heartbeat."""
        if self._cliente is not None:
            return
        self._cliente = self._criar_cliente()
        if self._restaurar is not None:
            resta, resta_cooldown = self._restaurar
            agora = asyncio.get_running_loop().time()
            self._proxima_renuncia = agora + resta_cooldown
            if resta > 0:
                self._recusa_ate = agora + resta
                self._renuncia_n += 1
                self.registro.registrar("RENUNCIA_RESTAURADA", self.relogio.evento_local(),
                                        {"idAgencia": self.id, "restaSegundos": round(resta, 1)})
                self._agendar(self._fim_da_renuncia(self._renuncia_n, resta))
            self._restaurar = None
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
        try:
            await self._descobrir_epoca()
            if self.lider is None:
                await self.iniciar_eleicao()
        except Exception as erro:  # um erro aqui não pode matar o heartbeat
            print(f"[Bully {self.id}] erro na eleição inicial: {erro!r}")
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
        outras = [i for i in self.urls if i != self.id]
        visoes = await asyncio.gather(*(self._ler_lider(i) for i in outras))
        epocas = [v["epoca"] for v in visoes if v and isinstance(v.get("epoca"), int)]
        self.epoca = max([self.epoca, *epocas])

    async def _ler_lider(self, i: int) -> dict | None:
        """GET /bully/lider de outra agência (não mexe no relógio de ninguém).
        Devolve o JSON se for um dict válido, ou None se ela não respondeu."""
        try:
            async with asyncio.timeout(self.timeout):
                r = await self._cliente.get(f"{self.urls[i]}/bully/lider", timeout=self.timeout)
            dados = r.json() if r.status_code == 200 else None
        except (httpx.HTTPError, asyncio.TimeoutError, ValueError):
            return None
        return dados if isinstance(dados, dict) else None

    # ------------------------------------------------------------- consultas
    def restaurar_renuncia(self, hora_parede: str, recusa_s: float) -> None:
        """Chamado na criação da app com o último LIDER_RENUNCIOU do log: uma agência
        que reinicia no meio da renúncia continua recusando pelo tempo que falta, e o
        cooldown também continua (revisão da Fase 5). Aplicado em iniciar()."""
        try:
            passado = (datetime.now(timezone.utc) - datetime.fromisoformat(hora_parede)).total_seconds()
        except (TypeError, ValueError):
            return
        resta = float(recusa_s) - passado
        if resta + self.intervalo_renuncia_s > 0:
            self._restaurar = (resta, resta + self.intervalo_renuncia_s)

    def recusando(self) -> bool:
        return self._recusa_ate is not None

    def estado(self) -> dict:
        restante = None
        if self._recusa_ate is not None:
            restante = round(max(0.0, self._recusa_ate - asyncio.get_running_loop().time()), 1)
        return {
            "idAgencia": self.id,
            "liderAtual": self.lider,
            "epoca": self.epoca_lider,
            "emEleicao": self.eleicao_em_andamento or self._aguardando_coordenador > 0,
            "recusandoLideranca": self._recusa_ate is not None,
            "recusaRestanteSegundos": restante,
            "prazoRenunciaSegundos": self.renuncia_s,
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
                # ok=false: a agência está viva, mas renunciou e não é candidata.
                alguem_respondeu = any(r is not None and r.get("ok") is not False for r in respostas)
        finally:
            self.eleicao_em_andamento = False

        if self._coordenadores_aceitos != coordenadores_antes and self.lider is not None and self.lider > self.id:
            return  # uma maior se anunciou enquanto eu esperava as respostas
        if not alguem_respondeu:
            if self.recusando():
                return  # renunciei: espero o COORDENADOR de quem assumir
            await self._tornar_me_lider()
        elif self._coordenadores_aceitos == coordenadores_antes:
            # Uma maior respondeu: é ela quem conduz. Fico esperando o anúncio dela.
            self._agendar(self._vigiar_coordenador(coordenadores_antes))

    async def _vigiar_coordenador(self, coordenadores_antes: int) -> None:
        # Espera até `t_coord`, mas termina assim que um COORDENADOR é aceito.
        # Esperar sempre o prazo inteiro deixaria a agência "em eleição" (e sem
        # heartbeat) por até 2 s depois de a líder nova já ter se anunciado.
        self._aguardando_coordenador += 1
        limite = asyncio.get_running_loop().time() + self.t_coord
        try:
            while (self._coordenadores_aceitos == coordenadores_antes
                   and asyncio.get_running_loop().time() < limite):
                await asyncio.sleep(min(0.05, self.t_coord / 10))
        finally:
            self._aguardando_coordenador -= 1
        if self._coordenadores_aceitos == coordenadores_antes:
            self.registro.registrar(
                "ELEICAO_SEM_COORDENADOR", self.relogio.evento_local(),
                {"agencia": self.id, "esperouSegundos": self.t_coord},
            )
            await self.iniciar_eleicao()

    async def _tornar_me_lider(self) -> None:
        if self.recusando():
            return
        # Já sou a líder e não existe época mais nova: só reanuncio, na mesma época
        # (por exemplo, a resposta a uma agência que acabou de subir). Senão, é uma
        # liderança nova, numa época maior que todas as que esta agência já viu.
        reanuncio = self.lider == self.id and self.epoca == self.epoca_lider
        if not reanuncio:
            self.epoca += 1
            self.epoca_lider = self.epoca
        self.lider = self.id
        # TORNOU_LIDER só quando começa uma liderança nova (época nova). O
        # reanúncio da mesma liderança tem outro nome, para o histórico contar certo.
        self.registro.registrar(
            "LIDER_REANUNCIADO" if reanuncio else "TORNOU_LIDER", self.relogio.evento_local(),
            {"idAgencia": self.id, "epoca": self.epoca_lider},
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
        if self.recusando():
            # Renúncia: viva, mas não candidata. Não faço a minha eleição.
            self.registro.registrar("ELEICAO_RECEBIDA", vetor,
                                    {"de": origem_id, "minhaId": self.id, "recusandoLideranca": True})
            return {"ok": False, **self.estado()}
        self.registro.registrar("ELEICAO_RECEBIDA", vetor, {"de": origem_id, "minhaId": self.id})
        # O 200 desta resposta é o "OK". Também sou candidata, então faço a minha
        # eleição, agendada para não segurar a resposta.
        self._agendar(self.iniciar_eleicao())
        return {"ok": True, **self.estado()}

    def receber_coordenador(self, lider_id: int, vetor_recebido: list[int], epoca: int) -> dict:
        vetor = self.relogio.ao_receber(vetor_recebido)
        detalhes = {"liderId": lider_id, "agencia": self.id, "epoca": epoca}

        if lider_id < self.id and not self.recusando():
            # Estou viva e tenho ID maior: esse anúncio fere o Bully. Recuso e elejo.
            # Guardo a época dele, para o meu próximo anúncio ser de uma época mais nova.
            self.epoca = max(self.epoca, epoca)
            self.registro.registrar("COORDENADOR_REJEITADO", vetor, {**detalhes, "motivo": "id menor que o meu"})
            self._agendar(self.iniciar_eleicao())
            return {"aceito": False, **self.estado()}

        # Renunciando, aceito COORDENADOR de ID menor só de uma época mais nova que a
        # da última líder que conheci (um anúncio atrasado da mesma época não vale).
        atrasado = epoca < self.epoca_lider or (
            self.recusando() and lider_id < self.id and self.lider != lider_id and epoca <= self.epoca_lider)
        empate_menor = epoca == self.epoca_lider and self.lider is not None and lider_id < self.lider
        if atrasado or empate_menor:
            # Anúncio de uma época mais velha que a da líder atual (chegou atrasado,
            # por exemplo de uma agência que já caiu), ou da mesma época com ID menor.
            self.registro.registrar("COORDENADOR_IGNORADO", vetor, {**detalhes, "liderAtual": self.lider,
                                                                     "epocaLider": self.epoca_lider})
            return {"aceito": False, **self.estado()}

        self.lider = lider_id
        self.epoca_lider = epoca
        self.epoca = max(self.epoca, epoca)
        self._coordenadores_aceitos += 1
        self.registro.registrar("LIDER_ANUNCIADO", vetor, detalhes)
        return {"aceito": True, **self.estado()}

    # ------------------------------------------------------------ heartbeat
    async def verificar_lider(self) -> None:
        if self.eleicao_em_andamento or self._aguardando_coordenador > 0:
            return
        lider = self.lider
        if lider is None:
            if self.recusando():
                await self._seguir_quem_assumiu()  # renunciei: quem elege são as outras
                return
            if asyncio.get_running_loop().time() < self._eleicao_bloqueada_ate:
                return  # backoff: as outras estão recusando o meu token
            await self.iniciar_eleicao()
            return
        if lider == self.id:
            # O roteiro diz que a líder não verifica nada. Os testes mostraram dois
            # casos que isso deixa passar, e nos dois ficariam duas líderes para sempre:
            # 1. a líder congela (pausa do processo, sem cair), as outras elegem outra,
            #    e quando ela volta continua se achando líder, sem ninguém avisá-la;
            # 2. duas agências se declaram líderes na mesma época e o anúncio da maior
            #    se perde.
            # Por isso a líder também pergunta às outras (GET, sem mexer no relógio).
            await self._conferir_minha_lideranca()
            return

        try:
            async with asyncio.timeout(self.timeout):
                resposta = await self._cliente.get(f"{self.urls[lider]}/bully/lider", timeout=self.timeout)
            resposta.raise_for_status()
            dados = resposta.json()
            visao = dados.get("liderAtual") if isinstance(dados, dict) else None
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

        if isinstance(dados, dict) and dados.get("recusandoLideranca") and self.lider == lider:
            # A líder renunciou (D23): ela está viva, mas não lidera mais.
            self.registro.registrar(
                "RENUNCIA_DETECTADA", self.relogio.evento_local(), {"agencia": self.id, "liderAtual": lider},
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
        outras = [i for i in self.urls if i != self.id]
        visoes = dict(zip(outras, await asyncio.gather(*(self._ler_lider(i) for i in outras))))
        if self.lider != self.id:
            return  # a liderança mudou enquanto eu perguntava
        # Caso 2: existe uma agência de ID maior viva. Pelo Bully, ela é quem deveria
        # liderar, então chamo a eleição (ela responde OK e se anuncia).
        # Uma maior que renunciou (D23) não conta: ela recusa a liderança por um tempo.
        maior_viva = next((i for i in outras if i > self.id and visoes[i] is not None
                           and not visoes[i].get("recusandoLideranca")), None)
        # Caso 1: alguém conhece uma liderança numa época MAIOR que a minha, prova de
        # que houve uma eleição sem mim.
        mais_nova = next((i for i in outras if visoes[i] and isinstance(visoes[i].get("epoca"), int)
                          and visoes[i]["epoca"] > self.epoca_lider
                          and visoes[i].get("liderAtual") not in (None, self.id)), None)
        fonte = maior_viva if maior_viva is not None else mais_nova
        if fonte is None:
            return
        v = visoes[fonte]
        self.registro.registrar(
            "LIDER_DIVERGENTE", self.relogio.evento_local(),
            {"agencia": self.id, "euAchava": self.id, "elaDiz": v.get("liderAtual"), "fonte": fonte,
             "epocaDela": v.get("epoca"), "motivo": "agencia maior viva" if fonte == maior_viva else "epoca mais nova"},
        )
        if isinstance(v.get("epoca"), int):
            self.epoca = max(self.epoca, v["epoca"])
        self.lider = None
        await self.iniciar_eleicao()

    # ------------------------------------------------------------- renúncia
    async def _seguir_quem_assumiu(self) -> None:
        """Renunciando e sem líder conhecida (o COORDENADOR de quem assumiu pode ter
        se perdido): pergunto às outras. Adoto a líder de época mais nova que elas
        conhecem e guardo a maior época vista, para no fim do prazo não repetir uma
        época já usada. Se nenhuma outra responde, encerro a renúncia antes: sem
        ninguém para assumir, recusar só deixaria o sistema sem líder."""
        outras = [i for i in self.urls if i != self.id]
        visoes = dict(zip(outras, await asyncio.gather(*(self._ler_lider(i) for i in outras))))
        if not self.recusando() or self.lider is not None:
            return
        vivas = {i: v for i, v in visoes.items() if v is not None}
        if not vivas:
            self._recusa_ate = None
            self._renuncia_n += 1  # o timer da renúncia não vale mais
            self.registro.registrar("RENUNCIA_ENCERRADA", self.relogio.evento_local(),
                                    {"idAgencia": self.id, "motivo": "nenhuma outra agência no ar"})
            await self.iniciar_eleicao()
            return
        epocas = [v["epoca"] for v in vivas.values() if isinstance(v.get("epoca"), int)]
        self.epoca = max([self.epoca, *epocas])
        melhor = max((v for v in vivas.values() if isinstance(v.get("liderAtual"), int)
                      and v["liderAtual"] != self.id and isinstance(v.get("epoca"), int)
                      and v["epoca"] > self.epoca_lider),
                     key=lambda v: v["epoca"], default=None)
        if melhor is not None:
            self.lider = melhor["liderAtual"]
            self.epoca_lider = melhor["epoca"]
            self._coordenadores_aceitos += 1
            self.registro.registrar("LIDER_ADOTADO", self.relogio.evento_local(),
                                    {"agencia": self.id, "liderId": self.lider, "epoca": self.epoca_lider,
                                     "fonte": melhor.get("idAgencia")})

    async def renunciar(self, operador: str) -> dict:
        """A líder deixa a liderança e recusa ser eleita por `renuncia_s` segundos."""
        agora = asyncio.get_running_loop().time()
        if self.lider != self.id or self.recusando():
            raise RenunciaRecusada(409, f"A agência {self.id} não é a líder agora (líder: {self.lider}). "
                                        "Peça a renúncia à agência líder.")
        if self.votacao_aberta():
            raise RenunciaRecusada(409, "Há uma transferência em votação (2PC) coordenada por esta agência. "
                                        "Tente de novo em instantes.", tentar_em=2)
        if agora < self._proxima_renuncia:
            falta = self._proxima_renuncia - agora
            raise RenunciaRecusada(429, f"A agência {self.id} renunciou há pouco. Tente de novo em {falta:.0f} s.",
                                   tentar_em=falta)
        outras = [i for i in self.urls if i != self.id]
        visoes = await asyncio.gather(*(self._ler_lider(i) for i in outras))
        if self.lider != self.id or self.recusando():
            raise RenunciaRecusada(409, f"A liderança mudou durante o pedido (líder: {self.lider}).")
        if self.votacao_aberta():
            raise RenunciaRecusada(409, "Uma transferência entrou em votação durante o pedido. Tente de novo.",
                                   tentar_em=2)
        candidatas = [i for i, v in zip(outras, visoes) if v is not None and not v.get("recusandoLideranca")]
        if not candidatas:
            raise RenunciaRecusada(409, "Nenhuma outra agência no ar pode assumir: a renúncia deixaria o "
                                        "sistema sem líder. Pedido recusado.")
        epoca = self.epoca_lider
        agora = asyncio.get_running_loop().time()  # de novo: o await acima pode ter levado até 1 s
        self._recusa_ate = agora + self.renuncia_s
        self._proxima_renuncia = self._recusa_ate + self.intervalo_renuncia_s
        self._renuncia_n += 1
        self.lider = None
        self.registro.registrar(
            "LIDER_RENUNCIOU", self.relogio.evento_local(),
            {"idAgencia": self.id, "epoca": epoca, "recusaSegundos": self.renuncia_s,
             "operador": operador, "candidatas": candidatas},
        )
        self._agendar(self._fim_da_renuncia(self._renuncia_n, self.renuncia_s))
        return {
            "mensagem": f"A Agência {self.id} renunciou à liderança da época {epoca}. As outras elegem a "
                        f"nova líder pelo heartbeat; em {self.renuncia_s:g} s a Agência {self.id} volta a ser "
                        "candidata.",
            "recusaSegundos": self.renuncia_s,
            "candidatas": candidatas,
            **self.estado(),
        }

    async def _fim_da_renuncia(self, numero: int, espera: float) -> None:
        await asyncio.sleep(espera)
        if numero != self._renuncia_n or not self.recusando():
            return  # a renúncia já foi encerrada por outro caminho
        self._recusa_ate = None
        self.registro.registrar(
            "RENUNCIA_ENCERRADA", self.relogio.evento_local(), {"idAgencia": self.id, "liderAtual": self.lider},
        )
        # Antes de me candidatar, pergunto a época atual: se algum anúncio se perdeu,
        # eu não conheço a época de quem assumiu e repetiria um número já usado.
        await self._descobrir_epoca()
        await self.iniciar_eleicao()

    # -------------------------------------------------------------- envio
    async def _post(self, destino: int, caminho: str, corpo: dict) -> dict | None:
        """POST com o token interno (Sprint 4, x-token-interno). Devolve o JSON da
        resposta, ou None se a agência não respondeu a tempo (fora do ar)."""
        token = self._token_interno()
        try:
            async with asyncio.timeout(self.timeout):
                resposta = await self._cliente.post(
                    f"{self.urls[destino]}{caminho}", json=corpo,
                    headers={"x-token-interno": token}, timeout=self.timeout,
                )
        except (httpx.HTTPError, asyncio.TimeoutError):
            return None
        if resposta.status_code in (401, 403):
            # A agência está viva, mas recusou o token (TOKEN_INTERNO diferente entre
            # as agências?). Conta como "respondeu", para não virar duas
            # líderes, deixa o problema no log e espera cada vez mais antes de tentar
            # outra eleição (backoff), para não ficar em laço.
            self._recusas_token += 1
            espera = min(30.0, self.intervalo_heartbeat * 2 ** self._recusas_token)
            self._eleicao_bloqueada_ate = asyncio.get_running_loop().time() + espera
            self.registro.registrar(
                "BULLY_TOKEN_RECUSADO", self.relogio.evento_local(),
                {"destino": destino, "caminho": caminho, "status": resposta.status_code,
                 "proximaTentativaEmSegundos": round(espera, 1)},
            )
            return {}
        self._recusas_token = 0
        if resposta.status_code >= 400:
            return {}
        try:
            return resposta.json()
        except ValueError:
            return {}
