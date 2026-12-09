"""Janela "Celulares e contas": endereço para abrir no celular, cadastros para aprovar e contas ativas."""
import datetime as dt

import customtkinter as ctk

from app.desktop import tema as t
from app.desktop.componentes import botao
from app.desktop.manutencao import usar_icone
from app.dominio.contas import ErroConta


class JanelaContas(ctk.CTkToplevel):
    def __init__(self, root, contas, endereco, ao_mudar=None):
        super().__init__(root)
        self.contas, self.ao_mudar = contas, ao_mudar
        self.title("ArCasa · Celulares e contas")
        self.configure(fg_color=t.FUNDO)
        self.attributes("-topmost", True)
        self.resizable(False, False)
        self.geometry(f"600x620+{root.winfo_rootx() + 340}+{root.winfo_rooty() + 90}")
        self.after(250, lambda: usar_icone(self))

        cab = ctk.CTkFrame(self, fg_color="transparent")
        cab.pack(anchor="w", padx=20, pady=(16, 4))
        ctk.CTkLabel(cab, text="", image=t.icone("wifi", t.CIANO, 20), width=36, height=36, corner_radius=10,
                     fg_color=t.CIANO_ESC).pack(side="left", padx=(0, 10))
        ctk.CTkLabel(cab, text="Celulares e contas", font=t.F(18, True), text_color=t.BRANCO).pack(side="left")

        caixa = ctk.CTkFrame(self, fg_color=t.CARTAO, corner_radius=14, border_width=1, border_color=t.BORDA_CARTAO)
        caixa.pack(fill="x", padx=16, pady=(8, 6))
        ctk.CTkLabel(caixa, text="Endereço para abrir no celular (Wi-Fi de casa)", font=t.F(12), text_color=t.CINZA,
                     anchor="w").pack(fill="x", padx=14, pady=(10, 0))
        ctk.CTkLabel(caixa, text=endereco, font=t.F(16, True), text_color=t.CIANO, anchor="w").pack(
            fill="x", padx=14, pady=(0, 10))

        # situação do login: cartão com ícone (verde = protegido, amarelo = acesso livre)
        self.c_situacao = ctk.CTkFrame(self, corner_radius=12, border_width=1)
        self.c_situacao.pack(fill="x", padx=16, pady=(6, 2))
        self.i_situacao = ctk.CTkLabel(self.c_situacao, text="", width=28)
        self.i_situacao.pack(side="left", padx=(12, 6), pady=10)
        self.l_situacao = ctk.CTkLabel(self.c_situacao, text="", font=t.F(12), anchor="w", justify="left",
                                       wraplength=500)
        self.l_situacao.pack(side="left", fill="x", expand=True, padx=(0, 12), pady=10)
        ctk.CTkLabel(self, text="Contas", font=t.F(14, True), text_color=t.BRANCO, anchor="w").pack(
            fill="x", padx=20, pady=(10, 0))
        self.lista = ctk.CTkScrollableFrame(self, fg_color=t.CARTAO, corner_radius=14, height=250)
        self.lista.pack(fill="both", expand=True, padx=16, pady=(4, 8))
        rodape = ctk.CTkFrame(self, fg_color="transparent")
        rodape.pack(fill="x", padx=16, pady=(0, 12))
        botao(rodape, "Fechar", self.destroy, width=90, height=34, text_color=t.CINZA).pack(side="right")
        self.atualizar()

    def atualizar(self):
        usuarios = self.contas.usuarios()
        if any(u["aprovado"] for u in usuarios):
            texto, cor, fundo = ("Login ativo: só quem tem conta aprovada controla os ares pelo celular.",
                                 t.VERDE, t.VERDE_ESC)
        else:
            texto, cor, fundo = ("Ninguém aprovado ainda: o celular só mostra a tela de cadastro. "
                                 "Crie sua conta pelo celular e aprove aqui.", t.LARANJA_TXT, t.LARANJA_ESC)
        icone = "escudo"
        self.c_situacao.configure(fg_color=fundo, border_color=cor)
        self.i_situacao.configure(image=t.icone(icone, cor, 20))
        self.l_situacao.configure(text=texto, text_color=cor)
        for w in self.lista.winfo_children():
            w.destroy()
        if not usuarios:
            ctk.CTkLabel(self.lista, text="Nenhuma conta ainda.", font=t.F(12), text_color=t.APAGADO).pack(pady=20)
        for u in usuarios:
            self._linha(u)

    def _linha(self, u):
        nome, aprovado, criado_em, sessoes = u["nome"], u["aprovado"], u["criado_em"], u["sessoes"]
        f = ctk.CTkFrame(self.lista, fg_color=t.TILE if aprovado else t.LARANJA_ESC, corner_radius=12,
                         border_width=1, border_color=t.BORDA if aprovado else t.LARANJA_TXT)
        f.pack(fill="x", pady=4, padx=2)
        # botões primeiro (lado direito), para o texto nunca espremer os botões
        if aprovado:
            botao(f, "Remover", lambda: self._remover(nome), width=96, height=34, text_color=t.VERM_TXT,
                  hover_color=t.VERM_ESC, image=t.icone("lixeira", t.VERM_TXT, 14), compound="left").pack(
                side="right", padx=(6, 12))
            admin = u["admin"]
            botao(f, " Admin", lambda: self._admin(nome, not admin), width=86, height=34,
                  image=t.icone("escudo", t.BRANCO if admin else t.CINZA, 14), compound="left",
                  **({"fg_color": t.CIANO_ESC, "border_color": t.BORDA_ATIVO, "text_color": t.BRANCO}
                     if admin else {"text_color": t.CINZA})).pack(side="right")
        else:
            botao(f, "Recusar", lambda: self._remover(nome), width=90, height=34, text_color=t.VERM_TXT,
                  hover_color=t.VERM_ESC).pack(side="right", padx=(6, 12))
            botao(f, "Aprovar", lambda: self._aprovar(nome), width=96, height=34, font=t.F(13, True),
                  fg_color=t.CIANO, hover_color=t.CIANO_HOVER, text_color="#06202e", border_width=0,
                  image=t.icone("check", "#06202e", 14), compound="left").pack(side="right")
        avatar = ctk.CTkLabel(f, text=nome[:1].upper(), width=38, height=38, corner_radius=19, font=t.F(16, True),
                              fg_color=t.CIANO_ESC if aprovado else t.LARANJA_ESC,
                              text_color=t.BRANCO if aprovado else t.LARANJA_TXT)
        avatar.pack(side="left", padx=(12, 10), pady=10)
        esq = ctk.CTkFrame(f, fg_color="transparent")
        esq.pack(side="left", pady=8, fill="x", expand=True)
        ctk.CTkLabel(esq, text=nome, font=t.F(14, True), text_color=t.BRANCO, anchor="w", height=20).pack(anchor="w")
        try:
            desde = dt.datetime.fromisoformat(criado_em).strftime("%d/%m/%y")
        except ValueError:
            desde = "—"
        if aprovado:
            cel = f"{sessoes} celular{'es' if sessoes != 1 else ''}"
            detalhe = f"Ativa desde {desde} · {cel} conectado{'s' if sessoes != 1 else ''}"
        else:
            detalhe = f"Aguardando aprovação · pediu em {desde}"
        ctk.CTkLabel(esq, text=detalhe, font=t.F(11), text_color=t.CINZA if aprovado else t.LARANJA_TXT,
                     anchor="w", height=16).pack(anchor="w")

    def _aprovar(self, nome):
        self._fazer(self.contas.aprovar, nome)

    def _remover(self, nome):
        self._fazer(self.contas.remover, nome)

    def _admin(self, nome, admin):
        self._fazer(self.contas.definir_admin, nome, admin)

    def _fazer(self, acao, *args):
        try:
            acao(*args)
        except ErroConta as e:
            self.l_situacao.configure(text=str(e), text_color=t.VERM_TXT)
            self.c_situacao.configure(fg_color=t.VERM_ESC, border_color=t.VERM_TXT)
            self.i_situacao.configure(image=t.icone("escudo", t.VERM_TXT, 20))
            self.after(3500, self.atualizar)
            return
        self._mudou()

    def _mudou(self):
        self.atualizar()
        if self.ao_mudar:
            self.ao_mudar()
