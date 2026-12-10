"""
Configuração central do projeto.

- Segredos (tokens, chaves, IP)   -> arquivo .env na raiz  (fora do Git)
- Preferências (nomes, clima...)  -> config/config.json    (vai para o Git)
- Arquivos gerados em execução    -> pasta dados/          (fora do Git)
"""
import json
import logging
import os
import shutil
import sys
import uuid
from pathlib import Path

from dotenv import load_dotenv

# Instalado pelo instalador (.exe)? Então o código fica só para leitura e os arquivos do usuário
# (.env, config.json, dados) vão para AppData\Local\Climatizacao Casa.
INSTALADO = getattr(sys, "frozen", False)

if INSTALADO:
    RECURSOS = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    RAIZ = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Climatizacao Casa"
else:
    RECURSOS = Path(__file__).resolve().parent.parent
    RAIZ = RECURSOS

PASTA_DADOS = RAIZ / "dados"
PASTA_ASSETS = RECURSOS / "assets"
ARQ_CONFIG = RAIZ / "config" / "config.json"
ARQ_ENV = RAIZ / ".env"

if INSTALADO:
    # primeira vez: cria a pasta do usuário com o modelo do .env e as preferências padrão
    (RAIZ / "config").mkdir(parents=True, exist_ok=True)
    for origem, destino in ((RECURSOS / "config" / "config.json", ARQ_CONFIG),
                            (RECURSOS / ".env.example", ARQ_ENV)):
        if not destino.exists() and origem.exists():
            shutil.copy(origem, destino)

ARQ_CLIENT_ID = PASTA_DADOS / "lg_client_id.txt"
ARQ_LOG = PASTA_DADOS / "climatizacao.log"
ICONE = PASTA_ASSETS / "climatizacao.ico"

PASTA_DADOS.mkdir(parents=True, exist_ok=True)
load_dotenv(ARQ_ENV)

logging.basicConfig(
    filename=str(ARQ_LOG),
    encoding="utf-8",
    level=logging.WARNING,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)


def env(nome, padrao=None, obrigatorio=False):
    valor = os.getenv(nome, padrao)
    if obrigatorio and not valor:
        raise RuntimeError(f"Faltando {nome} no arquivo .env")
    return valor


TITULO_ANTIGO, TITULO = "Climatização Casa", "ArCasa"


def preferencias():
    """Lê config/config.json (sem segredos)."""
    if not ARQ_CONFIG.exists():
        return {}
    prefs = json.loads(ARQ_CONFIG.read_text(encoding="utf-8"))
    if prefs.get("titulo") == TITULO_ANTIGO:
        # instalações antigas guardaram o nome velho: troca uma vez pelo nome novo
        prefs["titulo"] = TITULO
        try:
            ARQ_CONFIG.write_text(json.dumps(prefs, indent=2, ensure_ascii=False), encoding="utf-8")
        except OSError:
            pass
    return prefs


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
