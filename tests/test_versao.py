import re
from pathlib import Path

from app.servicos import atualizador

RAIZ = Path(__file__).resolve().parent.parent


def test_primeira_linha_do_versao_py_no_formato_que_o_instalador_e_o_android_leem():
    primeira = (RAIZ / "app" / "versao.py").read_text(encoding="utf-8").splitlines()[0]
    assert re.fullmatch(r'VERSAO = "\d+\.\d+(\.\d+)?"', primeira)


def test_comparacao_de_versoes():
    assert atualizador._tupla("1.10") > atualizador._tupla("1.9")
    assert atualizador._tupla("2.0") > atualizador._tupla("1.99")
    assert atualizador._tupla("abc") == (0,)


def test_nome_antigo_vira_arcasa(tmp_path, monkeypatch):
    import json

    from app import config
    arquivo = tmp_path / "config.json"
    arquivo.write_text(json.dumps({"titulo": "Climatização Casa", "clima": {"cidade": "SJC"}}), encoding="utf-8")
    monkeypatch.setattr(config, "ARQ_CONFIG", arquivo)
    assert config.preferencias()["titulo"] == "ArCasa"
    salvo = json.loads(arquivo.read_text(encoding="utf-8"))
    assert salvo == {"titulo": "ArCasa", "clima": {"cidade": "SJC"}}
