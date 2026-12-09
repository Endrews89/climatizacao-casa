"""Agenda dos controladores ligada ao Tk (veja app/controle/agenda.py)."""
import logging
import queue

INTERVALO_MS = 100   # a cada 0,1 s a tela roda o que chegou de outras threads


class AgendaTk:
    """Uma única fila para tudo que vem de fora da tela (rede, celular, bandeja).

    Substitui os vários "vigias" que antes ficavam perguntando de tempos em tempos.
    """

    def __init__(self, root):
        self.root = root
        self._fila = queue.SimpleQueue()
        self.root.after(INTERVALO_MS, self._rodar_fila)

    def depois(self, ms, fn):
        return self.root.after(int(ms), fn)

    def na_tela(self, fn):
        self._fila.put(fn)   # seguro em qualquer thread

    def _rodar_fila(self):
        while True:
            try:
                fn = self._fila.get_nowait()
            except queue.Empty:
                break
            try:
                fn()
            except Exception:
                logging.exception("Tarefa da tela falhou")
        self.root.after(INTERVALO_MS, self._rodar_fila)
