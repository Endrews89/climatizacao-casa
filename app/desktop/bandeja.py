"""
Ícone na bandeja do Windows (perto do relógio).
- Clique duplo: abre o painel
- Menu: liga/desliga cada ar, liga/desliga os dois, atualização, sair
O ✕ do painel esconde a janela e o painel continua rodando aqui (o celular segue funcionando).

Precisa do pacote pystray (e Pillow). Se não estiver instalado, o painel funciona sem o ícone.
"""
import logging

try:
    import pystray
    from PIL import Image
except Exception:  # sem os pacotes (ou sem área de notificação): o painel segue sem ícone na bandeja
    pystray = None

from app.dominio.formatos import graus


class Bandeja:
    def __init__(self, titulo, icone_arquivo, casa, ao_pedir, versao_nova=lambda: None, instalado=False):
        """ao_pedir(acao): chamado (em outra thread) com ("abrir",), ("alternar", i), ("sair",)…"""
        self.titulo, self.casa, self.ao_pedir = titulo, casa, ao_pedir
        self.versao_nova, self.instalado = versao_nova, instalado
        self.icone = None
        self._dica = None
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

    def _pedir(self, *acao):
        return lambda icon=None, item=None: self.ao_pedir(acao)

    def _itens(self):
        """Montado toda vez que o menu abre, para mostrar o estado atual."""
        itens = [pystray.MenuItem("Abrir painel", self._pedir("abrir"), default=True), pystray.Menu.SEPARATOR]
        for i, ar in enumerate(self.casa.ares):
            e = ar.estado
            temp = f" · {graus(e.alvo)}°" if e.alvo is not None else ""
            itens.append(pystray.MenuItem(f"{ar.comodo}: {'Ligado' if e.ligado else 'Desligado'}{temp}",
                                          self._pedir("alternar", i),
                                          checked=lambda item, ar=ar: ar.estado.ligado))
        itens += [pystray.Menu.SEPARATOR,
                  pystray.MenuItem("Ligar os dois", self._pedir("ligar_todos")),
                  pystray.MenuItem("Desligar os dois", self._pedir("desligar_todos")),
                  pystray.Menu.SEPARATOR]
        nova = self.versao_nova()
        if nova:
            itens.append(pystray.MenuItem(f"⬆ Atualizar para a versão {nova}", self._pedir("instalar_atualizacao")))
        elif self.instalado:
            itens.append(pystray.MenuItem("Procurar atualização", self._pedir("procurar_atualizacao")))
        itens.append(pystray.MenuItem("Sair (fecha de vez)", self._pedir("sair")))
        return itens

    def atualizar(self):
        """Texto que aparece ao passar o mouse no ícone (só mexe se mudou)."""
        if not self.icone:
            return
        dica = f"{self.titulo} — {self.casa.resumo}"
        if dica == self._dica:
            return
        self._dica = dica
        try:
            self.icone.title = dica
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
