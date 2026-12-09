"""Busca a previsão do tempo no Open-Meteo (grátis, sem cadastro)."""
import aiohttp

URL = ("https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
       "&current=temperature_2m,apparent_temperature,relative_humidity_2m,weather_code"
       "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max"
       "&timezone=America%2FSao_Paulo&forecast_days=7")


class OpenMeteo:
    def __init__(self, motor, lat, lon):
        self.motor, self.lat, self.lon = motor, lat, lon

    async def _buscar(self):
        async with aiohttp.ClientSession() as s:
            async with s.get(URL.format(lat=self.lat, lon=self.lon),
                             timeout=aiohttp.ClientTimeout(total=15)) as r:
                return await r.json()

    def buscar(self, cb):
        """Busca em segundo plano; cb(future) recebe o JSON cru."""
        self.motor.rodar(self._buscar(), cb)
