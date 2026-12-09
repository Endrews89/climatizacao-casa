"""
Servidor do celular: um pequeno site servido pelo próprio painel, na rede Wi-Fi de casa.

O site não fala com os ares diretamente: ele lê o estado que o painel publica e manda
os comandos para o painel executar. Assim existe uma única conexão com o Midea
(ele só aceita uma por vez) e as duas telas ficam sempre iguais.
"""
import datetime as dt
import json
import logging
import socket
import time
from pathlib import Path

from aiohttp import web

PASTA_STATIC = Path(__file__).resolve().parent / "static"
PORTA_PADRAO = 8080


def ip_local():
    """IP do PC na rede de casa (ex.: 192.168.1.50)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))  # não envia nada, só descobre a placa de rede usada
            return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"


class ServidorCelular:
    """estado: dicionário publicado pelo painel. ao_comando(cmd): chamado na thread da rede."""

    def __init__(self, motor, porta=PORTA_PADRAO, ao_comando=None):
        self.motor, self.porta = motor, porta
        self.estado = {}
        self.ao_comando = ao_comando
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

    async def _estado(self, req):
        self.vistos[req.remote] = time.time()
        corpo = {**self.estado, "hora": dt.datetime.now().strftime("%H:%M:%S")}
        return web.json_response(corpo, headers={"Cache-Control": "no-store"})

    async def _comando(self, req):
        try:
            cmd = await req.json()
        except (json.JSONDecodeError, UnicodeDecodeError):
            return web.json_response({"ok": False, "erro": "comando inválido"}, status=400)
        if not isinstance(cmd, dict) or "acao" not in cmd:
            return web.json_response({"ok": False, "erro": "comando inválido"}, status=400)
        if self.ao_comando:
            self.ao_comando(cmd)
        return web.json_response({"ok": True})
