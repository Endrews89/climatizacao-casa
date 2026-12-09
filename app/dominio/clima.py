"""Previsão do tempo: transforma a resposta do Open-Meteo em dados prontos para as telas."""
import datetime as dt
from dataclasses import dataclass

from app.dominio.formatos import DIAS, graus

# código de tempo WMO -> (ícone, descrição)
TEMPO = {
    0: ("☀", "Céu limpo"), 1: ("🌤", "Poucas nuvens"), 2: ("⛅", "Parcialmente nublado"),
    3: ("☁", "Nublado"), 45: ("🌫", "Neblina"), 48: ("🌫", "Neblina"),
    51: ("🌦", "Garoa fraca"), 53: ("🌦", "Garoa"), 55: ("🌦", "Garoa forte"),
    61: ("🌧", "Chuva fraca"), 63: ("🌧", "Chuva"), 65: ("🌧", "Chuva forte"),
    80: ("🌦", "Pancadas de chuva"), 81: ("🌧", "Pancadas de chuva"), 82: ("⛈", "Chuva muito forte"),
    95: ("⛈", "Trovoadas"), 96: ("⛈", "Trovoadas com granizo"), 99: ("⛈", "Trovoadas com granizo"),
}


def tempo(codigo):
    """(ícone, descrição) de um código WMO."""
    return TEMPO.get(codigo, ("☁", "—"))


@dataclass(frozen=True)
class Dia:
    nome: str
    icone: str
    maxima: int
    minima: int
    chuva: int | None


@dataclass(frozen=True)
class Previsao:
    cidade: str
    icone: str
    temp: int
    temp_exata: float
    desc: str
    detalhe: str
    dias: tuple

    def para_celular(self):
        """Formato que a tela do celular lê (mantido igual ao das versões anteriores)."""
        hoje = self.dias[0] if self.dias else None
        return {"cidade": self.cidade, "icone": self.icone, "temp": self.temp, "desc": self.desc,
                "det": self.detalhe,
                "max": hoje.maxima if hoje else None, "min": hoje.minima if hoje else None,
                "dias": [{"nome": d.nome, "icone": d.icone, "max": d.maxima, "min": d.minima, "chuva": d.chuva}
                         for d in self.dias]}


def ler_previsao(dados, cidade):
    """Converte o JSON do Open-Meteo em Previsao. Lança KeyError/ValueError se vier incompleto."""
    atual, diario = dados["current"], dados["daily"]
    icone, desc = tempo(atual.get("weather_code"))
    fora = float(atual["temperature_2m"])
    chuvas = diario.get("precipitation_probability_max") or []
    dias = []
    for i, data in enumerate(diario["time"][:7]):
        nome = "Hoje" if i == 0 else DIAS[dt.date.fromisoformat(data).weekday()]
        dias.append(Dia(nome, tempo(diario["weather_code"][i])[0], round(diario["temperature_2m_max"][i]),
                        round(diario["temperature_2m_min"][i]), chuvas[i] if i < len(chuvas) else None))
    detalhe = (f"Sensação {round(atual.get('apparent_temperature', 0))}° · "
               f"Umidade {atual.get('relative_humidity_2m', '--')}%")
    return Previsao(cidade, icone, round(fora), fora, desc, detalhe, tuple(dias))


def dica_janela(fora, temperaturas_dentro):
    """Compara fora com a média de dentro. None se faltar dado."""
    temps = [t for t in temperaturas_dentro if t is not None]
    if fora is None or not temps:
        return None
    dif = fora - sum(temps) / len(temps)
    if dif > 1:
        return f"Fora está {graus(abs(dif))}° mais quente"
    if dif < -1:
        return f"Fora está {graus(abs(dif))}° mais fresco — vale abrir a janela"
    return "Dentro e fora estão parecidos"
