from app.controle.ar_lg import ControladorLG
from tests.conftest import STATUS_LG, LGFalso


def criar(agenda, status=STATUS_LG):
    cliente = LGFalso(status)
    ar = ControladorLG(cliente, "Sala", "🛋", agenda)
    ar.atualizar()
    cliente.responder()
    agenda.avancar()
    return ar, cliente


def test_le_o_estado_da_lg(agenda):
    ar, _ = criar(agenda)
    e = ar.estado
    assert (e.ligado, e.alvo, e.ambiente, e.modo, e.vento) == (True, 23.0, 26.5, "frio", "alta")
    assert e.extras == {"swing": True, "timer": False}
    assert e.infos == {"ambiente": "26,5°", "timer": "—"}
    assert e.aviso is None


def test_ligar_envia_comando_e_mostra_enviando(agenda):
    ar, lg = criar(agenda)
    ar.ligar(False)
    assert lg.enviados[-1] == [{"operation": {"airConOperationMode": "POWER_OFF"}}]
    assert ar.estado.aviso.texto == "⟳ Enviando…"


def test_temperatura_sobe_meio_grau_e_respeita_limite(agenda):
    ar, lg = criar(agenda)
    ar.mudar_temp(+1)
    assert lg.enviados[-1] == [{"temperature": {"targetTemperature": 23.5, "unit": "C"}}]
    lg.responder()
    agenda.avancar()
    ar.definir_temp(40)
    lg.responder()
    agenda.avancar()
    assert lg.enviados[-1][0]["temperature"]["targetTemperature"] == 30.0


def test_um_comando_por_vez_o_ultimo_vence(agenda):
    ar, lg = criar(agenda)
    ar.definir_modo("vent")
    ar.definir_vento("baixa")     # chega enquanto o primeiro ainda está indo
    ar.definir_vento("auto")      # substitui o anterior
    assert len(lg.enviados) == 1
    lg.responder()
    agenda.avancar()
    assert lg.enviados[-1] == [{"airFlow": {"windStrength": "AUTO"}}]


def test_ignora_modo_que_a_lg_nao_tem(agenda):
    ar, lg = criar(agenda)
    ar.definir_modo("auto")
    assert lg.enviados == []


def test_timer_passa_pelas_opcoes(agenda):
    ar, lg = criar(agenda)
    ar.alternar_extra("timer")
    assert lg.enviados[-1] == [{"sleepTimer": {"relativeHourToStop": 1, "relativeMinuteToStop": 0}}]
    lg.responder({**STATUS_LG, "sleepTimer": {"relativeStopTimer": "SET", "relativeHourToStop": 8}})
    agenda.avancar()
    assert ar.estado.infos["timer"] == "8h"
    ar.alternar_extra("timer")
    assert lg.enviados[-1] == [{"sleepTimer": {"relativeStopTimer": "UNSET"}}]


def test_erro_de_rede_vira_aviso(agenda):
    ar, lg = criar(agenda)
    ar.atualizar()
    lg.responder(erro=RuntimeError("sem internet"))
    agenda.avancar()
    assert ar.estado.aviso.nivel == "erro"
    assert "sem internet" in ar.estado.aviso.texto


def test_aparelho_em_erro(agenda):
    ar, _ = criar(agenda, {**STATUS_LG, "runState": {"currentState": "ERROR"}})
    assert ar.estado.aviso.texto == "⚠ Aparelho informou erro"


def test_copiar_de_outro_ar(agenda):
    ar, lg = criar(agenda)
    from app.dominio.ar import EstadoAr
    ar.copiar_de(EstadoAr(ligado=True, alvo=21.0, modo="desum", vento="media"))
    assert lg.enviados[-1] == [
        {"operation": {"airConOperationMode": "POWER_ON"}},
        {"airConJobMode": {"currentJobMode": "AIR_DRY"}},
        {"temperature": {"targetTemperature": 21.0, "unit": "C"}},
        {"airFlow": {"windStrength": "MID"}},
    ]


def test_telas_so_sao_avisadas_quando_muda(agenda):
    ar, lg = criar(agenda)
    avisos = []
    ar.ouvir(lambda _ar: avisos.append(1))
    ar.atualizar()
    lg.responder()           # mesmo status de antes
    agenda.avancar()
    assert avisos == []
