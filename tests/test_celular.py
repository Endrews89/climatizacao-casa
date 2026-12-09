import asyncio

from aiohttp.test_utils import TestClient, TestServer

from app.celular.estado import montar_estado
from app.celular.servidor import ServidorCelular
from app.controle.ar_lg import ControladorLG
from app.controle.casa import Casa
from app.controle.clima import ControladorClima
from tests.conftest import PREVISAO_JSON, STATUS_LG, ClimaFalso, LGFalso


def casa_e_clima(agenda):
    lg = LGFalso(STATUS_LG)
    casa = Casa([ControladorLG(lg, "Sala", "🛋", agenda)], agenda)
    casa.atualizar_ares()
    lg.responder()
    clima = ControladorClima(ClimaFalso(PREVISAO_JSON), "SJC", agenda)
    clima.atualizar()
    agenda.avancar()
    return casa, clima


def test_estado_tem_os_campos_que_o_app_android_le(agenda):
    casa, clima = casa_e_clima(agenda)
    e = montar_estado("ArCasa", "1.9", casa, clima, [("Manutenção em dia", "ok", "escudo")])
    assert set(e) == {"titulo", "clima", "timer", "timer_ativo", "versao", "sync", "ares"}
    a = e["ares"][0]
    # campos usados pelo widget do Android (WidgetClima.java): não podem sumir
    for campo in ("ligado", "icone", "comodo", "pill", "alvo", "ambiente", "marca", "i"):
        assert campo in a
    assert a["marca"] == "LG ThinQ" and a["ligado"] is True and a["alvo"] == 23.0
    assert a["modos"] == [["frio", "floco", "Frio"], ["vent", "vent", "Ventilar"], ["desum", "gota", "Desumid."]]
    assert a["extras"][0] == ["swing", "swing", "Swing", True]
    assert a["manut"][0] == "Manutenção em dia"
    assert e["clima"]["temp"] == 21


def test_estado_sem_previsao(agenda):
    casa, _ = casa_e_clima(agenda)
    clima = ControladorClima(ClimaFalso(erro=RuntimeError("off")), "SJC", agenda)
    clima.atualizar()
    agenda.avancar()
    assert clima.falhou
    assert montar_estado("ArCasa", "1.9", casa, clima, [("", "ok", "escudo")])["clima"] is None


def rodar(teste):
    async def principal():
        recebidos = []
        servidor = ServidorCelular(motor=None, ao_comando=recebidos.append)
        servidor.estado = {"titulo": "ArCasa", "ares": []}
        async with TestClient(TestServer(servidor.criar_app())) as cliente:
            await teste(cliente, servidor, recebidos)
    asyncio.run(principal())


def test_api_estado_inclui_a_hora_e_conta_o_celular():
    async def teste(cliente, servidor, _):
        r = await cliente.get("/api/estado")
        corpo = await r.json()
        assert r.status == 200 and corpo["titulo"] == "ArCasa" and len(corpo["hora"]) == 8
        assert servidor.conectados() == 1
    rodar(teste)


def test_api_comando_repassa_para_o_painel():
    async def teste(cliente, _, recebidos):
        r = await cliente.post("/api/comando", json={"acao": "ligar", "i": 0, "valor": True})
        assert r.status == 200 and recebidos == [{"acao": "ligar", "i": 0, "valor": True}]
    rodar(teste)


def test_api_comando_recusa_lixo():
    async def teste(cliente, _, recebidos):
        for corpo in ("não é json", "[1, 2]", '{"i": 0}'):
            r = await cliente.post("/api/comando", data=corpo)
            assert r.status == 400
        assert recebidos == []
    rodar(teste)


def test_pagina_e_arquivos_do_app():
    async def teste(cliente, *_):
        assert (await cliente.get("/")).status == 200
        assert (await cliente.get("/manifest.webmanifest")).status == 200
        assert (await cliente.get("/sw.js")).status == 200
    rodar(teste)
