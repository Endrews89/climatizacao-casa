"""Peças reutilizáveis da tela do PC: botão de modo, mostrador de temperatura e etiqueta."""
import math

import customtkinter as ctk

from app.desktop import tema as t
from app.dominio.ar import TEMP_MAX, TEMP_MIN
from app.dominio.formatos import graus


class BotaoIcone(ctk.CTkFrame):
    """Botão com ícone em cima e texto embaixo (modos de operação)."""

    def __init__(self, pai, icone_nome, texto, cmd):
        super().__init__(pai, fg_color=t.TILE if cmd else t.OFF_TILE, corner_radius=10, height=68,
                         border_width=1, border_color=t.BORDA if cmd else t.OFF_BORDA)
        self.cmd, self.ativo, self.nome = cmd, False, icone_nome
        self._pintura = None
        cor = t.CINZA if cmd else t.INDISPONIVEL
        self.l_ic = ctk.CTkLabel(self, text="", image=t.icone(icone_nome, cor, 22), height=28)
        self.l_ic.pack(pady=(9, 0))
        self.l_tx = ctk.CTkLabel(self, text=texto, font=t.F(12), text_color=cor, height=16)
        self.l_tx.pack(pady=(0, 8))
        if cmd:
            for w in (self, self.l_ic, self.l_tx):
                w.bind("<Button-1>", lambda e: self.cmd())
                w.bind("<Enter>", lambda e: self._hover(True))
                w.bind("<Leave>", lambda e: self._hover(False))
                w.configure(cursor="hand2")

    def _hover(self, dentro):
        if self.ativo:
            self.configure(fg_color=t.CIANO_ESC_HOVER if dentro else t.CIANO_ESC)
        else:
            self.configure(fg_color=t.TILE_HOVER if dentro else t.TILE)

    def pintar(self, ativo, apagado=False):
        """Selecionado: ciano com borda acesa. Ar desligado: tudo esmaecido."""
        if (ativo, apagado) == self._pintura:
            return
        self._pintura, self.ativo = (ativo, apagado), ativo
        if ativo:
            cor, fundo, borda = t.BRANCO, t.CIANO_ESC, t.BORDA_ATIVO
        elif apagado:
            cor, fundo, borda = t.OFF_TXT, t.OFF_TILE, t.OFF_BORDA
        else:
            cor, fundo, borda = t.TEXTO, t.TILE, t.BORDA
        self.configure(fg_color=fundo, border_color=borda)
        self.l_ic.configure(image=t.icone(self.nome, cor, 22))
        self.l_tx.configure(text_color=cor)


class Mostrador:
    """Arco de temperatura de 16 a 30 °C."""

    def __init__(self, pai, tam=200):
        self.tam = tam
        self._ultimo = None
        self.cv = ctk.CTkCanvas(pai, width=tam, height=int(tam * 0.88), bg=t.CARTAO, highlightthickness=0)
        self.cv.pack()

    def desenhar(self, alvo, ligado, linha1, linha2, fundo):
        args = (alvo, ligado, linha1, linha2, fundo)
        if args == self._ultimo:
            return   # nada mudou: não redesenha
        self._ultimo = args
        cv, tam = self.cv, self.tam
        cv.delete("all")
        cv.configure(bg=fundo)
        cx, cy, r = tam / 2, tam / 2 + 4, tam / 2 - 20
        caixa = (cx - r, cy - r, cx + r, cy + r)
        for i in range(29):
            a = math.radians(225 - 270 * i / 28)
            r1, r2 = r + 10, r + (16 if i % 7 == 0 else 13)
            cv.create_line(cx + r1 * math.cos(a), cy - r1 * math.sin(a), cx + r2 * math.cos(a),
                           cy - r2 * math.sin(a), fill=t.TRACO_ON if ligado else t.TRILHO)
        cv.create_arc(*caixa, start=225, extent=-270, style="arc", outline=t.TRILHO, width=12)
        frac = 0.0 if alvo is None else max(0.0, min(1.0, (float(alvo) - TEMP_MIN) / (TEMP_MAX - TEMP_MIN)))
        cor = t.CIANO if ligado else t.ARCO_OFF
        if frac > 0:
            cv.create_arc(*caixa, start=225, extent=-270 * frac, style="arc", outline=cor, width=12)
        a = math.radians(225 - 270 * frac)
        kx, ky = cx + r * math.cos(a), cy - r * math.sin(a)
        cv.create_oval(kx - 10, ky - 10, kx + 10, ky + 10, fill=t.BRANCO if ligado else t.CINZA, outline=cor, width=3)
        cv.create_text(cx, cy - 32, text=linha1, fill=t.CINZA, font=(t.FONTE, 11))
        cv.create_text(cx, cy + 4, text=f"{graus(alvo)}°", fill=t.BRANCO if ligado else t.CINZA,
                       font=(t.FONTE, 38, "bold"))
        cv.create_text(cx, cy + 42, text=linha2, fill=t.CINZA, font=(t.FONTE, 10))
        cv.create_text(cx - r + 8, cy + r, text="16°", fill=t.APAGADO, font=(t.FONTE, 10))
        cv.create_text(cx + r - 8, cy + r, text="30°", fill=t.APAGADO, font=(t.FONTE, 10))


