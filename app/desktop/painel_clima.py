"""Faixa do clima no topo do painel: agora, próximos 7 dias e dentro x fora de casa."""
import tkinter as tk

import customtkinter as ctk

from app.desktop import tema as t
from app.dominio.clima import dica_janela
from app.dominio.formatos import graus


class PainelClima:
    def __init__(self, pai, clima, casa):
        """clima: ControladorClima. casa: Casa (para as temperaturas de dentro)."""
        self.clima, self.casa = clima, casa
        self.f = ctk.CTkFrame(pai, fg_color=t.CARTAO, corner_radius=16, border_width=1,
                              border_color=t.BORDA_CARTAO, height=10)
        self._montar_agora()
        tk.Frame(self.f, bg=t.BORDA, width=1).pack(side="left", fill="y", pady=22, padx=6)
        self._montar_semana()
        tk.Frame(self.f, bg=t.BORDA, width=1).pack(side="left", fill="y", pady=22, padx=6)
        self._montar_dentro()
        clima.ouvir(self.pintar_previsao)
        casa.ouvir(self.pintar_dentro)

    def _montar_agora(self):
        agora = ctk.CTkFrame(self.f, fg_color="transparent", height=10)
        agora.pack(side="left", padx=(22, 10), pady=16)
        ctk.CTkLabel(agora, text=f" {self.clima.cidade} · agora", image=t.icone("pino", t.CINZA, 14),
                     compound="left", font=t.F(13), text_color=t.CINZA, height=18).pack(anchor="w")
        linha = ctk.CTkFrame(agora, fg_color="transparent")
        linha.pack(anchor="w")
        self.l_icone = ctk.CTkLabel(linha, text="☀", font=t.F(40), text_color=t.AMARELO)
        self.l_icone.pack(side="left")
        self.l_temp = ctk.CTkLabel(linha, text="--°", font=t.F(52, True), text_color=t.BRANCO)
        self.l_temp.pack(side="left", padx=(8, 0))
        self.l_desc = ctk.CTkLabel(agora, text="Carregando previsão…", font=t.F(14), text_color=t.CINZA, height=18)
        self.l_desc.pack(anchor="w")
        self.l_det = ctk.CTkLabel(agora, text="", font=t.F(12), text_color=t.APAGADO, height=16)
        self.l_det.pack(anchor="w")

    def _montar_semana(self):
        semana = ctk.CTkFrame(self.f, fg_color="transparent", height=10)
        semana.pack(side="left", padx=14, pady=16, fill="x", expand=True)
        self.dias = []
        for i in range(7):
            hoje = i == 0
            quadro = ctk.CTkFrame(semana, fg_color=t.HOJE if hoje else t.TILE, corner_radius=10, height=10,
                                  border_width=2 if hoje else 1, border_color=t.BORDA_ATIVO if hoje else t.BORDA)
            quadro.pack(side="left", expand=True, fill="x", padx=4)
            nome = ctk.CTkLabel(quadro, text="--", font=t.F(15, True), text_color=t.BRANCO, height=20)
            nome.pack(pady=(10, 0))
            icone = ctk.CTkLabel(quadro, text="☁", font=t.F(28), height=36)
            icone.pack()
            maxima = ctk.CTkLabel(quadro, text="--°", font=t.F(17, True), text_color=t.BRANCO, height=20)
            maxima.pack()
            minima = ctk.CTkLabel(quadro, text="--°", font=t.F(13), text_color=t.CINZA, height=16)
            minima.pack()
            chuva = ctk.CTkLabel(quadro, text="", font=t.F(12), text_color=t.CIANO, height=16)
            chuva.pack(pady=(0, 8))
            self.dias.append((nome, icone, maxima, minima, chuva))

    def _montar_dentro(self):
        dentro = ctk.CTkFrame(self.f, fg_color="transparent", height=10)
        dentro.pack(side="left", padx=(14, 22), pady=16)
        ctk.CTkLabel(dentro, text="Dentro de casa", font=t.F(13), text_color=t.CINZA, height=18).pack(anchor="w")
        self.l_dentro = ctk.CTkLabel(dentro, text="", font=t.F(15), text_color=t.BRANCO, justify="left", anchor="w")
        self.l_dentro.pack(anchor="w", pady=(4, 0))
        self.l_dica = ctk.CTkLabel(dentro, text="", font=t.F(12), text_color=t.CIANO, wraplength=190,
                                   justify="left", anchor="w")
        self.l_dica.pack(anchor="w", pady=(6, 0))

    # ---------- pintura ----------
    def pintar_previsao(self):
        p = self.clima.previsao
        if self.clima.falhou and not p:
            self.l_desc.configure(text="Sem previsão no momento")
            return
        if not p:
            return
        self.l_icone.configure(text=p.icone)
        self.l_temp.configure(text=f"{p.temp}°")
        self.l_desc.configure(text=p.desc)
        self.l_det.configure(text=p.detalhe)
        for (nome, icone, maxima, minima, chuva), dia in zip(self.dias, p.dias):
            nome.configure(text=dia.nome)
            icone.configure(text=dia.icone)
            maxima.configure(text=f"{dia.maxima}°")
            minima.configure(text=f"{dia.minima}°")
            chuva.configure(text=f"💧 {dia.chuva}%" if dia.chuva else "")
        self.pintar_dentro()

    def pintar_dentro(self):
        texto = "\n".join(f"{ar.comodo}  {graus(ar.estado.ambiente)}°" for ar in self.casa.ares)
        if texto != self.l_dentro.cget("text"):
            self.l_dentro.configure(text=texto)
        fora = self.clima.previsao.temp_exata if self.clima.previsao else None
        dica = dica_janela(fora, self.casa.temperaturas_dentro())
        if dica and dica != self.l_dica.cget("text"):
            self.l_dica.configure(text=dica)
