"""Peças falsas usadas pelos testes: nada aqui fala com aparelho, internet ou tela de verdade."""
import concurrent.futures

import pytest

from app.controle.agenda import AgendaManual
from app.dominio import manutencao


def futuro(valor=None, erro=None):
    f = concurrent.futures.Future()
    if erro:
        f.set_exception(erro)
    else:
        f.set_result(valor)
    return f


class LGFalso:
    """Imita app.servicos.lg.LG: guarda os comandos e responde quando o teste mandar."""

    def __init__(self, status=None):
        self.status_atual = status or {}
        self.enviados = []
        self.pedidos = []      # callbacks esperando resposta

    def status(self, cb):
        self.pedidos.append(cb)

    def enviar(self, payloads, cb):
        self.enviados.append(list(payloads))
        self.pedidos.append(cb)

    def responder(self, status=None, erro=None):
        """Responde o pedido mais antigo."""
        if status is not None:
            self.status_atual = status
        cb = self.pedidos.pop(0)
        cb(futuro(self.status_atual, erro))


class MideaFalso:
    """Imita app.servicos.midea.Midea."""

    def __init__(self, atributos=None, conectado=True, passo=1.0):
        self.attrs = dict(atributos or {})
        self.conectado = conectado
        self.passo_temperatura = passo
        self.definidos = []     # (atributo, valor)
        self.temperaturas = []
        self.ao_mudar = None
        self.fechou = False

    def atributos(self):
        return dict(self.attrs), self.conectado

    def definir(self, atributo, valor):
        self.definidos.append((atributo, valor))

    def temperatura(self, valor):
        self.temperaturas.append(valor)

    def fechar(self):
        self.fechou = True


class ClimaFalso:
    def __init__(self, dados=None, erro=None):
        self.dados, self.erro = dados, erro

    def buscar(self, cb):
        cb(futuro(self.dados, self.erro))


STATUS_LG = {
    "operation": {"airConOperationMode": "POWER_ON"},
    "temperature": {"targetTemperature": 23.0, "currentTemperature": 26.5},
    "airConJobMode": {"currentJobMode": "COOL"},
    "airFlow": {"windStrength": "HIGH"},
    "windDirection": {"rotateUpDown": True},
    "sleepTimer": {"relativeStopTimer": "UNSET"},
    "runState": {"currentState": "NORMAL"},
}

ATRIBUTOS_MIDEA = {"power": True, "target_temperature": 24.0, "indoor_temperature": 25.5,
                   "outdoor_temperature": 31.0, "mode": 2, "fan_speed": 40, "swing_vertical": False,
                   "boost_mode": False, "eco_mode": True, "sleep_mode": False, "compressor_frequency": 50}

PREVISAO_JSON = {
    "current": {"temperature_2m": 21.4, "apparent_temperature": 22.2, "relative_humidity_2m": 85, "weather_code": 2},
    "daily": {"time": ["2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11", "2026-12-12", "2026-12-13",
                       "2026-12-14"],
              "weather_code": [61, 61, 61, 95, 95, 61, 61],
              "temperature_2m_max": [30, 26, 28, 31, 31, 29, 31], "temperature_2m_min": [17, 19, 20, 20, 20, 20, 20],
              "precipitation_probability_max": [96, 92, 86, 93, 99, 91, 55]},
}


@pytest.fixture
def agenda():
    return AgendaManual()


@pytest.fixture(autouse=True)
def manutencao_isolada(tmp_path, monkeypatch):
    """Cada teste usa um arquivo de manutenção vazio e sem datas do config.json."""
    monkeypatch.setattr(manutencao, "ARQ", tmp_path / "manutencao.json")
    monkeypatch.setattr(manutencao, "_cfg", lambda: {})
