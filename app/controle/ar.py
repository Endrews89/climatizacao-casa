"""Controlador genérico de um ar-condicionado. Cada marca herda daqui (ar_lg.py, ar_midea.py)."""
from abc import ABC, abstractmethod
from dataclasses import replace

from app.dominio.ar import MODOS, VENTOS, Aviso, EstadoAr


class ControladorAr(ABC):
    CHAVE = ""          # nome usado na manutenção e no config.json ("lg", "midea")
    MARCA = ""          # texto do selo ("LG ThinQ", "Midea")
    ICONE_MARCA = ""    # nuvem (pela internet) ou wifi (pela rede de casa)
    MAPA_MODO = {}      # chave neutra -> código do aparelho
    MAPA_VENTO = {}
    EXTRAS = ()         # Opcao(...) dos botões extras
    INFOS = ()          # Opcao(...) dos quadrinhos de informação
    PASSO = 0.5         # quanto o −/+ muda a temperatura

    def __init__(self, comodo, icone_comodo, agenda):
        self.comodo = comodo
        self.icone_comodo = icone_comodo   # emoji do config.json (usado pelo widget do Android)
        self.agenda = agenda
        self.estado = EstadoAr(aviso=Aviso.conectando())
        self._ouvintes = []                # telas que querem saber quando o estado muda
        self._ao_comando = []              # quem quer saber que o usuário mexeu neste ar
        self.inv_modo = {v: k for k, v in self.MAPA_MODO.items()}
        self.inv_vento = {v: k for k, v in self.MAPA_VENTO.items()}

    # ---------- opções disponíveis neste aparelho ----------
    @property
    def modos(self):
        return [o for o in MODOS if o.chave in self.MAPA_MODO]

    @property
    def ventos(self):
        return [o for o in VENTOS if o.chave in self.MAPA_VENTO]

    @property
    def passo(self):
        """Quanto o −/+ muda a temperatura."""
        return self.PASSO

    def tem_extra(self, chave):
        return any(o.chave == chave for o in self.EXTRAS)

    # ---------- avisos para as telas ----------
    def ouvir(self, fn):
        """fn(controlador) é chamada sempre que o estado muda."""
        self._ouvintes.append(fn)

    def ao_comando(self, fn):
        """fn(controlador) é chamada quando alguém manda um comando para este ar."""
        self._ao_comando.append(fn)

    def _publicar(self, estado):
        if estado == self.estado:
            return  # nada mudou: as telas não precisam redesenhar
        self.estado = estado
        for fn in list(self._ouvintes):
            fn(self)

    def _avisar(self, aviso):
        self._publicar(replace(self.estado, aviso=aviso))

    def _comecou_comando(self):
        self._avisar(Aviso.enviando())
        for fn in list(self._ao_comando):
            fn(self)

    # ---------- comandos (a mesma interface para todas as marcas) ----------
    def alternar(self):
        self.ligar(not self.estado.ligado)

    @abstractmethod
    def atualizar(self):
        """Pede o estado atual ao aparelho."""

    @abstractmethod
    def ligar(self, ligado):
        ...

    @abstractmethod
    def mudar_temp(self, direcao):
        """direcao: +1 (mais quente) ou -1 (mais frio), no passo do aparelho."""

    @abstractmethod
    def definir_temp(self, valor):
        ...

    @abstractmethod
    def definir_modo(self, chave):
        ...

    @abstractmethod
    def definir_vento(self, chave):
        ...

    @abstractmethod
    def alternar_extra(self, chave):
        ...

    @abstractmethod
    def copiar_de(self, estado):
        """Aplica ligado/modo/temperatura/ventilação de outro ar (sincronizar)."""

    def fechar(self):  # noqa: B027 (opcional: só o Midea precisa)
        """Encerra conexões ao sair (só o Midea precisa)."""
