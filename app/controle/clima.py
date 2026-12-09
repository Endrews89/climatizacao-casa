"""Previsão do tempo: busca de tempos em tempos e avisa a tela quando chega."""
import logging

from app.dominio.clima import ler_previsao

ATUALIZAR_MS = 30 * 60 * 1000   # a cada 30 minutos


class ControladorClima:
    def __init__(self, servico, cidade, agenda):
        self.servico = servico      # app.servicos.clima.OpenMeteo (ou falso, nos testes)
        self.cidade = cidade
        self.agenda = agenda
        self.previsao = None        # app.dominio.clima.Previsao
        self.falhou = False
        self._ouvintes = []

    def ouvir(self, fn):
        self._ouvintes.append(fn)

    def iniciar(self):
        self.atualizar()
        self.agenda.depois(ATUALIZAR_MS, self._ciclo)

    def _ciclo(self):
        self.atualizar()
        self.agenda.depois(ATUALIZAR_MS, self._ciclo)

    def atualizar(self):
        self.servico.buscar(lambda futuro: self.agenda.na_tela(lambda: self._aplicar(futuro)))

    def _aplicar(self, futuro):
        try:
            self.previsao = ler_previsao(futuro.result(), self.cidade)
            self.falhou = False
        except Exception as e:
            logging.warning("Clima: %s", e)
            self.falhou = True
        for fn in list(self._ouvintes):
            fn()
