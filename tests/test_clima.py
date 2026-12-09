import pytest

from app.dominio.clima import dica_janela, ler_previsao, tempo
from tests.conftest import PREVISAO_JSON


def test_le_previsao_do_open_meteo():
    p = ler_previsao(PREVISAO_JSON, "São José dos Campos")
    assert p.temp == 21
    assert p.desc == "Parcialmente nublado"
    assert p.detalhe == "Sensação 22° · Umidade 85%"
    assert [d.nome for d in p.dias] == ["Hoje", "Qua", "Qui", "Sex", "Sáb", "Dom", "Seg"]
    assert p.dias[0].chuva == 96


def test_formato_do_celular_mantido():
    c = ler_previsao(PREVISAO_JSON, "SJC").para_celular()
    assert set(c) == {"cidade", "icone", "temp", "desc", "det", "max", "min", "dias"}
    assert c["max"] == 30 and c["min"] == 17
    assert c["dias"][1] == {"nome": "Qua", "icone": "🌧", "max": 26, "min": 19, "chuva": 92}


def test_resposta_incompleta_da_erro():
    with pytest.raises(KeyError):
        ler_previsao({"current": {}}, "SJC")


def test_codigo_desconhecido():
    assert tempo(12345) == ("☁", "—")


@pytest.mark.parametrize("fora, dentro, esperado", [
    (33.0, [22.5, 26.0], "Fora está 8,8° mais quente"),
    (20.0, [26.5, 26.0], "Fora está 6,2° mais fresco — vale abrir a janela"),
    (25.0, [25.5], "Dentro e fora estão parecidos"),
    (None, [25.0], None),
    (25.0, [None], None),
])
def test_dica_da_janela(fora, dentro, esperado):
    assert dica_janela(fora, dentro) == esperado
