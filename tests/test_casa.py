import datetime as dt

import pytest

from app.controle.ar_lg import ControladorLG
from app.controle.ar_midea import ControladorMidea
from app.controle.casa import Casa
from tests.conftest import ATRIBUTOS_MIDEA, STATUS_LG, LGFalso, MideaFalso


class Relogio:
    def __init__(self):
        self.agora = dt.datetime(2026, 12, 8, 21, 0)

    def __call__(self):
        return self.agora


@pytest.fixture
def casa(agenda):
    midea, lg = MideaFalso(ATRIBUTOS_MIDEA), LGFalso(STATUS_LG)
    ares = [ControladorMidea(midea, "Escritório", "💻", agenda), ControladorLG(lg, "Sala", "🛋", agenda)]
    c = Casa(ares, agenda, relogio=Relogio())
    c.midea, c.lg = midea, lg
    c.atualizar_ares()
    lg.responder({**STATUS_LG, "operation": {"airConOperationMode": "POWER_OFF"}})
    agenda.avancar()
    return c


def test_resumo(casa):
    assert casa.resumo == "1 de 2 ligado"


def test_ligar_e_desligar_os_dois(casa):
    casa.desligar_todos()
    assert casa.midea.definidos[-1] == ("power", False)
    assert casa.lg.enviados[-1] == [{"operation": {"airConOperationMode": "POWER_OFF"}}]


def test_sincronizar_copia_do_ar_ligado_para_o_outro(casa, agenda):
    assert casa.texto_sync == ("Sincronizar Sala com Escritório", "copia modo, temperatura e ventilação")
    casa.sincronizar()
    assert casa.lg.enviados[-1][0] == {"operation": {"airConOperationMode": "POWER_ON"}}
    assert casa.texto_sync == ("Escritório copiado para o outro ar", "")
    agenda.avancar(3000)
    # a origem continua sendo o Escritório (não inverte depois de copiar)
    assert casa.texto_sync[0] == "Sincronizar Sala com Escritório"


def test_sincronizar_usa_o_ultimo_ar_mexido(casa):
    casa.ares[1].definir_temp(20)
    assert casa.origem_sync() is casa.ares[1]
    assert casa.texto_sync[0] == "Sincronizar Escritório com Sala"


def test_timer_geral(casa):
    assert casa.texto_timer == "Timer geral: desligado"
    casa.ciclar_timer()
    assert casa.timer_ativo and casa.texto_timer == "Desliga os dois em 0h30"
    casa.relogio.agora += dt.timedelta(minutes=31)
    casa.conferir_timer()
    assert not casa.timer_ativo
    assert casa.midea.definidos[-1] == ("power", False)


def test_timer_volta_a_desligado_depois_de_todas_as_opcoes(casa):
    for _ in Casa.TIMERS_MIN:
        casa.ciclar_timer()
    assert not casa.timer_ativo


def test_telas_sao_avisadas_quando_o_texto_do_timer_muda(casa):
    avisos = []
    casa.ouvir(lambda: avisos.append(1))
    casa.ciclar_timer()
    casa.conferir_timer()               # mesmo minuto: não avisa de novo
    assert len(avisos) == 1
    casa.relogio.agora += dt.timedelta(minutes=1)
    casa.conferir_timer()
    assert len(avisos) == 2


# ---------- comandos do celular / widget / bandeja ----------
def test_comandos_validos(casa):
    assert casa.executar({"acao": "temp", "i": 0, "valor": 1})
    assert casa.midea.temperaturas[-1] == 25.0
    assert casa.executar({"acao": "modo", "i": 0, "valor": "vent"})
    assert casa.midea.definidos[-1] == ("mode", 5)
    assert casa.executar({"acao": "extra", "i": 0, "valor": "eco_mode"})
    assert casa.midea.definidos[-1] == ("eco_mode", False)
    assert casa.executar({"acao": "temp_alvo", "i": 0, "valor": 21})
    assert casa.executar({"acao": "alternar", "i": 0})
    assert casa.midea.definidos[-1] == ("power", False)
    assert casa.executar({"acao": "ligar_todos"})


@pytest.mark.parametrize("cmd", [
    {"acao": "ligar", "i": 5, "valor": True},          # ar que não existe
    {"acao": "ligar", "i": "0", "valor": True},        # índice em texto
    {"acao": "ligar", "i": True, "valor": True},       # True não é índice
    {"acao": "temp", "i": 0, "valor": 7},              # passo inválido
    {"acao": "temp_alvo", "i": 0, "valor": "22"},      # temperatura em texto
    {"acao": "modo", "i": 1, "valor": "auto"},         # a LG não tem modo auto
    {"acao": "extra", "i": 0, "valor": "screen_display"},
    {"acao": "apagar_tudo"},
    "não é um comando",
])
def test_comandos_invalidos_sao_ignorados(casa, cmd):
    antes = (list(casa.midea.definidos), list(casa.lg.enviados))
    assert casa.executar(cmd) is False
    assert (casa.midea.definidos, casa.lg.enviados) == antes


def test_iniciar_agenda_as_atualizacoes(casa, agenda):
    casa.iniciar()
    pedidos = len(casa.lg.pedidos)
    agenda.avancar(15_000)
    assert len(casa.lg.pedidos) > pedidos


def test_fechar_encerra_o_midea(casa):
    casa.fechar()
    assert casa.midea.fechou
