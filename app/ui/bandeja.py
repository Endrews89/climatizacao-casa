"""
Ícone na bandeja do Windows (perto do relógio).
- Clique duplo: abre o painel
- Menu: liga/desliga cada ar, liga/desliga os dois, abrir painel, sair
O ✕ do painel esconde a janela e o painel continua rodando aqui (o celular segue funcionando).

Precisa do pacote pystray (e Pillow). Se não estiver instalado, o painel funciona sem o ícone.
"""
import logging
import queue

try:
    import pystray
    from PIL import Image
except ImportError:  # sem os pacotes: o painel segue sem ícone na bandeja
    pystray = None


class Bandeja:
    def __init__(self, painel, icone_arquivo, titulo):
        self.painel = painel
        self.titulo = titulo
        self.fila = queue.Queue()  # ações do menu, executadas na thread da tela
        self.icone = None
        if pystray is None:
            return
        try:
            imagem = Image.open(str(icone_arquivo))
        except Exception:
            imagem = Image.new("RGB", (64, 64), (56, 189, 248))
        self.icone = pystray.Icon("climatizacao", imagem, titulo, menu=pystray.Menu(self._itens))
        try:
            self.icone.run_detached()
        except Exception:
            logging.exception("Bandeja: não consegui criar o ícone")
            self.icone = None

    @property
    def ativa(self):
        return self.icone is not None

    def _pedir(self, acao):
        return lambda icon=None, item=None: self.fila.put(acao)

    def _itens(self):
        """Montado toda vez que o menu abre, para mostrar o estado atual."""
        itens = [pystray.MenuItem("Abrir painel", self._pedir(("abrir",)), default=True), pystray.Menu.SEPARATOR]
        for i, c in enumerate(self.painel.cartoes):
            w = c.web
            alvo = w.get("alvo")
            temp = f" · {alvo:g}°".replace(".", ",") if isinstance(alvo, (int, float)) else ""
            estado = "Ligado" if w.get("ligado") else "Desligado"
            itens.append(pystray.MenuItem(f"{c.comodo}: {estado}{temp}", self._pedir(("alternar", i)),
                                          checked=lambda item, c=c: bool(c.web.get("ligado"))))
        itens += [pystray.Menu.SEPARATOR,
                  pystray.MenuItem("Ligar os dois", self._pedir(("ligar_todos",))),
                  pystray.MenuItem("Desligar os dois", self._pedir(("desligar_todos",))),
                  pystray.Menu.SEPARATOR]
        if getattr(self.painel, "versao_nova", None):
            itens.append(pystray.MenuItem(f"⬆ Atualizar para a versão {self.painel.versao_nova}",
                                          self._pedir(("atualizar",))))
        elif self._instalado():
            itens.append(pystray.MenuItem("Procurar atualização", self._pedir(("procurar",))))
        itens.append(pystray.MenuItem("Sair (fecha de vez)", self._pedir(("sair",))))
        return itens

    @staticmethod
    def _instalado():
        from app.config import INSTALADO
        return INSTALADO

    def atualizar(self):
        """Texto que aparece ao passar o mouse no ícone."""
        if not self.icone:
            return
        n = sum(1 for c in self.painel.cartoes if c.web.get("ligado"))
        try:
            self.icone.title = f"{self.titulo} — {n} de {len(self.painel.cartoes)} ligado{'s' if n != 1 else ''}"
            self.icone.update_menu()
        except Exception:
            pass

    def avisar(self, texto):
        if self.icone:
            try:
                self.icone.notify(texto, self.titulo)
            except Exception:
                pass

    def parar(self):
        if self.icone:
            try:
                self.icone.stop()
            except Exception:
                pass
