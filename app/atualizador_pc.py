"""
Atualização da versão instalada no PC (Instalar-Climatizacao.exe), igual ao app do celular:
confere no GitHub se saiu instalador novo, avisa pelo ícone ❄ e instala por cima sozinho.

- Versão instalada: app/versao.py embutido no programa (ex.: 1.9)
- Versão mais nova: app/versao.py no GitHub, desde que a montagem do instalador já tenha terminado
"""
import json
import re
import sys
import tempfile
import urllib.request
from pathlib import Path

REPOSITORIO = "Endrews89/climatizacao-casa"
URL_VERSAO = "https://raw.githubusercontent.com/{repo}/master/app/versao.py"
URL_ULTIMA_MONTAGEM = ("https://api.github.com/repos/{repo}/actions/workflows/windows.yml/runs"
                       "?branch=master&per_page=1")
URL_INSTALADOR = "https://github.com/{repo}/releases/download/app-windows/Instalar-Climatizacao.exe"


def _get(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": "ClimatizacaoCasa",
                                               "Accept": "application/vnd.github+json"})
    return urllib.request.urlopen(req, timeout=timeout)


def versao_instalada():
    """Versão deste programa (a mesma do painel e do celular), ex.: '1.9'."""
    from app.versao import VERSAO
    return VERSAO


def _tupla(versao):
    try:
        return tuple(int(x) for x in str(versao).split("."))
    except ValueError:
        return (0,)


def versao_nova(repo=REPOSITORIO):
    """Devolve a versão do GitHub (ex.: '1.10') se for mais nova e o instalador dela já estiver pronto; senão, None."""
    with _get(URL_VERSAO.format(repo=repo)) as r:
        texto = r.read().decode("utf-8")
    m = re.search(r'VERSAO\s*=\s*"([^"]+)"', texto)
    if not m or _tupla(m.group(1)) <= _tupla(versao_instalada()):
        return None
    # o instalador novo leva uns minutos para ficar pronto: só avisa depois que a montagem terminou
    with _get(URL_ULTIMA_MONTAGEM.format(repo=repo)) as r:
        runs = json.load(r).get("workflow_runs", [])
    if not runs or runs[0].get("status") != "completed" or runs[0].get("conclusion") != "success":
        return None
    return m.group(1)


def baixar_instalador(repo=REPOSITORIO):
    """Baixa o instalador novo para a pasta temporária e devolve o caminho."""
    destino = Path(tempfile.gettempdir()) / "Instalar-Climatizacao.exe"
    with _get(URL_INSTALADOR.format(repo=repo), timeout=120) as r, open(destino, "wb") as f:
        while bloco := r.read(1 << 16):
            f.write(bloco)
    return destino
