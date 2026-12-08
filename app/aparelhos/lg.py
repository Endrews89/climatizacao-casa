"""LG pela API oficial ThinQ Connect (nuvem da LG)."""
import asyncio

import aiohttp
from thinqconnect import ThinQApi


class LG:
    def __init__(self, motor, token, pais, client_id):
        self.motor = motor
        self.token, self.pais, self.client_id = token, pais, client_id
        self.api = None
        self.device_id = None
        self.nome = "LG"

    async def iniciar(self):
        if self.api is None:
            self.api = ThinQApi(session=aiohttp.ClientSession(), access_token=self.token,
                                country_code=self.pais, client_id=self.client_id)
        if self.device_id is None:
            lista = await self.api.async_get_device_list()
            ac = next(d for d in lista if d["deviceInfo"]["deviceType"] == "DEVICE_AIR_CONDITIONER")
            self.device_id = ac["deviceId"]
            self.nome = ac["deviceInfo"].get("alias") or "LG"

    async def _status(self):
        await self.iniciar()
        return await self.api.async_get_device_status(self.device_id)

    async def _enviar(self, *payloads):
        """Envia um ou mais comandos em sequência e devolve o status atualizado."""
        await self.iniciar()
        for p in payloads:
            await self.api.async_post_device_control(device_id=self.device_id, payload=p)
            await asyncio.sleep(0.8)
        await asyncio.sleep(0.8)
        return await self.api.async_get_device_status(self.device_id)

    def status(self, cb):
        self.motor.rodar(self._status(), cb)

    def enviar(self, *payloads, cb):
        self.motor.rodar(self._enviar(*payloads), cb)
