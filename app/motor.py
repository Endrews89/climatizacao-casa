"""Loop asyncio rodando numa thread separada, compartilhado por todos os aparelhos."""
import asyncio
import threading


class Motor:
    def __init__(self):
        self.loop = asyncio.new_event_loop()
        threading.Thread(target=self.loop.run_forever, daemon=True).start()

    def rodar(self, coro, cb=None):
        """Agenda uma corrotina; `cb(future)` é chamado ao terminar."""
        fut = asyncio.run_coroutine_threadsafe(coro, self.loop)
        if cb:
            fut.add_done_callback(cb)
        return fut

    def chamar(self, func, *args):
        """Executa uma função comum dentro da thread do loop."""
        self.loop.call_soon_threadsafe(func, *args)
