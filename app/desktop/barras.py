"""Barra de cima (título, versão, celular, relógio, botões da janela) e barra de baixo (ações dos dois)."""
import datetime as dt

import customtkinter as ctk

from app.desktop import tema as t
from app.desktop.componentes import Dica, botao, floco_arcasa
from app.dominio.formatos import DIAS


class Cabecalho:
    def __init__(self, root, titulo, botoes_janela, abrir_celular=None):
        """botoes_janela: [(ícone, função)] da direita para a esquerda (fechar, minimizar…).

        abrir_celular: botão 📱🛡 (celulares e contas), logo depois do relógio.
        """
        fundo = ctk.CTkFrame(root, fg_color=t.CABECALHO, corner_radius=0)
        fundo.pack(fill="x")
        self.barra = ctk.CTkFrame(fundo, fg_color="transparent", height=50)
        self.barra.pack(fill="x", padx=20, pady=10)
        ctk.CTkFrame(root, fg_color=t.LINHA_CAB, height=2, corner_radius=0).pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(self.barra, text="", image=floco_arcasa(42), width=44, height=44).pack(side="left")
        self.bloco_titulo = ctk.CTkFrame(self.barra, fg_color="transparent")
        self.bloco_titulo.pack(side="left", padx=(10, 0))
        ctk.CTkLabel(self.bloco_titulo, text=titulo, font=t.F(18, True), text_color=t.BRANCO,
                     height=22).pack(anchor="w")
        sub = ctk.CTkFrame(self.bloco_titulo, fg_color="transparent")
        sub.pack(anchor="w")
        self.l_resumo = ctk.CTkLabel(sub, text="", font=t.F(12), text_color=t.CINZA, height=16)
        self.l_resumo.pack(side="left")
        self.l_versao = ctk.CTkLabel(sub, text="", font=t.F(11), text_color=t.APAGADO, height=16, cursor="hand2")
        self.l_versao.pack(side="left", padx=(12, 0))

        for nome, cmd in botoes_janela:
            botao(self.barra, "", cmd, image=t.icone(nome, t.BRANCO, 20), width=46, height=46).pack(
                side="right", padx=(8, 0))
        # celulares e contas: separado dos botões da janela por um espaço maior
        self.b_celular = botao(self.barra, "", abrir_celular, image=t.icone("celular_escudo", t.BRANCO, 22),
                               width=46, height=46)
        self.b_celular.pack(side="right", padx=(0, 6))
        self.dica_celular = Dica(self.b_celular, "Celulares e contas")
        # a bolinha fica no fundo do cabeçalho (e não na barra), para não ser cortada na borda de cima
        self.bolinha = ctk.CTkLabel(fundo, text="", width=20, height=20, corner_radius=10, font=t.F(11, True),
                                    fg_color=t.VERDE, text_color="#06202e")
        self._bolinha = None
        self._piscar = False
        self.l_hora = ctk.CTkLabel(self.barra, text="", font=t.F(22, True), text_color=t.BRANCO)
        self.l_hora.pack(side="right", padx=(0, 22))
        self.l_data = ctk.CTkLabel(self.barra, text="", font=t.F(12), text_color=t.CINZA)
        self.l_data.pack(side="right", padx=(0, 10))
        self._hora = None

    def arrastavel(self, ao_pegar, ao_arrastar, ao_soltar, ao_clique_duplo):
        for w in (self.barra, self.bloco_titulo, *self.bloco_titulo.winfo_children()):
            w.bind("<ButtonPress-1>", ao_pegar)
            w.bind("<B1-Motion>", ao_arrastar)
            w.bind("<ButtonRelease-1>", lambda e: ao_soltar())
            w.bind("<Double-Button-1>", lambda e: ao_clique_duplo())

    def indicar_celular(self, conectados, pendentes):
        """Bolinha no botão 📱🛡: amarela piscando = cadastro esperando; verde = celulares conectados."""
        if pendentes:
            estado = ("pendente", pendentes)
            dica = f"{pendentes} cadastro{'s' if pendentes > 1 else ''} esperando aprovação"
        elif conectados:
            estado = ("conectado", conectados)
            dica = f"Celulares e contas · {conectados} conectado{'s' if conectados > 1 else ''}"
        else:
            estado, dica = None, "Celulares e contas · nenhum celular conectado"
        self.dica_celular.texto = dica
        if estado == self._bolinha:
            return
        self._bolinha = estado
        if not estado:
            self.bolinha.place_forget()
            return
        tipo, n = estado
        self.bolinha.configure(text=str(min(n, 9)), fg_color=t.AMARELO if tipo == "pendente" else t.VERDE)
        self.bolinha.place(in_=self.b_celular, relx=1.0, rely=0.0, x=4, y=-6, anchor="ne")
        self.bolinha.lift()
        if tipo == "pendente" and not self._piscar:
            self._piscar = True
            self._piscar_bolinha(True)

    def _piscar_bolinha(self, aceso):
        if not self._bolinha or self._bolinha[0] != "pendente":
            self._piscar = False
            return
        self.bolinha.configure(fg_color=t.AMARELO if aceso else t.LARANJA_ESC,
                               text_color="#06202e" if aceso else t.AMARELO)
        self.bolinha.after(600, lambda: self._piscar_bolinha(not aceso))

    def relogio(self):
        agora = dt.datetime.now()
        hora = agora.strftime("%H:%M")
        if hora != self._hora:   # só redesenha quando o minuto vira
            self._hora = hora
            self.l_hora.configure(text=hora)
            self.l_data.configure(text=f"{DIAS[agora.weekday()]}, {agora.strftime('%d/%m')}")

    def mostrar(self, rotulo, texto, cor=None):
        if rotulo.cget("text") != texto or (cor and rotulo.cget("text_color") != cor):
            rotulo.configure(text=texto, **({"text_color": cor} if cor else {}))


