"""O que é um ar-condicionado para o ArCasa, independente da marca.

As telas (PC e celular) só conhecem estas chaves "neutras" (frio, vent, alta…).
Cada controlador (LG, Midea) traduz as chaves para os códigos do seu aparelho.
"""
from dataclasses import dataclass, field

TEMP_MIN, TEMP_MAX = 16.0, 30.0


@dataclass(frozen=True)
class Opcao:
    """Um botão de controle: chave neutra, nome do ícone e texto."""
    chave: str
    icone: str
    rotulo: str


MODOS = (
    Opcao("frio", "floco", "Frio"),
    Opcao("vent", "vent", "Ventilar"),
    Opcao("desum", "gota", "Desumid."),
    Opcao("auto", "auto", "Auto"),
)
VENTOS = (
    Opcao("baixa", "", "Baixa"),
    Opcao("media", "", "Média"),
    Opcao("alta", "", "Alta"),
    Opcao("auto", "", "Auto"),
)

# texto em cima da temperatura, conforme o modo
ACAO_DO_MODO = {"frio": "Refrigerando até", "vent": "Ventilando", "desum": "Desumidificando",
                "auto": "Automático em"}


@dataclass(frozen=True)
class Aviso:
    """Etiqueta de situação do aparelho (só aparece em casos especiais).

    nivel: 'info' (azul), 'alerta' (amarelo) ou 'erro' (vermelho).
    """
    texto: str
    nivel: str = "info"

    @staticmethod
    def conectando(texto="◌ Conectando…"):
        return Aviso(texto, "alerta")

    @staticmethod
    def enviando():
        return Aviso("⟳ Enviando…", "info")

    @staticmethod
    def erro(texto):
        return Aviso(f"⚠ {texto[:40]}", "erro")


@dataclass(frozen=True)
class EstadoAr:
    """Foto do aparelho num instante. Imutável: cada mudança gera um estado novo."""
    ligado: bool = False
    alvo: float | None = None
    ambiente: float | None = None
    modo: str | None = None
    vento: str | None = None
    extras: dict = field(default_factory=dict)   # chave do extra -> ativo?
    infos: dict = field(default_factory=dict)    # chave da info -> texto pronto ("22,5°")
    aviso: Aviso | None = None
    filtro_sujo: bool = False

    @property
    def linha(self):
        """Texto acima da temperatura no mostrador."""
        if not self.ligado:
            return "Desligado"
        return ACAO_DO_MODO.get(self.modo, "Ligado")

    def extra_ativo(self, chave):
        return bool(self.ligado and self.extras.get(chave))


def limitar_temp(valor):
    """Mantém a temperatura entre 16 e 30 °C."""
    return max(TEMP_MIN, min(TEMP_MAX, float(valor)))


def nome_icone_comodo(nome):
    """Ícone do cômodo pelo nome: sala -> sofá; o resto -> monitor."""
    n = (nome or "").lower()
    return "sofa" if "sala" in n or "living" in n else "monitor"
