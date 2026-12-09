from app.dominio.formatos import graus, plural, resumo_ligados


def test_graus_usa_virgula_e_tira_zero():
    assert graus(22.5) == "22,5"
    assert graus(23.0) == "23"
    assert graus(23) == "23"
    assert graus(None) == "--"


def test_resumo_ligados_no_singular_e_plural():
    assert resumo_ligados(1, 2) == "1 de 2 ligado"
    assert resumo_ligados(0, 2) == "0 de 2 ligados"
    assert resumo_ligados(2, 2) == "2 de 2 ligados"
    assert plural(1, "dia") == "dia"
