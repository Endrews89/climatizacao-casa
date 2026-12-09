"""Controlador do ar Midea (direto pela rede Wi-Fi de casa)."""
import logging
import time

from app.controle.ar import ControladorAr
from app.dominio.ar import Aviso, EstadoAr, Opcao, limitar_temp
from app.dominio.formatos import graus

ESPERA_CONFIRMAR_MS = 2500   # o Midea leva ~2 s para confirmar um comando
SEM_CONEXAO_APOS_S = 60      # depois disso, "Conectando…" vira "Sem conexão"


class ControladorMidea(ControladorAr):
    CHAVE = "midea"
    MARCA = "Midea"
    ICONE_MARCA = "wifi"
    MAPA_MODO = {"frio": 2, "vent": 5, "desum": 3, "auto": 1}
    MAPA_VENTO = {"baixa": 40, "media": 60, "alta": 80, "auto": 102}
    EXTRAS = (Opcao("swing_vertical", "swing", "Swing"), Opcao("boost_mode", "boost", "Boost"),
              Opcao("eco_mode", "folha", "ECO"), Opcao("sleep_mode", "lua", "Sono"))
    # Display ficou de fora: este modelo não aceita comando de visor pela rede (testado em 08/12/2026)
    INFOS = (Opcao("ambiente", "termo", "Ambiente"), Opcao("externa", "nuvem", "Externa"),
             Opcao("compressor", "engrenagem", "Compressor"))

    def __init__(self, cliente, comodo, icone_comodo, agenda, relogio=time.monotonic):
        super().__init__(comodo, icone_comodo, agenda)
        self.cliente = cliente      # app.servicos.midea.Midea (ou um falso, nos testes)
        self.relogio = relogio
        self.atributos = {}
        self.conectado = False
        self.sem_conexao_desde = relogio()
        # o Midea avisa sozinho quando algo muda: a tela atualiza na hora, sem ficar perguntando
        cliente.ao_mudar = lambda: agenda.na_tela(self.atualizar)

    @property
    def passo(self):
        return self.cliente.passo_temperatura

    # ---------- conversa com o aparelho ----------
    def atualizar(self):
        try:
            self.atributos, self.conectado = self.cliente.atributos()
        except Exception as e:
            logging.warning("Midea: %s", e)
            self._avisar(Aviso.erro(f"Erro Midea: {e}"))
            return
        if self.conectado:
            self.sem_conexao_desde = self.relogio()
        self._publicar(self.ler_estado(self.atributos, self.conectado))

    def ler_estado(self, a, conectado):
        """Converte os atributos do Midea em EstadoAr."""
        if not conectado:
            if self.relogio() - self.sem_conexao_desde > SEM_CONEXAO_APOS_S:
                aviso = Aviso("● Sem conexão com o aparelho", "erro")
            else:
                aviso = Aviso.conectando("◌ Conectando ao aparelho…")
        elif a.get("error_code"):
            aviso = Aviso(f"⚠ Erro {a.get('error_code')}", "erro")
        else:
            aviso = None
        # compressor girando = está gelando; parado com o ar ligado = já chegou na temperatura
        if a.get("power"):
            compressor = "Ligado" if (a.get("compressor_frequency") or 0) > 0 else "Em pausa"
        else:
            compressor = "—"
        return EstadoAr(
            ligado=bool(a.get("power")) and conectado,
            alvo=a.get("target_temperature"),
            ambiente=a.get("indoor_temperature"),
            modo=self.inv_modo.get(a.get("mode")),
            vento=self.inv_vento.get(a.get("fan_speed")),
            extras={o.chave: bool(a.get(o.chave)) for o in self.EXTRAS},
            infos={"ambiente": f"{graus(a.get('indoor_temperature'))}°",
                   "externa": f"{graus(a.get('outdoor_temperature'))}°",
                   "compressor": compressor},
            aviso=aviso,
            filtro_sujo=bool(a.get("full_dust")),
        )

    def _definir(self, atributo, valor):
        self._comecou_comando()
        self.cliente.definir(atributo, valor)
        self.agenda.depois(ESPERA_CONFIRMAR_MS, self.atualizar)

    # ---------- comandos ----------
    def ligar(self, ligado):
        self._definir("power", bool(ligado))

    def mudar_temp(self, direcao):
        alvo = self.atributos.get("target_temperature")
        if alvo is None:
            return
        self._temperatura(float(alvo) + (self.passo if direcao > 0 else -self.passo))

    def definir_temp(self, valor):
        self._temperatura(float(round(valor)))   # este Midea só aceita graus inteiros

    def _temperatura(self, valor):
        self._comecou_comando()
        self.cliente.temperatura(limitar_temp(valor))
        self.agenda.depois(ESPERA_CONFIRMAR_MS, self.atualizar)

    def definir_modo(self, chave):
        if chave in self.MAPA_MODO:
            self._definir("mode", self.MAPA_MODO[chave])

    def definir_vento(self, chave):
        if chave in self.MAPA_VENTO:
            self._definir("fan_speed", self.MAPA_VENTO[chave])

    def alternar_extra(self, chave):
        if self.tem_extra(chave):
            self._definir(chave, not bool(self.atributos.get(chave)))

    def copiar_de(self, estado):
        self._comecou_comando()
        if not estado.ligado:
            self.cliente.definir("power", False)
        else:
            if estado.modo in self.MAPA_MODO:
                self.cliente.definir("mode", self.MAPA_MODO[estado.modo])   # trocar o modo também liga
            else:
                self.cliente.definir("power", True)
            # o Midea perde comandos enviados colados: um de cada vez, com intervalo
            if estado.alvo is not None:
                alvo = limitar_temp(estado.alvo)
                self.agenda.depois(1200, lambda: self.cliente.temperatura(alvo))
            if estado.vento in self.MAPA_VENTO:
                vento = self.MAPA_VENTO[estado.vento]
                self.agenda.depois(2400, lambda: self.cliente.definir("fan_speed", vento))
        self.agenda.depois(4000, self.atualizar)

    def fechar(self):
        try:
            self.cliente.fechar()
        except Exception:
            pass