class Rodape:
    def __init__(self, root, casa):
        self.casa = casa
        baixo = ctk.CTkFrame(root, fg_color="transparent")
        baixo.pack(fill="x", padx=16, pady=(12, 16))
        estilo = dict(height=54, font=t.F(15), compound="left", text_color=t.BRANCO)
        botao(baixo, "  Desligar os dois", casa.desligar_todos, image=t.icone("power", t.VERM_TXT, 18),
              **estilo, **t.DESLIGAR).pack(side="left", expand=True, fill="x", padx=6)
        botao(baixo, "  Ligar os dois", casa.ligar_todos, image=t.icone("floco", t.CIANO, 18),
              **estilo, **t.LIGAR).pack(side="left", expand=True, fill="x", padx=6)
        self.b_timer = botao(baixo, "", casa.ciclar_timer, image=t.icone("timer", t.CINZA, 18), **estilo,
                             **t.TIMER_OFF)
        self.b_timer.pack(side="left", expand=True, fill="x", padx=6)
        self.b_sync = botao(baixo, "", casa.sincronizar, height=54, font=t.F(14), fg_color=t.SYNC,
                            hover_color=t.CIANO_ESC, text_color=t.BRANCO, border_width=2,
                            border_color=t.BORDA_ATIVO)
        if casa.pode_sincronizar:
            self.b_sync.pack(side="left", expand=True, fill="x", padx=6)
        casa.ouvir(self.pintar)
        self.pintar()

    def pintar(self):
        c = self.casa
        timer = f"  {c.texto_timer}"
        if self.b_timer.cget("text") != timer:
            self.b_timer.configure(text=timer, **(t.TIMER_ON if c.timer_ativo else t.TIMER_OFF))
        titulo, legenda = c.texto_sync
        texto = f"{titulo}\n{legenda}" if legenda else f"  {titulo}"
        if self.b_sync.cget("text") != texto:
            self.b_sync.configure(text=texto)
