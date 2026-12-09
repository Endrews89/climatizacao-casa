from app.controle.ar_midea import ESPERA_CONFIRMAR_MS, ControladorMidea
from app.dominio.ar import EstadoAr
from tests.conftest import ATRIBUTOS_MIDEA, MideaFalso


class Relogio:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def criar(agenda, atributos=ATRIBUTOS_MIDEA, conectado=True):
    cliente = MideaFalso(atributos, conectado)
    relogio = Relogio()
    ar = ControladorMidea(cliente, "Escritório", "💻", agenda, relogio=relogio)
    ar.atualizar()
    return ar, cliente, relogio


def test_le_os_atributos_do_midea(agenda):
    ar, _, _ = criar(agenda)
    e = ar.estado
    assert (e.ligado, e.alvo, e.modo, e.vento) == (True, 24.0, "frio", "baixa")
    assert e.extras["eco_mode"] is True
    assert e.infos == {"ambiente": "25,5°", "externa": "31°", "compressor": "Ligado"}


def test_compressor_em_pausa_e_desligado(agenda):
    ar, _, _ = criar(agenda, {**ATRIBUTOS_MIDEA, "compressor_frequency": 0})
    assert ar.estado.infos["compressor"] == "Em pausa"
    ar, _, _ = criar(agenda, {**ATRIBUTOS_MIDEA, "power": False})
    assert ar.estado.infos["compressor"] == "—"


def test_conectando_e_depois_sem_conexao(agenda):
    ar, cliente, relogio = criar(agenda, conectado=False)
    assert ar.estado.aviso.texto == "◌ Conectando ao aparelho…"
    assert not ar.estado.ligado          # sem conexão não dá para afirmar que está ligado
    relogio.t = 61
    ar.atualizar()
    assert ar.estado.aviso.texto == "● Sem conexão com o aparelho"


def test_temperatura_em_graus_inteiros(agenda):
    ar, cliente, _ = criar(agenda)
    ar.mudar_temp(+1)
    ar.definir_temp(22.6)
    assert cliente.temperaturas == [25.0, 23.0]


def test_comando_confirma_depois_de_um_tempo(agenda):
    ar, cliente, _ = criar(agenda)
    ar.alternar_extra("boost_mode")
    assert cliente.definidos == [("boost_mode", True)]
    assert ar.estado.aviso.texto == "⟳ Enviando…"
    cliente.attrs["boost_mode"] = True
    agenda.avancar(ESPERA_CONFIRMAR_MS)
    assert ar.estado.extras["boost_mode"] is True and ar.estado.aviso is None


def test_extra_desconhecido_e_ignorado(agenda):
    ar, cliente, _ = criar(agenda)
    ar.alternar_extra("screen_display")
    assert cliente.definidos == []


def test_aviso_do_aparelho_atualiza_a_tela(agenda):
    ar, cliente, _ = criar(agenda)
    cliente.attrs["target_temperature"] = 19.0
    cliente.ao_mudar()      # o Midea avisa pela rede
    agenda.avancar()
    assert ar.estado.alvo == 19.0


def test_copiar_de_manda_um_comando_por_vez(agenda):
    ar, cliente, _ = criar(agenda)
    ar.copiar_de(EstadoAr(ligado=True, alvo=22.0, modo="vent", vento="alta"))
    assert cliente.definidos == [("mode", 5)]
    agenda.avancar(1200)
    assert cliente.temperaturas == [22.0]
    agenda.avancar(1200)
    assert cliente.definidos[-1] == ("fan_speed", 80)


def test_filtro_sujo_e_erro(agenda):
    ar, _, _ = criar(agenda, {**ATRIBUTOS_MIDEA, "full_dust": True, "error_code": 5})
    assert ar.estado.filtro_sujo
    assert ar.estado.aviso.texto == "⚠ Erro 5"


def test_fechar(agenda):
    ar, cliente, _ = criar(agenda)
    ar.fechar()
    assert cliente.fechou
