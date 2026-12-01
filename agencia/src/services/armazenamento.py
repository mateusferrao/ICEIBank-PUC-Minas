"""Estado durável da agência (Sprint 4, Parte A).

Tudo o que precisa sobreviver a uma queda fica em UM arquivo por agência,
`estado-agencia-N.json`, dentro de DATA_DIR (no Docker, o volume /dados):
- contas: saldo, reservado, dono e o vetor da conta;
- coordenacoes: as transações 2PC que esta agência coordena;
- participacoes: as promessas (votos) desta agência como participante;
- idempotencia: as respostas já dadas a cada Idempotency-Key concluída;
- outbox: eventos de comprovante que ainda precisam ir para a nuvem (Parte F).

Por que um arquivo só: uma mudança de saldo e a mudança do estado da transação
são gravadas juntas, ou nenhuma das duas é (seção 5.2 do roteiro).

Gravação atômica: escreve num arquivo temporário, força a ida para o disco
(fsync), troca o nome para o definitivo (os.replace é atômico) e faz fsync da
pasta, para a troca de nome também ficar no disco. Se a agência cair no meio,
sobra o arquivo antigo inteiro ou o novo inteiro, nunca um pela metade.

Se a gravação falhar (disco cheio, permissão), a agência não pode continuar com
o estado em memória diferente do disco: ela registra o erro e cai (os._exit),
e o reinício recarrega o último estado gravado.
"""
from __future__ import annotations

import json
import os
import sys
from typing import Callable

_PASTA_PADRAO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data")


def diretorio_dados() -> str:
    """Pasta dos arquivos duráveis (estado, log de eventos, marcadores de falha).

    Lida na hora da chamada, não na importação: os testes trocam DATA_DIR por uma
    pasta temporária, e o Docker define DATA_DIR=/dados."""
    return os.path.abspath(os.environ.get("DATA_DIR") or _PASTA_PADRAO)


def _cair(mensagem: str) -> None:
    print(mensagem, file=sys.stderr, flush=True)
    os._exit(1)


class EstadoDuravel:
    def __init__(self, id_agencia: int, pasta: str | None = None,
                 ao_falhar_gravacao: Callable[[str], None] | None = None) -> None:
        self.id_agencia = id_agencia
        self.pasta = pasta or diretorio_dados()
        os.makedirs(self.pasta, exist_ok=True)
        self.caminho = os.path.join(self.pasta, f"estado-agencia-{id_agencia}.json")
        self._temporario = os.path.join(self.pasta, f"estado-agencia-{id_agencia}.json.tmp")
        self._ao_falhar_gravacao = ao_falhar_gravacao or _cair
        self.contas: dict[int, dict] = {}
        self.coordenacoes: dict[str, dict] = {}
        self.participacoes: dict[str, dict] = {}
        self.idempotencia: dict[str, dict] = {}
        self.outbox: dict[str, dict] = {}
        # Eventos de log da última gravação, gravados junto com ela: se a agência
        # cair entre salvar() e escrever o log, eles são escritos ao subir
        # (salvar_com_log e recuperar_log; auditoria final, bug 5).
        self.log_pendente: list[dict] = []
        self.carregar()

    def carregar(self) -> None:
        """Lê o arquivo. Só é chamado no construtor: ContaRepository e Idempotencia
        guardam referências para estes dicionários, então eles não podem ser
        trocados depois."""
        if not os.path.exists(self.caminho):
            return
        with open(self.caminho, encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
        # JSON só tem chave texto: o id da conta volta a ser int (senão obter(0)
        # não acharia a conta "0" depois de um reinício).
        self.contas = {int(k): v for k, v in dados.get("contas", {}).items()}
        self.coordenacoes = dict(dados.get("coordenacoes", {}))
        self.participacoes = dict(dados.get("participacoes", {}))
        self.idempotencia = dict(dados.get("idempotencia", {}))
        self.outbox = dict(dados.get("outbox", {}))
        self.log_pendente = list(dados.get("logPendente", []))

    def salvar(self) -> None:
        dados = {
            "contas": {str(k): v for k, v in self.contas.items()},
            "coordenacoes": self.coordenacoes,
            "participacoes": self.participacoes,
            "idempotencia": self.idempotencia,
            "outbox": self.outbox,
            "logPendente": self.log_pendente,
        }
        try:
            # ensure_ascii (padrão): o arquivo fica só com ASCII, e um texto estranho
            # vindo de um cliente (por exemplo, um caractere UTF-16 solto) não
            # impede a gravação.
            texto = json.dumps(dados)
            with open(self._temporario, "wb") as arquivo:
                arquivo.write(texto.encode("ascii"))  # write do Python grava tudo (sem escrita curta)
                arquivo.flush()
                os.fsync(arquivo.fileno())
            os.replace(self._temporario, self.caminho)
            if os.name != "nt":  # no Windows não dá para abrir uma pasta para fsync
                fd_pasta = os.open(self.pasta, os.O_RDONLY)
                try:
                    os.fsync(fd_pasta)
                finally:
                    os.close(fd_pasta)
        except Exception as erro:  # noqa: BLE001
            # Só o tipo e a mensagem do sistema, nunca o repr: o repr de alguns erros
            # traria o estado inteiro (saldos, donos) para o log.
            self._ao_falhar_gravacao(
                f"[Agência {self.id_agencia}] FALHA AO GRAVAR O ESTADO ({type(erro).__name__}: "
                f"{getattr(erro, 'strerror', None) or 'ver o tipo do erro'}): "
                "a agência vai cair para não seguir com memória e disco diferentes."
            )

    def salvar_com_log(self, registro, eventos: list[tuple[str, list[int], dict]]) -> None:
        """Grava o estado e, em seguida, escreve `eventos` no log. Os eventos vão
        junto na gravação: se a agência cair antes de escrever o log, o
        recuperar_log da subida os escreve (o extrato vem do log)."""
        self.log_pendente = [{"tipo": t, "timestampVetorial": v, "detalhes": d} for t, v, d in eventos]
        self.salvar()
        for tipo, vetor, detalhes in eventos:
            registro.registrar(tipo, vetor, detalhes)
        self.log_pendente = []  # já estão no log; a próxima gravação limpa o disco

    def recuperar_log(self, registro) -> int:
        """Na subida: escreve os eventos da última gravação que não chegaram ao log."""
        if not self.log_pendente:
            return 0
        no_log = {(e.get("tipo"), tuple(e.get("timestampVetorial") or ())) for e in registro.ler_eventos()}
        faltando = [e for e in self.log_pendente
                    if (e["tipo"], tuple(e["timestampVetorial"])) not in no_log]
        for e in faltando:
            registro.registrar(e["tipo"], e["timestampVetorial"], e["detalhes"])
        self.log_pendente = []
        self.salvar()
        return len(faltando)

    def vetores(self) -> list[list[int]]:
        """Todos os vetores guardados no estado (contas e registros do 2PC), para
        o relógio não voltar atrás num reinício (DECISOES, regra T3)."""
        achados: list[list[int]] = []
        for conta in self.contas.values():
            if conta.get("vetor"):
                achados.append(conta["vetor"])
        for registro in list(self.coordenacoes.values()) + list(self.participacoes.values()):
            for chave in ("vetor", "vetorDecisao"):
                if registro.get(chave):
                    achados.append(registro[chave])
            for p in registro.get("participantes") or []:  # reentregas que não foram para o log
                if p.get("vetorEnvio"):
                    achados.append(p["vetorEnvio"])
        return achados
