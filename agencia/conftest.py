"""Configuração compartilhada dos testes: garante que `src` seja importável
ao rodar `pytest` a partir do diretório `agencia/`.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Sprint 4: a agência não sobe sem TOKEN_INTERNO, e o estado vai para DATA_DIR.
# Os testes usam um segredo próprio e uma pasta temporária (as fixtures trocam
# DATA_DIR por uma pasta por teste), para nunca tocar em agencia/data.
import tempfile  # noqa: E402

os.environ.setdefault("TOKEN_INTERNO", "token-interno-de-teste")
os.environ.setdefault("AGENCIA_ID", "0")  # o `app` de src/main.py é criado na importação
os.environ["DATA_DIR"] = tempfile.mkdtemp(prefix="iceibank-testes-")
# Com SNS_TOPIC_ARN no shell de quem roda os testes, cada agência de teste
# tentaria publicar na nuvem de verdade. Os testes da Parte F injetam um SNS falso.
os.environ.pop("SNS_TOPIC_ARN", None)
