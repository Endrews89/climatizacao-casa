import datetime as dt

import pytest

from app.dominio import manutencao as m

HOJE = dt.date(2026, 12, 8)


# ---------- máscaras do formulário ----------
@pytest.mark.parametrize("digitado, esperado", [
    ("08122026", "08/12/2026"), ("0812", "08/12"), ("08", "08"), ("asdadasdasdada", ""),
    ("08/12/2026", "08/12/2026"), ("081220261234", "08/12/2026"), ("", ""),
])
def test_mascara_data(digitado, esperado):
    assert m.mascara_data(digitado) == esperado


@pytest.mark.parametrize("digitado, esperado", [
    ("12999998888", "(12) 99999-8888"), ("1233334444", "(12) 3333-4444"), ("12", "(12"),
    ("129", "(12) 9"), ("zxdzxczdz", ""), ("(12) 99999-88889999", "(12) 99999-8888"),
])
def test_mascara_telefone(digitado, esperado):
    assert m.mascara_telefone(digitado) == esperado


@pytest.mark.parametrize("digitado, esperado", [
    ("250", "250"), ("250,5", "250,5"), ("250,555", "250,55"), ("asdasdasdsad", ""), ("R$ 25a0,00", "250,00"),
    ("250.00", "250,00"),
])
def test_mascara_valor(digitado, esperado):
    assert m.mascara_valor(digitado) == esperado


# ---------- validação ----------
def validar(**campos):
    base = {"data": "08/12/2026", "valor": "", "profissional": "", "telefone_": "", "obs": ""}
    return m.validar_higienizacao(**{**base, **campos}, hoje=HOJE)


def test_formulario_valido():
    dados, erros = validar(valor="250,00", profissional="Clima Frio", telefone_="12999998888", obs=" ok ")
    assert erros == {}
    assert dados == {"data": HOJE, "valor": 250.0, "profissional": "Clima Frio",
                     "telefone": "(12) 99999-8888", "obs": "ok"}


def test_so_a_data_e_obrigatoria():
    dados, erros = validar()
    assert erros == {} and dados["valor"] is None


def test_campos_com_lixo_sao_recusados():
    """Caso reportado: letras na data, no valor e no telefone; número puro no nome."""
    dados, erros = validar(data="asdadasdasdada", valor="asdasdasdsad", profissional="222", telefone_="zxdzxczdz")
    assert dados is None
    assert set(erros) == {"data", "valor", "profissional", "telefone"}


@pytest.mark.parametrize("data, erro", [
    ("09/12/2026", "A data não pode ser no futuro"),
    ("31/02/2026", "Data inválida — use dd/mm/aaaa"),
    ("08/12/1990", "Confira o ano"),
])
def test_datas_invalidas(data, erro):
    assert validar(data=data)[1]["data"] == erro


@pytest.mark.parametrize("valor", ["0", "0,00", "999999"])
def test_valor_fora_da_faixa(valor):
    assert "valor" in validar(valor=valor)[1]


def test_telefone_sem_ddd():
    assert "telefone" in validar(telefone_="99998888")[1]


def test_nome_e_obs_compridos():
    erros = validar(profissional="a" * 61, obs="x" * 301)[1]
    assert set(erros) == {"profissional", "obs"}


# ---------- registros e situação ----------
def test_registrar_e_remover():
    reg = m.registrar("lg", "filtro", HOJE)
    assert m.ultima("lg", "filtro") == HOJE
    m.remover("lg", reg["registrado_em"])
    assert m.historico("lg") == []


def test_remover_de_aparelho_sem_historico_nao_quebra():
    m.remover("midea", "2026-01-01T00:00:00")


def test_situacao_por_prazo(monkeypatch):
    m.registrar("lg", "filtro", dt.date.today() - dt.timedelta(days=40))
    nivel, texto = m.situacao("lg", "filtro")
    assert nivel == "atrasada" and texto == "Atrasada há 10 dias"
    assert m.situacao("midea", "filtro") == ("sem_registro", "Sem registro")


def test_etiqueta_do_cartao():
    assert m.etiqueta("lg", filtro_sujo=True) == ("Filtro sujo (sensor)", "erro", "filtro")
    assert m.etiqueta("lg")[1] == "alerta"          # sem registro: pendente
    hoje = dt.date.today()
    m.registrar("lg", "filtro", hoje)
    m.registrar("lg", "higienizacao", hoje)
    assert m.etiqueta("lg") == ("Manutenção em dia", "ok", "escudo")


def test_moeda_valor_e_telefone():
    assert m.moeda(1250.5) == "R$ 1.250,50"
    assert m.ler_valor("R$ 1.250,50") == 1250.5
    assert m.ler_valor("") is None
    assert m.telefone("5512999998888") == "(12) 99999-8888"
    assert m.link_whatsapp("123") is None
    assert m.link_whatsapp("12999998888").startswith("https://wa.me/5512999998888?text=")
