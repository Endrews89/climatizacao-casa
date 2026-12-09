"""Midea direto pela rede Wi-Fi de casa (biblioteca midea-local)."""
from midealocal.const import ProtocolVersion
from midealocal.devices.ac import MideaACDevice

# este modelo não responde a estas consultas; pular economiza ~30 s em cada conexão
CONSULTAS_NAO_SUPORTADAS = ["MessageQueryAppliance", "MessageNewProtocolQuery",
                            "MessageNewProtocolSelfCleanQuery"]


class Midea:
    """Conexão com um ar Midea. O aparelho avisa sozinho quando o estado muda (ao_mudar)."""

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
        self.ao_mudar = None   # função chamada (na thread da rede) quando chega status novo
        self.dev.register_update(self._ao_atualizar)
        motor.rodar(self.dev.open())

    def _ao_atualizar(self, status):
        if "power" in status:
            self.recebeu = True
        if self.ao_mudar:
            self.ao_mudar()

    def atributos(self):
        """(atributos, conectado)"""
        return dict(self.dev.attributes), bool(self.dev.available or self.recebeu)

    @property
    def passo_temperatura(self):
        """Este modelo só aceita graus inteiros (passo 1)."""
        return max(0.5, float(getattr(self.dev, "temperature_step", 1) or 1))

    def definir(self, atributo, valor):
        self.motor.chamar(self.dev.set_attribute, atributo, valor)

    def temperatura(self, valor):
        self.motor.chamar(self.dev.set_target_temperature, valor, None)

    def fechar(self, timeout=3):
        """Encerra a conexão (o aparelho só aceita uma por vez)."""
        self.motor.rodar(self.dev.close()).result(timeout=timeout)
