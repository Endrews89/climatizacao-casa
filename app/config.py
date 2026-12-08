"""
Configuração central do projeto.

- Segredos (tokens, chaves, IP)   -> arquivo .env na raiz  (fora do Git)
- Preferências (nomes, clima...)  -> config/config.json    (vai para o Git)
- Arquivos gerados em execução    -> pasta dados/          (fora do Git)
"""
import json
import logging
import os
import uuid
from pathlib import Path

from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parent.parent
PASTA_DADOS = RAIZ / "dados"
PASTA_ASSETS = RAIZ / "assets"
ARQ_CONFIG = RAIZ / "config" / "config.json"
ARQ_ENV = RAIZ / ".env"

ARQ_CLIENT_ID = PASTA_DADOS / "lg_client_id.txt"
ARQ_POS_WIDGET = PASTA_DADOS / "widget_posicao.json"
ARQ_LOG = PASTA_DADOS / "climatizacao.log"
ICONE = PASTA_ASSETS / "climatizacao.ico"

PASTA_DADOS.mkdir(exist_ok=True)
load_dotenv(ARQ_ENV)

logging.basicConfig(
    filename=str(ARQ_LOG),
    level=logging.WARNING,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)


def env(nome, padrao=None, obrigatorio=False):
    valor = os.getenv(nome, padrao)
    if obrigatorio and not valor:
        raise RuntimeError(f"Faltando {nome} no arquivo .env")
    return valor


def preferencias():
    """Lê config/config.json (sem segredos)."""
    if ARQ_CONFIG.exists():
        return json.loads(ARQ_CONFIG.read_text(encoding="utf-8"))
    return {}


def lg_config():
    """None se a LG não estiver configurada no .env."""
    token = env("LG_TOKEN")
    if not token:
        return None
    return {"token": token, "pais": env("LG_PAIS", "BR"), "client_id": lg_client_id()}


def midea_config():
    """None se o Midea não estiver configurado no .env."""
    if not env("MIDEA_TOKEN") or not env("MIDEA_KEY"):
        return None
    return {
        "device_id": int(env("MIDEA_DEVICE_ID", obrigatorio=True)),
        "ip": env("MIDEA_IP", obrigatorio=True),
        "porta": int(env("MIDEA_PORTA", "6444")),
        "token": env("MIDEA_TOKEN"),
        "key": env("MIDEA_KEY"),
        "modelo": env("MIDEA_MODELO", "00000Q1D"),
        "subtipo": int(env("MIDEA_SUBTIPO", "44204")),
    }


def lg_client_id():
    """A LG pede um ID fixo por instalação; é gerado uma vez e guardado em dados/."""
    if ARQ_CLIENT_ID.exists():
        return ARQ_CLIENT_ID.read_text().strip()
    novo = str(uuid.uuid4())
    ARQ_CLIENT_ID.write_text(novo)
    return novo
