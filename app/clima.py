"""Previsão do tempo pelo Open-Meteo (grátis, sem cadastro)."""
import aiohttp

URL = ("https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
       "&current=temperature_2m,apparent_temperature,relative_humidity_2m,weather_code"
       "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max"
       "&timezone=America%2FSao_Paulo&forecast_days=7")

# código de tempo WMO -> (ícone, descrição)
TEMPO = {
    0: ("☀", "Céu limpo"), 1: ("🌤", "Poucas nuvens"), 2: ("⛅", "Parcialmente nublado"),
    3: ("☁", "Nublado"), 45: ("🌫", "Neblina"), 48: ("🌫", "Neblina"),
    51: ("🌦", "Garoa fraca"), 53: ("🌦", "Garoa"), 55: ("🌦", "Garoa forte"),
    61: ("🌧", "Chuva fraca"), 63: ("🌧", "Chuva"), 65: ("🌧", "Chuva forte"),
    80: ("🌦", "Pancadas de chuva"), 81: ("🌧", "Pancadas de chuva"), 82: ("⛈", "Chuva muito forte"),
    95: ("⛈", "Trovoadas"), 96: ("⛈", "Trovoadas com granizo"), 99: ("⛈", "Trovoadas com granizo"),
}


def tempo(cod):
    return TEMPO.get(cod, ("☁", "—"))


class Clima:
    def __init__(self, motor, lat, lon):
        self.motor, self.lat, self.lon = motor, lat, lon

    async def _buscar(self):
        async with aiohttp.ClientSession() as s:
            async with s.get(URL.format(lat=self.lat, lon=self.lon),
                             timeout=aiohttp.ClientTimeout(total=15)) as r:
                return await r.json()

    def buscar(self, cb):
        self.motor.rodar(self._buscar(), cb)
