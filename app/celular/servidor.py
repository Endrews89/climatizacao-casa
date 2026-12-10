"""
Servidor do celular: um pequeno site servido pelo próprio painel, na rede Wi-Fi de casa.

O site não fala com os ares diretamente: ele lê o estado que o painel publica e manda
os comandos para o painel executar. Assim existe uma única conexão com o Midea
(ele só aceita uma por vez) e as duas telas ficam sempre iguais.
"""
import asyncio
import datetime as dt
import json
import logging
import socket
import time
from pathlib import Path

from aiohttp import web

from app.dominio import manutencao
from app.dominio.contas import ErroConta

PASTA_STATIC = Path(__file__).resolve().parent / "static"
PORTA_PADRAO = 8080
COOKIE = "arcasa_sessao"
COOKIE_DIAS = 365


def ip_local():
    """IP do PC na rede de casa (ex.: 192.168.1.50)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))  # não envia nada, só descobre a placa de rede usada
            return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"


class ServidorCelular:
    """estado: dicionário publicado pelo painel. ao_comando(cmd) e ao_cadastro(nome): chamados na thread da rede.

    contas: app.dominio.contas.Contas. Com contas, /api/estado e /api/comando exigem login.
    (contas=None só nos testes e para quem desligar o login de propósito.)
    """

    def __init__(self, motor, porta=PORTA_PADRAO, ao_comando=None, contas=None, ao_cadastro=None,
                 ao_mudar_contas=None, ao_mudar_manutencao=None):
        self.motor, self.porta = motor, porta
        self.estado = {}
        self.ao_comando = ao_comando
        self.contas = contas
        self.ao_cadastro = ao_cadastro
        self.ao_mudar_contas = ao_mudar_contas   # o Admin mexeu nas contas pelo celular: o PC atualiza a janela
        self.ao_mudar_manutencao = ao_mudar_manutencao   # registro novo pelo celular: o PC atualiza as etiquetas
        self.endereco = f"http://{ip_local()}:{porta}"
        self.vistos = {}               # ip do celular -> último acesso

    def conectados(self, segundos=10):
        """Quantos aparelhos abriram a tela do celular nos últimos segundos."""
        limite = time.time() - segundos
        return sum(1 for t in list(self.vistos.values()) if t >= limite)

    def iniciar(self):
        self.motor.rodar(self._iniciar(), self._ao_iniciar)

    def _ao_iniciar(self, fut):
        if fut.exception():
            logging.warning("Servidor do celular não iniciou (porta %s): %s", self.porta, fut.exception())

    def criar_app(self):
        app = web.Application()
        app.router.add_get("/", self._pagina)
        app.router.add_get("/api/estado", self._estado)
        app.router.add_post("/api/comando", self._comando)
        app.router.add_get("/api/sessao", self._sessao)
        app.router.add_post("/api/cadastro", self._cadastro)
        app.router.add_post("/api/entrar", self._entrar)
        app.router.add_post("/api/sair", self._sair)
        app.router.add_get("/api/manutencao", self._ver_manutencao)
        app.router.add_post("/api/manutencao", self._mudar_manutencao)
        app.router.add_get("/api/contas", self._listar_contas)
        app.router.add_post("/api/contas", self._mudar_conta)
        app.router.add_static("/static/", PASTA_STATIC)
        app.router.add_get("/manifest.webmanifest", self._manifesto)
        app.router.add_get("/sw.js", self._service_worker)
        return app

    async def _iniciar(self):
        runner = web.AppRunner(self.criar_app(), access_log=None)
        await runner.setup()
        await web.TCPSite(runner, "0.0.0.0", self.porta).start()

    async def _pagina(self, _req):
        return web.FileResponse(PASTA_STATIC / "index.html", headers={"Cache-Control": "no-cache"})

    async def _manifesto(self, _req):
        return web.FileResponse(PASTA_STATIC / "manifest.webmanifest",
                                headers={"Content-Type": "application/manifest+json"})

    async def _service_worker(self, _req):
        return web.FileResponse(PASTA_STATIC / "sw.js", headers={"Content-Type": "text/javascript",
                                                                   "Cache-Control": "no-cache"})

    # ---------- login ----------
    def _usuario(self, req):
        return self.contas.sessao(req.cookies.get(COOKIE)) if self.contas else None

    def _liberado(self, req):
        """Com contas ligadas, só entra quem tem sessão válida (sem sessão não vê nem controla nada)."""
        return not self.contas or self._usuario(req) is not None

    @staticmethod
    def _negado():
        return web.json_response({"ok": False, "erro": "login"}, status=401)

    @staticmethod
    async def _ler_json(req):
        try:
            corpo = await req.json()
        except (json.JSONDecodeError, UnicodeDecodeError):
            return None
        return corpo if isinstance(corpo, dict) else None

    async def _sessao(self, req):
        ligado = self.contas is not None
        usuario = self._usuario(req)
        return web.json_response({"login": ligado, "usuario": usuario,
                                  "admin": bool(usuario and self.contas.e_admin(usuario)),
                                  "primeira_vez": ligado and not self.contas.tem_conta_aprovada()},
                                 headers={"Cache-Control": "no-store"})

    # ---------- manutenção (filtro e higienização) ----------
    def _ar(self, i):
        """(chave, cômodo) do ar número i, ou None."""
        ares = self.estado.get("ares") or []
        if isinstance(i, bool) or not isinstance(i, int) or not 0 <= i < len(ares):
            return None
        return ares[i].get("chave"), ares[i].get("comodo", "")

    async def _ver_manutencao(self, req):
        if not self._liberado(req):
            return self._negado()
        try:
            ar = self._ar(int(req.query.get("i", "")))
        except ValueError:
            ar = None
        if not ar or not ar[0]:
            return web.json_response({"ok": False, "erro": "Ar não encontrado"}, status=404)
        ficha = await asyncio.get_running_loop().run_in_executor(None, manutencao.ficha, ar[0], ar[1])
        return web.json_response({"ok": True, "comodo": ar[1], "admin": bool(self._admin(req)) if self.contas else True,
                                  **ficha}, headers={"Cache-Control": "no-store"})

    async def _mudar_manutencao(self, req):
        if not self._liberado(req):
            return self._negado()
        dados = await self._ler_json(req)
        ar = self._ar(dados.get("i")) if dados else None
        if not ar or not ar[0]:
            return web.json_response({"ok": False, "erro": "Ar não encontrado"}, status=404)
        chave, acao = ar[0], dados.get("acao")
        if acao == "filtro_hoje":
            manutencao.registrar(chave, "filtro")
        elif acao == "higienizacao":
            campos = [str(dados.get(c, "") or "") for c in ("data", "valor", "profissional", "telefone", "obs")]
            validos, erros = manutencao.validar_higienizacao(*campos)
            if erros:
                return web.json_response({"ok": False, "erros": erros, "erro": "Confira os campos"}, status=400)
            manutencao.registrar(chave, "higienizacao", validos["data"], validos["valor"], validos["profissional"],
                                 validos["telefone"], validos["obs"])
        elif acao == "remover":
            if self.contas and not self._admin(req):
                return web.json_response({"ok": False, "erro": "Só o Admin apaga registros"}, status=403)
            manutencao.remover(chave, str(dados.get("registrado_em", "")))
        else:
            return web.json_response({"ok": False, "erro": "Pedido inválido"}, status=400)
        if self.ao_mudar_manutencao:
            self.ao_mudar_manutencao()
        ficha = manutencao.ficha(chave, ar[1])
        return web.json_response({"ok": True, "comodo": ar[1], **ficha})

    # ---------- contas (só o Admin) ----------
    def _admin(self, req):
        usuario = self._usuario(req)
        return usuario if usuario and self.contas.e_admin(usuario) else None

    async def _listar_contas(self, req):
        if not self.contas or not self._admin(req):
            return web.json_response({"ok": False, "erro": "Só o Admin vê as contas"}, status=403)
        return web.json_response({"ok": True, "contas": self.contas.usuarios()},
                                 headers={"Cache-Control": "no-store"})

    async def _mudar_conta(self, req):
        if not self.contas or not self._admin(req):
            return web.json_response({"ok": False, "erro": "Só o Admin mexe nas contas"}, status=403)
        dados = await self._ler_json(req)
        if dados is None or not isinstance(dados.get("nome"), str):
            return web.json_response({"ok": False, "erro": "Pedido inválido"}, status=400)
        acao, nome = dados.get("acao"), dados["nome"]
        try:
            if acao == "aprovar":
                self.contas.aprovar(nome)
            elif acao == "remover":
                self.contas.remover(nome)
            elif acao == "admin":
                self.contas.definir_admin(nome, bool(dados.get("valor")))
            else:
                return web.json_response({"ok": False, "erro": "Pedido inválido"}, status=400)
        except ErroConta as e:
            return web.json_response({"ok": False, "erro": str(e)}, status=400)
        if self.ao_mudar_contas:
            self.ao_mudar_contas()
        return web.json_response({"ok": True, "contas": self.contas.usuarios()})

    async def _cadastro(self, req):
        dados = await self._ler_json(req)
        if not self.contas or dados is None:
            return web.json_response({"ok": False, "erro": "Cadastro indisponível"}, status=400)
        nome, senha = str(dados.get("nome", "")), str(dados.get("senha", ""))
        try:
            await asyncio.get_running_loop().run_in_executor(None, self.contas.cadastrar, nome, senha)
        except ErroConta as e:
            return web.json_response({"ok": False, "erro": str(e)}, status=400)
        if self.ao_cadastro:
            self.ao_cadastro(" ".join(nome.split()))
        return web.json_response({"ok": True})

    async def _entrar(self, req):
        dados = await self._ler_json(req)
        if not self.contas or dados is None:
            return web.json_response({"ok": False, "erro": "Login indisponível"}, status=400)
        nome, senha = str(dados.get("nome", "")), str(dados.get("senha", ""))
        try:   # conferir a senha leva ~0,2 s de propósito: roda fora do loop para não travar o servidor
            token = await asyncio.get_running_loop().run_in_executor(
                None, self.contas.entrar, nome, senha, req.remote or "")
        except ErroConta as e:
            return web.json_response({"ok": False, "erro": str(e)}, status=401)
        r = web.json_response({"ok": True, "usuario": self.contas.sessao(token)})
        r.set_cookie(COOKIE, token, max_age=COOKIE_DIAS * 86400, httponly=True, samesite="Strict", path="/")
        return r

    async def _sair(self, req):
        if self.contas:
            self.contas.sair(req.cookies.get(COOKIE))
        r = web.json_response({"ok": True})
        r.del_cookie(COOKIE, path="/")
        return r

    # ---------- estado e comandos ----------
    async def _estado(self, req):
        if not self._liberado(req):
            return self._negado()
        self.vistos[req.remote] = time.time()
        corpo = {**self.estado, "hora": dt.datetime.now().strftime("%H:%M:%S")}
        if self.contas and self._admin(req):   # só o Admin recebe o número de cadastros esperando
            corpo["pendentes"] = len(self.contas.pendentes())
        return web.json_response(corpo, headers={"Cache-Control": "no-store"})

    async def _comando(self, req):
        if not self._liberado(req):
            return self._negado()
        cmd = await self._ler_json(req)
        if cmd is None or "acao" not in cmd:
            return web.json_response({"ok": False, "erro": "comando inválido"}, status=400)
        if self.ao_comando:
            self.ao_comando(cmd)
        return web.json_response({"ok": True})