def floco_arcasa(tam, angulo=0):
    """O floco do ícone do ArCasa (assets/floco.png), girado se pedir. Guardado em cache."""
    chave = (tam, round(angulo, 1))
    cache = floco_arcasa.__dict__.setdefault("cache", {})
    if chave not in cache:
        try:
            from PIL import Image
            base = floco_arcasa.__dict__.get("base")
            if base is None:
                base = floco_arcasa.base = Image.open(t.PASTA_ASSETS / "floco.png").convert("RGBA")
            img = base.rotate(-angulo, resample=Image.BICUBIC) if angulo else base
            cache[chave] = ctk.CTkImage(light_image=img, dark_image=img, size=(tam, tam))
        except Exception:
            cache[chave] = t.icone("floco", t.CIANO, tam)
    return cache[chave]


class Carregando:
    """O floco do ArCasa girando no meio da janela por alguns segundos ("Atualizando…").

    No Windows o cartão é uma janelinha com cantos transparentes (cantos redondos de verdade, sem
    "quadrado" escuro atrás). O giro é a volta inteira (360°) em 72 quadros, para não dar "pulo".
    """
    QUADROS, PASSO_MS, TAM = 72, 25, 104
    LARG, ALT = 240, 200
    COR_TRANSPARENTE = "#010203"

    def __init__(self, root, texto="Atualizando…", duracao_ms=2500):
        self.root = root
        self.quadros = [floco_arcasa(self.TAM, 360 * n / self.QUADROS) for n in range(self.QUADROS)]
        self.janela = self._janela_transparente()
        pai = self.janela or root
        self.caixa = ctk.CTkFrame(pai, fg_color=t.CARTAO, corner_radius=22, border_width=2,
                                  border_color=t.BORDA_ATIVO, width=self.LARG, height=self.ALT,
                                  bg_color=self.COR_TRANSPARENTE if self.janela else "transparent")
        if self.janela:
            self.caixa.pack()
        else:
            self.caixa.place(relx=0.5, rely=0.5, anchor="center")
            self.caixa.lift()
        self.caixa.pack_propagate(False)
        self.l_icone = ctk.CTkLabel(self.caixa, text="", image=self.quadros[0], height=self.TAM + 8)
        self.l_icone.pack(pady=(26, 6))
        ctk.CTkLabel(self.caixa, text=texto, font=t.F(16, True), text_color=t.BRANCO).pack()
        self.i = 0
        self._girar()
        root.after(duracao_ms, self.fechar)

    def _janela_transparente(self):
        try:
            janela = ctk.CTkToplevel(self.root)
            janela.overrideredirect(True)
            janela.configure(fg_color=self.COR_TRANSPARENTE)
            janela.attributes("-transparentcolor", self.COR_TRANSPARENTE)   # só existe no Windows
            janela.attributes("-topmost", True)
            self.root.update_idletasks()
            x = self.root.winfo_rootx() + (self.root.winfo_width() - self.LARG) // 2
            y = self.root.winfo_rooty() + (self.root.winfo_height() - self.ALT) // 2
            janela.geometry(f"{self.LARG}x{self.ALT}+{x}+{y}")
            return janela
        except Exception:
            try:
                janela.destroy()
            except Exception:
                pass
            return None

    @property
    def aberto(self):
        return self.caixa.winfo_exists()

    def _girar(self):
        if not self.caixa.winfo_exists():
            return
        self.l_icone.configure(image=self.quadros[self.i % self.QUADROS])
        self.i += 1
        self.root.after(self.PASSO_MS, self._girar)

    def fechar(self):
        alvo = self.janela or self.caixa
        if alvo.winfo_exists():
            alvo.destroy()


class Dica:
    """Textinho que aparece ao passar o mouse em cima de um botão só com ícone."""

    def __init__(self, widget, texto=""):
        self.widget, self.texto, self.janela = widget, texto, None
        widget.bind("<Enter>", lambda e: self.mostrar(), add="+")
        widget.bind("<Leave>", lambda e: self.esconder(), add="+")

    def mostrar(self):
        if self.janela or not self.texto:
            return
        import tkinter as tk
        self.janela = tk.Toplevel(self.widget)
        self.janela.overrideredirect(True)
        self.janela.attributes("-topmost", True)
        tk.Label(self.janela, text=self.texto, bg=t.CARTAO, fg=t.BRANCO, font=(t.FONTE, 10), padx=10, pady=6,
                 highlightthickness=1, highlightbackground=t.BORDA_ATIVO).pack()
        self.janela.update_idletasks()
        x = self.widget.winfo_rootx() + self.widget.winfo_width() // 2 - self.janela.winfo_width() // 2
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 6
        self.janela.geometry(f"+{x}+{y}")

    def esconder(self):
        if self.janela:
            self.janela.destroy()
            self.janela = None


def etiqueta(pai, texto="", icone_nome=None, cor_icone=t.CIANO, negrito=False, comando=None):
    """Pílula arredondada (selo da marca, avisos, manutenção)."""
    return ctk.CTkButton(pai, text=texto, image=t.icone(icone_nome, cor_icone, 14) if icone_nome else None,
                         compound="left", font=t.F(12, negrito), corner_radius=13, height=26, width=10,
                         border_spacing=8, border_width=1, border_color=t.BORDA, fg_color=t.TILE,
                         hover=comando is not None, hover_color=t.TILE_HOVER, text_color=t.BRANCO,
                         command=comando)


def botao(pai, texto="", comando=None, **estilo):
    """Botão no estilo padrão do ArCasa (fundo de sub-cartão, borda sutil)."""
    base = dict(corner_radius=10, font=t.F(13), fg_color=t.TILE, hover_color=t.TILE_HOVER, text_color=t.TEXTO,
                border_width=1, border_color=t.BORDA)
    return ctk.CTkButton(pai, text=texto, command=comando, **{**base, **estilo})
