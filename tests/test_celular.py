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


# ---------- login ----------
def rodar_com_contas(teste, tmp_path, aprovar=True):
    from app.dominio.contas import Contas

    async def principal():
        contas = Contas(tmp_path / "usuarios.json")
        if aprovar:
            contas.cadastrar("Endrews", "Segredo@123")
            contas.aprovar("Endrews")
        cadastros, comandos = [], []
        servidor = ServidorCelular(motor=None, contas=contas, ao_comando=comandos.append,
                                   ao_cadastro=cadastros.append)
        servidor.estado = {"ares": []}
        async with TestClient(TestServer(servidor.criar_app())) as cliente:
            await teste(cliente, cadastros, comandos)
    asyncio.run(principal())


def test_com_conta_aprovada_a_api_pede_login(tmp_path):
    async def teste(cliente, _, comandos):
        assert (await cliente.get("/api/estado")).status == 401
        assert (await cliente.post("/api/comando", json={"acao": "ligar_todos"})).status == 401
        assert comandos == []
        sessao = await (await cliente.get("/api/sessao")).json()
        assert sessao["login"] is True and sessao["primeira_vez"] is False
        assert (await cliente.get("/")).status == 200   # a página abre, para mostrar a tela de login
    rodar_com_contas(teste, tmp_path)


def test_login_libera_e_sair_bloqueia_de_novo(tmp_path):
    async def teste(cliente, _, comandos):
        r = await cliente.post("/api/entrar", json={"nome": "Endrews", "senha": "Segredo@123"})
        assert r.status == 200 and "httponly" in r.headers["Set-Cookie"].lower()
        assert (await cliente.get("/api/estado")).status == 200
        assert (await cliente.post("/api/comando", json={"acao": "ligar_todos"})).status == 200
        assert comandos == [{"acao": "ligar_todos"}]
        assert (await (await cliente.get("/api/sessao")).json())["usuario"] == "Endrews"
        await cliente.post("/api/sair", json={})
        assert (await cliente.get("/api/estado")).status == 401
    rodar_com_contas(teste, tmp_path)


def test_senha_errada_nao_entra(tmp_path):
    async def teste(cliente, *_):
        r = await cliente.post("/api/entrar", json={"nome": "Endrews", "senha": "errada!!"})
        assert r.status == 401 and (await r.json())["erro"] == "Nome ou senha incorretos"
        assert (await cliente.get("/api/estado")).status == 401
    rodar_com_contas(teste, tmp_path)


def test_cadastro_avisa_o_painel(tmp_path):
    async def teste(cliente, cadastros, _):
        r = await cliente.post("/api/cadastro", json={"nome": " Carla ", "senha": "Segredo@123"})
        assert r.status == 200 and cadastros == ["Carla"]
        r = await cliente.post("/api/cadastro", json={"nome": "Carla", "senha": "123"})
        assert r.status == 400 and "senha" in (await r.json())["erro"]
        assert (await cliente.get("/api/estado")).status == 401   # sem login não vê nada, nem no 1º acesso
        sessao = await (await cliente.get("/api/sessao")).json()
        assert sessao == {"login": True, "usuario": None, "admin": False, "primeira_vez": True}
    rodar_com_contas(teste, tmp_path, aprovar=False)


# ---------- Admin pelo celular ----------
async def entrar(cliente, nome, senha="Segredo@123"):
    r = await cliente.post("/api/entrar", json={"nome": nome, "senha": senha})
    assert r.status == 200


