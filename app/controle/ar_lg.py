"""Controlador do ar LG (API ThinQ, pela nuvem da LG)."""
import logging

from app.controle.ar import ControladorAr
from app.dominio.ar import Aviso, EstadoAr, Opcao, limitar_temp
from app.dominio.formatos import graus


class ControladorLG(ControladorAr):
    CHAVE = "lg"
    MARCA = "LG ThinQ"
    ICONE_MARCA = "nuvem"
    MAPA_MODO = {"frio": "COOL", "vent": "FAN", "desum": "AIR_DRY"}
    MAPA_VENTO = {"baixa": "LOW", "media": "MID", "alta": "HIGH", "auto": "AUTO"}
    EXTRAS = (Opcao("swing", "swing", "Swing"), Opcao("timer", "timer", "Timer"))
    INFOS = (Opcao("ambiente", "termo", "Ambiente"), Opcao("timer", "timer", "Desliga em"))
    TIMERS = (0, 1, 2, 4, 8)   # horas do timer do próprio aparelho
    PASSO = 0.5

    def __init__(self, cliente, comodo, icone_comodo, agenda):
        super().__init__(comodo, icone_comodo, agenda)
        self.cliente = cliente     # app.servicos.lg.LG (ou um falso, nos testes)
        self.bruto = {}            # último status completo devolvido pela LG
        self.ocupado = False       # um comando por vez; o último pedido espera na fila
        self.pendente = None

    # ---------- conversa com o aparelho ----------
    def atualizar(self):
        if not self.ocupado:
            self.cliente.status(self._resposta)

    def _enviar(self, *payloads):
        if self.ocupado:
            self.pendente = payloads  # manda quando o comando atual terminar (o último vence)
            return
        self.ocupado = True
        self._comecou_comando()
        self.cliente.enviar(payloads, cb=self._resposta)

    def _resposta(self, futuro):
        # chega pela thread da rede: o resto acontece na thread da tela
        self.agenda.na_tela(lambda: self._aplicar_resposta(futuro))

    def _aplicar_resposta(self, futuro):
        self.ocupado = False
        if self.pendente:
            payloads, self.pendente = self.pendente, None
            self._enviar(*payloads)
        try:
            self.bruto = futuro.result() or {}
        except Exception as e:  # sem internet, token vencido…
            logging.warning("LG: %s", e)
            self._avisar(Aviso.erro(f"Erro LG: {e}"))
            return
        self._publicar(self.ler_estado(self.bruto))

    # ---------- tradução LG <-> ArCasa ----------
    def ler_estado(self, st):
        """Converte o status da LG em EstadoAr."""
        horas = self._horas_timer(st)
        ambiente = st.get("temperature", {}).get("currentTemperature")
        erro = st.get("runState", {}).get("currentState") == "ERROR"
        return EstadoAr(
            ligado=st.get("operation", {}).get("airConOperationMode") == "POWER_ON",
            alvo=st.get("temperature", {}).get("targetTemperature"),
            ambiente=ambiente,
            modo=self.inv_modo.get(st.get("airConJobMode", {}).get("currentJobMode")),
            vento=self.inv_vento.get(st.get("airFlow", {}).get("windStrength")),
            extras={"swing": bool(st.get("windDirection", {}).get("rotateUpDown")), "timer": horas > 0},
            infos={"ambiente": f"{graus(ambiente)}°", "timer": f"{horas}h" if horas else "—"},
            aviso=Aviso("⚠ Aparelho informou erro", "erro") if erro else None,
        )

    @staticmethod
    def _horas_timer(st):
        s = st.get("sleepTimer", {})
        return s.get("relativeHourToStop", 0) if s.get("relativeStopTimer") == "SET" else 0

    # ---------- comandos ----------
    def ligar(self, ligado):
        self._enviar({"operation": {"airConOperationMode": "POWER_ON" if ligado else "POWER_OFF"}})

    def mudar_temp(self, direcao):
        alvo = self.estado.alvo
        if alvo is None:
            return
        self.definir_temp(alvo + self.passo * (1 if direcao > 0 else -1))

    def definir_temp(self, valor):
        self._enviar({"temperature": {"targetTemperature": limitar_temp(round(float(valor) * 2) / 2), "unit": "C"}})

    def definir_modo(self, chave):
        if chave in self.MAPA_MODO:
            self._enviar({"airConJobMode": {"currentJobMode": self.MAPA_MODO[chave]}})

    def definir_vento(self, chave):
        if chave in self.MAPA_VENTO:
            self._enviar({"airFlow": {"windStrength": self.MAPA_VENTO[chave]}})

    def alternar_extra(self, chave):
        if chave == "swing":
            self._enviar({"windDirection": {"rotateUpDown": not self.estado.extras.get("swing", False)}})
        elif chave == "timer":
            self._enviar(self._proximo_timer())

    def _proximo_timer(self):
        atual = self._horas_timer(self.bruto)
        prox = self.TIMERS[(self.TIMERS.index(atual) + 1) % len(self.TIMERS)] if atual in self.TIMERS else 1
        if prox:
            return {"sleepTimer": {"relativeHourToStop": prox, "relativeMinuteToStop": 0}}
        return {"sleepTimer": {"relativeStopTimer": "UNSET"}}

    def copiar_de(self, estado):
        payloads = [{"operation": {"airConOperationMode": "POWER_ON" if estado.ligado else "POWER_OFF"}}]
        if estado.ligado:
            if estado.modo in self.MAPA_MODO:
                payloads.append({"airConJobMode": {"currentJobMode": self.MAPA_MODO[estado.modo]}})
            if estado.alvo is not None:
                payloads.append({"temperature": {"targetTemperature": limitar_temp(estado.alvo), "unit": "C"}})
            if estado.vento in self.MAPA_VENTO:
                payloads.append({"airFlow": {"windStrength": self.MAPA_VENTO[estado.vento]}})
        self._enviar(*payloads)
