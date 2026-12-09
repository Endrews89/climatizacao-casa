"""Agenda: como os controladores marcam tarefas sem depender da tela.

- depois(ms, fn): roda fn daqui a ms milissegundos (na thread da tela)
- na_tela(fn):    roda fn na thread da tela; pode ser chamado de qualquer thread
                  (ex.: resposta da LG ou aviso do Midea chegando pela rede)

Na janela do PC a agenda é a do Tk (app/desktop/agenda_tk.py). Nos testes, AgendaManual.
"""
import heapq
import itertools


class AgendaManual:
    """Agenda controlada à mão (testes e uso sem tela): o tempo só anda quando você manda."""

    def __init__(self):
        self.agora = 0
        self._fila = []
        self._seq = itertools.count()

    def depois(self, ms, fn):
        heapq.heappush(self._fila, (self.agora + ms, next(self._seq), fn))

    def na_tela(self, fn):
        self.depois(0, fn)

    def avancar(self, ms=0):
        """Anda o relógio e roda tudo que venceu (inclusive o que for agendado no caminho)."""
        limite = self.agora + ms
        while self._fila and self._fila[0][0] <= limite:
            quando, _, fn = heapq.heappop(self._fila)
            self.agora = max(self.agora, quando)
            fn()
        self.agora = limite

    @property
    def pendentes(self):
        return len(self._fila)