def test_admin_ve_pendentes_e_aprova_pelo_celular(tmp_path):
    from app.dominio.contas import Contas

    async def principal():
        contas = Contas(tmp_path / "usuarios.json")
        for nome in ("Endrews", "Carla"):
            contas.cadastrar(nome, "Segredo@123")
            contas.aprovar(nome)
        contas.cadastrar("Visita", "Segredo@123")
        mudou = []
        servidor = ServidorCelular(motor=None, contas=contas, ao_mudar_contas=lambda: mudou.append(1))
        servidor.estado = {"ares": []}
        async with TestClient(TestServer(servidor.criar_app())) as admin, \
                TestClient(TestServer(servidor.criar_app())) as comum:
            await entrar(admin, "Endrews")
            await entrar(comum, "Carla")
            # o Admin vê o número de cadastros esperando; a conta comum não
            assert (await (await admin.get("/api/estado")).json())["pendentes"] == 1
            assert "pendentes" not in await (await comum.get("/api/estado")).json()
            assert (await (await admin.get("/api/sessao")).json())["admin"] is True
            assert (await (await comum.get("/api/sessao")).json())["admin"] is False
            # conta comum não lista nem mexe em contas
            assert (await comum.get("/api/contas")).status == 403
            assert (await comum.post("/api/contas", json={"acao": "aprovar", "nome": "Visita"})).status == 403
            # o Admin aprova
            r = await admin.post("/api/contas", json={"acao": "aprovar", "nome": "Visita"})
            assert r.status == 200 and mudou == [1]
            assert all(c["aprovado"] for c in (await r.json())["contas"])
            # e não consegue tirar o próprio cargo sendo o único Admin
            r = await admin.post("/api/contas", json={"acao": "admin", "nome": "Endrews", "valor": False})
            assert r.status == 400 and "Admin" in (await r.json())["erro"]
            # remover a Carla derruba o celular dela na hora
            assert (await admin.post("/api/contas", json={"acao": "remover", "nome": "Carla"})).status == 200
            assert (await comum.get("/api/estado")).status == 401
            assert (await admin.post("/api/contas", json={"acao": "apagar_tudo", "nome": "x"})).status == 400
    asyncio.run(principal())


# ---------- manutenção pelo celular ----------
def test_manutencao_pelo_celular(tmp_path):
    from app.dominio.contas import Contas

    async def principal():
        contas = Contas(tmp_path / "usuarios.json")
        for nome in ("Endrews", "Carla"):
            contas.cadastrar(nome, "Segredo@123")
            contas.aprovar(nome)
        mudou = []
        servidor = ServidorCelular(motor=None, contas=contas, ao_mudar_manutencao=lambda: mudou.append(1))
        servidor.estado = {"ares": [{"i": 0, "chave": "midea", "comodo": "Escritório"}]}
        async with TestClient(TestServer(servidor.criar_app())) as admin, \
                TestClient(TestServer(servidor.criar_app())) as comum, \
                TestClient(TestServer(servidor.criar_app())) as anonimo:
            await entrar(admin, "Endrews")
            await entrar(comum, "Carla")
            assert (await anonimo.get("/api/manutencao?i=0")).status == 401
            assert (await comum.get("/api/manutencao?i=9")).status == 404
            ficha = await (await comum.get("/api/manutencao?i=0")).json()
            assert [it["tipo"] for it in ficha["itens"]] == ["filtro", "higienizacao"]
            assert ficha["historico"] == [] and ficha["admin"] is False
            # "Fiz hoje" no filtro
            r = await comum.post("/api/manutencao", json={"i": 0, "acao": "filtro_hoje"})
            assert r.status == 200 and mudou == [1]
            assert (await r.json())["itens"][0]["nivel"] == "ok"
            # higienização com lixo: erros por campo, nada salvo
            r = await comum.post("/api/manutencao", json={"i": 0, "acao": "higienizacao", "data": "asdadasdasdada",
                                                         "valor": "asd", "profissional": "222", "telefone": "zx"})
            assert r.status == 400 and set((await r.json())["erros"]) == {"data", "valor", "profissional", "telefone"}
            # higienização válida
            r = await comum.post("/api/manutencao", json={"i": 0, "acao": "higienizacao", "data": "01/12/2026",
                                                         "valor": "250,00", "profissional": "Clima Frio",
                                                         "telefone": "12999998888"})
            corpo = await r.json()
            assert r.status == 200 and corpo["total"] == "R$ 250,00"
            registro = next(h for h in corpo["historico"] if h["tipo"] == "higienizacao")
            assert registro["whatsapp"].startswith("https://wa.me/5512999998888")
            # só o Admin apaga
            pedido = {"i": 0, "acao": "remover", "registrado_em": registro["registrado_em"]}
            assert (await comum.post("/api/manutencao", json=pedido)).status == 403
            r = await admin.post("/api/manutencao", json=pedido)
            assert r.status == 200 and all(h["tipo"] != "higienizacao" for h in (await r.json())["historico"])
    asyncio.run(principal())
