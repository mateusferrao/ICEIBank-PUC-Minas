"""Tabela de rotas (igual ao routes.js do roteiro).

Deixo as rotas separadas dos controllers. Aqui fica só o mapa de caminho para o
handler, e a lógica fica em controllers/.
"""
from fastapi import FastAPI, Request

from .controllers import (auth_controller, bully_controller, contas_controller, protocolo_controller,
                          transferencias_controller)


async def health(request: Request) -> dict:
    """Status da agência: vetor atual do relógio vetorial e quantidade de contas."""
    estado = request.app.state
    return {
        "agencia": estado.id_agencia,
        "vetor": estado.relogio.atual(),
        "contas": estado.contas.quantidade(),
    }


def registrar_rotas(app: FastAPI) -> None:
    app.add_api_route("/health", health, methods=["GET"])

    # Autenticação (Parte F)
    app.add_api_route("/auth/login", auth_controller.login, methods=["POST"])

    # Contas (Parte C)
    app.add_api_route("/contas", contas_controller.criar_conta, methods=["POST"], status_code=201)
    app.add_api_route("/contas", contas_controller.listar_contas, methods=["GET"])
    app.add_api_route("/contas/{id}", contas_controller.consultar_saldo, methods=["GET"])
    app.add_api_route("/contas/{id}/extrato", contas_controller.extrato, methods=["GET"])
    app.add_api_route("/contas/{id}/depositar", contas_controller.depositar, methods=["POST"])
    app.add_api_route("/contas/{id}/sacar", contas_controller.sacar, methods=["POST"])
    # Sincronização offline-first (Sprint 3, Parte E)
    app.add_api_route("/contas/{id}/sincronizar", contas_controller.sincronizar, methods=["POST"])

    # Transferências (Parte D)
    app.add_api_route("/transferencias", transferencias_controller.transferir, methods=["POST"])

    # Eleição de líder - Bully (Sprint 3, Partes A e B)
    app.add_api_route("/bully/eleicao", bully_controller.eleicao, methods=["POST"])
    app.add_api_route("/bully/coordenador", bully_controller.coordenador, methods=["POST"])
    app.add_api_route("/bully/lider", bully_controller.lider, methods=["GET"])
    app.add_api_route("/bully/renunciar", bully_controller.renunciar, methods=["POST"])

    # Rotas internas do 2PC (Sprint 4): só com o x-token-interno.
    app.add_api_route("/2pc/preparar", protocolo_controller.preparar, methods=["POST"])
    app.add_api_route("/2pc/decidir", protocolo_controller.decidir, methods=["POST"])
    app.add_api_route("/2pc/status/{txId}", protocolo_controller.status, methods=["GET"])
    app.add_api_route("/2pc/coordenar", transferencias_controller.coordenar_a_requisicao, methods=["POST"])
    app.add_api_route("/2pc/transacoes", protocolo_controller.transacoes, methods=["GET"])
