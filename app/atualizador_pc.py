"""
Atualização da versão instalada no PC (Instalar-Climatizacao.exe), igual ao app do celular:
confere no GitHub se saiu instalador novo, avisa pelo ícone ❄ e instala por cima sozinho.

- Versão instalada: lida do versao.ini que o instalador grava na pasta do programa (ex.: 1.0.3)
- Versão mais nova: número da última montagem com sucesso da receita "Instalador Windows" no GitHub
"""
import configparser
import json
import sys
import tempfile
import urllib.request
from pathlib import Path

REPOSITORIO = "Endrews89/climatizacao-casa"
URL_RUNS = ("https://api.github.com/repos/{repo}/actions/workflows/windows.yml/runs"
            "?status=success&branch=master&per_page=1")
URL_INSTALADOR = "https://github.com/{repo}/releases/download/app-windows/Instalar-Climatizacao.exe"


def _get(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": "ClimatizacaoCasa",
                                               "Accept": "application/vnd.github+json"})
    return urllib.request.urlopen(req, timeout=timeout)


def versao_instalada():
    """Ex.: '1.0.3', ou None se não for a versão instalada."""
    ini = Path(sys.executable).parent / "versao.ini"
    if not ini.exists():
        return None
    cp = configparser.ConfigParser()
    cp.read(ini, encoding="utf-8")
    return cp.get("app", "versao", fallback=None)


def _numero(versao):
    try:
        return int(str(versao).rsplit(".", 1)[-1])
    except (ValueError, TypeError):
        return 0


def versao_nova(repo=REPOSITORIO):
    """Devolve a versão mais nova (ex.: '1.0.5') se for mais nova que a instalada; senão, None."""
    atual = versao_instalada()
    if atual is None:
        return None
    with _get(URL_RUNS.format(repo=repo)) as r:
        runs = json.load(r).get("workflow_runs", [])
    if not runs:
        return None
    ultima = runs[0]["run_number"]
    return f"1.0.{ultima}" if ultima > _numero(atual) else None


def baixar_instalador(repo=REPOSITORIO):
    """Baixa o instalador novo para a pasta temporária e devolve o caminho."""
    destino = Path(tempfile.gettempdir()) / "Instalar-Climatizacao.exe"
    with _get(URL_INSTALADOR.format(repo=repo), timeout=120) as r, open(destino, "wb") as f:
        while bloco := r.read(1 << 16):
            f.write(bloco)
    return destino
