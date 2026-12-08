"""Midea direto pela rede Wi-Fi de casa (biblioteca midea-local)."""
from midealocal.const import ProtocolVersion
from midealocal.devices.ac import MideaACDevice

# este modelo não responde a estas consultas; pular economiza ~30 s em cada conexão
CONSULTAS_NAO_SUPORTADAS = ["MessageQueryAppliance", "MessageNewProtocolQuery",
                            "MessageNewProtocolSelfCleanQuery"]


class Midea:
    def __init__(self, motor, cfg, nome="Midea"):
        self.motor = motor
        self.nome = nome
        self.dev = MideaACDevice(
            name=nome,
            device_id=cfg["device_id"],
            ip_address=cfg["ip"],
            port=cfg["porta"],
            token=cfg["token"],
            key=cfg["key"],
            device_protocol=ProtocolVersion.V3,
            model=cfg["modelo"],
            subtype=cfg["subtipo"],
        )
        self.dev._unsupported_protocol = list(CONSULTAS_NAO_SUPORTADAS)
        self.recebeu = False   # já chegou o primeiro status completo?
        self.mudou = False     # chegou status novo desde a última leitura da tela?
        self.dev.register_update(self._ao_atualizar)
        motor.rodar(self.dev.open())

    def _ao_atualizar(self, status):
        if "power" in status:
            self.recebeu = True
        self.mudou = True

    def attrs(self):
        """(atributos, conectado)"""
        return dict(self.dev.attributes), self.dev.available or self.recebeu

    def definir(self, attr, valor):
        self.motor.chamar(self.dev.set_attribute, attr, valor)

    def alternar_display(self):
        """Liga/desliga o visor. O aparelho só tem o comando "alternar" e informa o estado do visor
        de forma pouco confiável, então o comando é sempre enviado (cada toque inverte o visor)."""
        def _enviar():
            from midealocal.devices.ac.message import MessageToggleDisplay
            msg = MessageToggleDisplay(self.dev._message_protocol_version)
            msg.prompt_tone = bool(self.dev.attributes.get("prompt_tone"))
            self.dev.build_send(msg)
        self.motor.chamar(_enviar)

    def temperatura(self, valor):
        self.motor.chamar(self.dev.set_target_temperature, valor, None)
