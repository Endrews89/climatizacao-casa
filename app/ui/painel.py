"""
Painel em tela cheia para o tablet (3ª tela do PC, 1280x800).
- Previsão do tempo no topo
- Os dois ares lado a lado
- Ações para os dois na barra de baixo

Rodar (na raiz do projeto):  .venv/Scripts/python.exe -m app.ui.painel
"""
import datetime as dt
import logging
import math
import os
import subprocess
import sys
import time

import tkinter as tk

import customtkinter as ctk

from app import manutencao
from app.aparelhos.lg import LG
from app.aparelhos.midea import Midea
from app.clima import Clima, tempo
import json

from app.config import ARQ_ENV, ICONE, INSTALADO, PASTA_ASSETS, PASTA_DADOS, RAIZ, lg_config, midea_config, preferencias

ARQ_JANELA = PASTA_DADOS / "painel_janela.json"
MIN_LARG, MIN_ALT = 1200, 780
from app.motor import Motor
from app.ui.bandeja import Bandeja
from app import atualizador_pc
from app.web.servidor import PORTA_PADRAO, ServidorCelular

ctk.set_appearance_mode("dark")

LARG, ALT = 1280, 800
ATUALIZAR_SEG = 15
CLIMA_MIN = 30

# ---------- paleta do ArCasa: cores medidas direto na imagem de referência (Gemini) ----------
FUNDO = "#0b1622"          # fundo da janela (com as linhas de circuito por cima)
CABECALHO = "#132634"      # barra superior
LINHA_CAB = "#2d3e51"      # linha embaixo da barra superior
PAINEL = "#192d3d"         # cartão do clima
CARTAO = "#192d3d"         # cartões dos ares
CARTAO_ON = "#1a2f40"
BORDA_CARTAO = "#33495c"   # borda dos cartões grandes
BORDA = "#3b526a"          # borda dos botões / sub-cartões
BORDA_CIANO = "#3d7d9c"    # cartão ligado
BORDA_ATIVO = "#5fb3d6"    # botão ativo, "Hoje" e sincronizar (ciano aceso)
CIANO = "#38bdf8"
CIANO_ARCO = "#38bdf8"     # arco de temperatura e ícones acesos
CIANO_HOVER = "#22a6e0"
CIANO_ESC = "#275a73"      # fundo do botão ativo
CIANO_ESC_HOVER = "#2e6683"
CIANO_TXT = "#ffffff"      # texto dos ativos
HOJE = "#255771"           # fundo do card "Hoje"
SYNC = "#1d4054"           # fundo do botão sincronizar
TRILHO = "#2c3e50"         # trilha do arco
TILE = "#273d51"           # botões e sub-cartões
TILE_HOVER = "#30485f"
OFF_TILE = "#1f3142"       # aparelho desligado
OFF_BORDA = "#2d3e50"
OFF_TXT = "#8794a3"
BRANCO = "#f8fafc"
CINZA = "#94a3b8"
APAGADO = "#64748b"
AMARELO = "#fbbf24"
VERDE = "#22c55e"
VERDE_ESC = "#0f2e22"
LARANJA_ESC = "#3a3220"
LARANJA_TXT = "#fbbf24"
VERM_ESC = "#3a1f26"
VERM_TXT = "#f87171"
TMIN, TMAX = 16.0, 30.0

# ícones de linha do design system: PNG brancos em assets/icones, recoloridos na hora
_CACHE_ICONES = {}


def icone(nome, cor=CINZA, tam=18):
    chave = (nome, cor, tam)
    if chave not in _CACHE_ICONES:
        try:
            from PIL import Image
            base = Image.open(PASTA_ASSETS / "icones" / f"{nome}.png").convert("RGBA")
            r, g, b = (int(cor[i:i + 2], 16) for i in (1, 3, 5))
            pintado = Image.new("RGBA", base.size, (r, g, b, 255))
            pintado.putalpha(base.getchannel("A"))
            _CACHE_ICONES[chave] = ctk.CTkImage(light_image=pintado, dark_image=pintado, size=(tam, tam))
        except Exception:
            _CACHE_ICONES[chave] = None
    return _CACHE_ICONES[chave]


def nome_icone_comodo(nome):
    return "sofa" if "sala" in nome.lower() or "living" in nome.lower() else "monitor"


DIAS = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]

# código de tempo WMO -> (ícone, descrição)
def F(t, b=False):
    return ctk.CTkFont(family="Segoe UI", size=t, weight="bold" if b else "normal")


def fmt(v):
    if v is None:
        return "--"
    return f"{float(v):.1f}".rstrip("0").rstrip(".").replace(".", ",")


def curto(txt, n=20):
    return txt if len(txt) <= n else txt[: n - 1] + "…"


# =====================================================================
class PainelClima:
    def __init__(self, pai, root, clima, cidade, cartoes):
        self.root, self.clima, self.cartoes = root, clima, cartoes
        self.f = ctk.CTkFrame(pai, fg_color=PAINEL, corner_radius=16, border_width=1, border_color=BORDA_CARTAO, height=10)
        self.f.pack(fill="x", padx=16, pady=(0, 12))

        # agora
        agora = ctk.CTkFrame(self.f, fg_color="transparent", height=10)
        agora.pack(side="left", padx=(22, 10), pady=16)
        ctk.CTkLabel(agora, text=f" {cidade} · agora", image=icone("pino", CINZA, 14), compound="left",
                     font=F(13), text_color=CINZA, height=18).pack(anchor="w")
        linha = ctk.CTkFrame(agora, fg_color="transparent")
        linha.pack(anchor="w")
        self.l_icone = ctk.CTkLabel(linha, text="☀", font=F(40), text_color=AMARELO)
        self.l_icone.pack(side="left")
        self.l_temp = ctk.CTkLabel(linha, text="--°", font=F(52, True), text_color=BRANCO)
        self.l_temp.pack(side="left", padx=(8, 0))
        self.l_desc = ctk.CTkLabel(agora, text="Carregando previsão…", font=F(14), text_color=CINZA, height=18)
        self.l_desc.pack(anchor="w")
        self.l_det = ctk.CTkLabel(agora, text="", font=F(12), text_color=APAGADO, height=16)
        self.l_det.pack(anchor="w")

        tk.Frame(self.f, bg=BORDA, width=1).pack(side="left", fill="y", pady=22, padx=(6, 6))

        # semana
        semana = ctk.CTkFrame(self.f, fg_color="transparent", height=10)
        semana.pack(side="left", padx=14, pady=16, fill="x", expand=True)
        self.dias = []
        for i in range(7):
            d = ctk.CTkFrame(semana, fg_color=TILE, corner_radius=10, height=10, border_width=1, border_color=BORDA)
            d.pack(side="left", expand=True, fill="x", padx=4)
            nome = ctk.CTkLabel(d, text="--", font=F(15, True), text_color=BRANCO, height=20)
            nome.pack(pady=(10, 0))
            ic = ctk.CTkLabel(d, text="☁", font=F(28), height=36)
            ic.pack()
            mx = ctk.CTkLabel(d, text="--°", font=F(17, True), text_color=BRANCO, height=20)
            mx.pack()
            mn = ctk.CTkLabel(d, text="--°", font=F(13), text_color=CINZA, height=16)
            mn.pack()
            ch = ctk.CTkLabel(d, text="", font=F(12), text_color=CIANO, height=16)
            ch.pack(pady=(0, 8))
            self.dias.append((d, nome, ic, mx, mn, ch))

        tk.Frame(self.f, bg=BORDA, width=1).pack(side="left", fill="y", pady=22, padx=(6, 6))

        # dentro x fora
        dentro = ctk.CTkFrame(self.f, fg_color="transparent", height=10)
        dentro.pack(side="left", padx=(14, 22), pady=16)
        ctk.CTkLabel(dentro, text="Dentro de casa", font=F(13), text_color=CINZA, height=18).pack(anchor="w")
        self.l_dentro = ctk.CTkLabel(dentro, text="", font=F(15), text_color=BRANCO, justify="left", anchor="w")
        self.l_dentro.pack(anchor="w", pady=(4, 0))
        self.l_dica = ctk.CTkLabel(dentro, text="", font=F(12), text_color=CIANO, wraplength=190,
                                   justify="left", anchor="w")
        self.l_dica.pack(anchor="w", pady=(6, 0))
        self.fora = None
        self.cidade = cidade
        self.web = None

    def atualizar_clima(self):
        self.clima.buscar(lambda fut: self.root.after(0, self._aplicar, fut))

    def _aplicar(self, fut):
        try:
            d = fut.result()
            c, dia = d["current"], d["daily"]
        except Exception as e:
            logging.warning("Clima: %s", e)
            self.l_desc.configure(text="Sem previsão no momento")
            return
        ic, desc = tempo(c.get("weather_code"))
        self.fora = c.get("temperature_2m")
        self.l_icone.configure(text=ic)
        self.l_temp.configure(text=f"{round(self.fora)}°")
        self.l_desc.configure(text=desc)
        self.l_det.configure(text=f"Sensação {round(c.get('apparent_temperature', 0))}° · Umidade {c.get('relative_humidity_2m', '--')}%")
        self.web = {"cidade": self.cidade, "icone": ic, "temp": round(self.fora), "desc": desc,
                    "det": self.l_det.cget("text"),
                    "max": round(dia["temperature_2m_max"][0]), "min": round(dia["temperature_2m_min"][0]),
                    "dias": [{"nome": "Hoje" if i == 0 else DIAS[dt.date.fromisoformat(dia["time"][i]).weekday()],
                              "icone": tempo(dia["weather_code"][i])[0],
                              "max": round(dia["temperature_2m_max"][i]), "min": round(dia["temperature_2m_min"][i]),
                              "chuva": (dia.get("precipitation_probability_max") or [None] * 7)[i]}
                             for i in range(min(7, len(dia["time"])))]}
        for i, (f, nome, icl, mx, mn, ch) in enumerate(self.dias):
            data = dt.date.fromisoformat(dia["time"][i])
            nome.configure(text="Hoje" if i == 0 else DIAS[data.weekday()])
            icl.configure(text=tempo(dia["weather_code"][i])[0])
            mx.configure(text=f"{round(dia['temperature_2m_max'][i])}°")
            mn.configure(text=f"{round(dia['temperature_2m_min'][i])}°")
            p = (dia.get("precipitation_probability_max") or [None] * 7)[i]
            ch.configure(text=f"💧 {p}%" if p else "")
            f.configure(fg_color=HOJE if i == 0 else TILE, border_color=BORDA_ATIVO if i == 0 else BORDA,
                        border_width=2 if i == 0 else 1)
        self.atualizar_dentro()

    def atualizar_dentro(self):
        linhas, temps = [], []
        for c in self.cartoes:
            amb = c.ambiente()
            if amb is not None:
                temps.append(amb)
            linhas.append(f"{c.comodo}  {fmt(amb)}°")
        self.l_dentro.configure(text="\n".join(linhas))
        if self.fora is not None and temps:
            dif = self.fora - sum(temps) / len(temps)
            if dif > 1:
                dica = f"Fora está {fmt(abs(dif))}° mais quente"
            elif dif < -1:
                dica = f"Fora está {fmt(abs(dif))}° mais fresco — vale abrir a janela"
            else:
                dica = "Dentro e fora estão parecidos"
            self.l_dica.configure(text=dica)


# =====================================================================
# Mostrador
# =====================================================================
class Mostrador:
    def __init__(self, pai, tam=200):
        self.tam = tam
        self.cv = ctk.CTkCanvas(pai, width=tam, height=int(tam * 0.88), bg=CARTAO, highlightthickness=0)
        self.cv.pack()

    def desenhar(self, alvo, ligado, l1, l2, fundo):
        cv, t = self.cv, self.tam
        cv.delete("all")
        cv.configure(bg=fundo)
        cx, cy, r = t / 2, t / 2 + 4, t / 2 - 20
        caixa = (cx - r, cy - r, cx + r, cy + r)
        for i in range(29):
            a = math.radians(225 - 270 * i / 28)
            r1, r2 = r + 10, r + (16 if i % 7 == 0 else 13)
            cv.create_line(cx + r1 * math.cos(a), cy - r1 * math.sin(a), cx + r2 * math.cos(a),
                           cy - r2 * math.sin(a), fill="#2b4258" if ligado else TRILHO)
        cv.create_arc(*caixa, start=225, extent=-270, style="arc", outline=TRILHO, width=12)
        frac = 0.0 if alvo is None else max(0.0, min(1.0, (float(alvo) - TMIN) / (TMAX - TMIN)))
        cor = CIANO_ARCO if ligado else "#3b4b5c"
        if frac > 0:
            cv.create_arc(*caixa, start=225, extent=-270 * frac, style="arc", outline=cor, width=12)
        a = math.radians(225 - 270 * frac)
        kx, ky = cx + r * math.cos(a), cy - r * math.sin(a)
        cv.create_oval(kx - 10, ky - 10, kx + 10, ky + 10, fill=BRANCO if ligado else CINZA, outline=cor, width=3)
        cv.create_text(cx, cy - 32, text=l1, fill=CINZA, font=("Segoe UI", 11))
        cv.create_text(cx, cy + 4, text=f"{fmt(alvo)}°", fill=BRANCO if ligado else CINZA,
                       font=("Segoe UI", 38, "bold"))
        cv.create_text(cx, cy + 42, text=l2, fill=CINZA, font=("Segoe UI", 10))
        cv.create_text(cx - r + 8, cy + r, text="16°", fill=APAGADO, font=("Segoe UI", 10))
        cv.create_text(cx + r - 8, cy + r, text="30°", fill=APAGADO, font=("Segoe UI", 10))


# =====================================================================
# Cartão de um ar
# =====================================================================
ACOES = {"COOL": "Refrigerando até", "FAN": "Ventilando", "AIR_DRY": "Desumidificando",
         2: "Refrigerando até", 5: "Ventilando", 3: "Desumidificando", 1: "Automático em"}

# modos e velocidades em comum (para sincronizar): chave neutra -> rótulo/ícone
MODOS = [("frio", "floco", "Frio"), ("vent", "vent", "Ventilar"), ("desum", "gota", "Desumid."), ("auto", "auto", "Auto")]
VENTOS = [("baixa", "Baixa"), ("media", "Média"), ("alta", "Alta"), ("auto", "Auto")]


class BotaoIcone(ctk.CTkFrame):
    """Botão com ícone em cima e texto embaixo (modos de operação)."""

    def __init__(self, pai, icone_nome, texto, cmd):
        super().__init__(pai, fg_color=TILE if cmd else OFF_TILE, corner_radius=10, height=68, border_width=1,
                         border_color=BORDA if cmd else OFF_BORDA)
        self.cmd, self.ativo, self.nome, self.apagado = cmd, False, icone_nome, False
        cor = CINZA if cmd else "#33414f"
        self.l_ic = ctk.CTkLabel(self, text="", image=icone(icone_nome, cor, 22), height=28)
        self.l_ic.pack(pady=(9, 0))
        self.l_tx = ctk.CTkLabel(self, text=texto, font=F(12), text_color=cor, height=16)
        self.l_tx.pack(pady=(0, 8))
        if cmd:
            for w in (self, self.l_ic, self.l_tx):
                w.bind("<Button-1>", lambda e: self.cmd())
                w.bind("<Enter>", lambda e: self._hover(True))
                w.bind("<Leave>", lambda e: self._hover(False))
                w.configure(cursor="hand2")

    def _hover(self, dentro):
        if self.ativo:
            self.configure(fg_color=CIANO_ESC_HOVER if dentro else CIANO_ESC)
        else:
            self.configure(fg_color=TILE_HOVER if dentro else TILE)

    def pintar(self, ativo, apagado=False):
        """Selecionado: ciano translúcido com borda ciano. Ar desligado: tudo esmaecido."""
        self.ativo = ativo
        if ativo:
            cor, fundo, borda = CIANO_TXT, CIANO_ESC, BORDA_ATIVO
        elif apagado:
            cor, fundo, borda = OFF_TXT, OFF_TILE, OFF_BORDA
        else:
            cor, fundo, borda = "#e2e8f0", TILE, BORDA
        self.configure(fg_color=fundo, border_color=borda)
        self.l_ic.configure(image=icone(self.nome, cor, 22))
        self.l_tx.configure(text_color=cor)


class Cartao:
    MAPA_MODO = {}   # chave neutra -> código do aparelho
    MAPA_VENTO = {}
    EXTRAS = []      # [(chave, ícone, rótulo)]
    INFOS = []       # [(chave, ícone, rótulo)]

    def __init__(self, pai, root, nome, comodo, icone_comodo, marca, ao_mudar):
        self.root, self.comodo, self.icone_comodo, self.ao_mudar = root, comodo, icone_comodo, ao_mudar
        self.ligado = None
        self.web = {"ligado": False, "alvo": None, "ambiente": None, "modo": None, "vento": None,
                    "linha": "Conectando…", "extras": {}, "infos": {},
                    "pill": ["◌ Conectando…", LARANJA_ESC, LARANJA_TXT], "manut": ["", TILE, CINZA]}
        self.inv_modo = {v: k for k, v in self.MAPA_MODO.items()}
        self.inv_vento = {v: k for k, v in self.MAPA_VENTO.items()}

        self.f = ctk.CTkFrame(pai, fg_color=CARTAO, corner_radius=16, border_width=1, border_color=BORDA_CARTAO)

        # cabeçalho
        topo = ctk.CTkFrame(self.f, fg_color="transparent")
        topo.pack(fill="x", padx=20, pady=(16, 0))
        # botão liga/desliga (estilo app: redondo, azul quando ligado)
        bloco_power = ctk.CTkFrame(topo, fg_color="transparent")
        bloco_power.pack(side="right", padx=(12, 0))
        self.b_power = ctk.CTkButton(bloco_power, text="", image=icone("power", CINZA, 24), width=78, height=46,
                                     corner_radius=23, fg_color=TILE, hover_color=TILE_HOVER, border_width=2,
                                     border_color=BORDA, command=lambda: self.ligar(not self.ligado))
        self.b_power.pack()
        self.l_power = ctk.CTkLabel(bloco_power, text="OFF", font=F(12, True), text_color=APAGADO, height=16)
        self.l_power.pack(pady=(3, 0))
        esq = ctk.CTkFrame(topo, fg_color="transparent")
        esq.pack(side="left", fill="x", expand=True)
        linha_nome = ctk.CTkFrame(esq, fg_color="transparent")
        linha_nome.pack(anchor="w")
        # ícone do cômodo dentro de um "badge" (quadradinho ciano translúcido)
        self.badge = ctk.CTkLabel(linha_nome, text="", image=icone(nome_icone_comodo(comodo), BRANCO, 28), width=32,
                                  height=32, fg_color="transparent")
        self.badge.pack(side="left", padx=(0, 10))
        self.l_nome = ctk.CTkLabel(linha_nome, text=comodo, font=F(22, True), text_color=BRANCO,
                                   anchor="w", height=26)
        self.l_nome.pack(side="left")
        sub = ctk.CTkFrame(esq, fg_color="transparent")
        sub.pack(anchor="w", pady=(2, 0))
        # selo da marca no estilo do ArCasa: ícone da conexão (nuvem = LG ThinQ, Wi-Fi = Midea na rede local)
        ic_marca = "nuvem" if "lg" in marca.lower() else "wifi"
        ctk.CTkButton(sub, text=f" {marca}", image=icone(ic_marca, CIANO, 14), compound="left", font=F(12, True),
                      corner_radius=13, height=26, width=10, border_spacing=8, hover=False, border_width=1,
                      border_color=BORDA, fg_color=TILE, text_color=BRANCO).pack(side="left")
        self.pill = ctk.CTkButton(sub, text="◌ Conectando…", font=F(12), corner_radius=13, height=26, width=10,
                                  border_spacing=8, hover=False, border_width=1, border_color=LARANJA_TXT,
                                  fg_color=LARANJA_ESC, text_color=LARANJA_TXT)
        self.pill.pack(side="left", padx=(10, 0))
        self.b_manut = ctk.CTkButton(sub, text="…", image=icone("escudo", CINZA, 14), compound="left",
                                     height=26, width=10, corner_radius=13, font=F(12), border_width=1,
                                     border_spacing=8, anchor="center",
                                     fg_color=TILE, hover_color=TILE_HOVER, text_color=CINZA,
                                     command=self.abrir_manutencao)
        self.b_manut.pack(side="left", padx=(8, 0))
        self.sensor_filtro = False

        corpo = ctk.CTkFrame(self.f, fg_color="transparent")
        corpo.pack(fill="both", expand=True, padx=16, pady=(8, 16))

        # esquerda: mostrador + / −
        esq = ctk.CTkFrame(corpo, fg_color="transparent")
        esq.pack(side="left", padx=(0, 10))
        self.mostrador = Mostrador(esq)
        bt = ctk.CTkFrame(esq, fg_color="transparent")
        bt.pack(pady=(2, 0))
        for txt, d in (("−", -1), ("+", 1)):
            ctk.CTkButton(bt, text=txt, width=56, height=56, corner_radius=28, font=F(24),
                          fg_color=TILE, hover_color=TILE_HOVER, text_color=BRANCO, border_width=1, border_color=BORDA,
                          command=lambda s=d: self.mudar_temp(0.5 * s)).pack(side="left", padx=8)

        # direita: controles
        dir_ = ctk.CTkFrame(corpo, fg_color="transparent")
        dir_.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(dir_, text="Modo", font=F(12), text_color=APAGADO, anchor="w", height=16).pack(fill="x")
        lm = ctk.CTkFrame(dir_, fg_color="transparent")
        lm.pack(fill="x", pady=(4, 0))
        self.b_modo = {}
        for chave, ic, txt in MODOS:
            disponivel = chave in self.MAPA_MODO
            b = BotaoIcone(lm, ic, txt, (lambda c=chave: self.definir_modo(c)) if disponivel else None)
            b.pack(side="left", expand=True, fill="x", padx=3)
            self.b_modo[chave] = b

        ctk.CTkLabel(dir_, text="Ventilação", font=F(12), text_color=APAGADO, anchor="w", height=16).pack(
            fill="x", pady=(12, 0))
        lv = ctk.CTkFrame(dir_, fg_color="transparent")
        lv.pack(fill="x", pady=(4, 0))
        self.b_vento = {}
        for chave, txt in VENTOS:
            b = ctk.CTkButton(lv, text=txt, width=10, height=40, corner_radius=10, font=F(13),
                              fg_color=TILE, hover_color=TILE_HOVER, text_color=CINZA, border_width=1,
                              border_color=BORDA, command=lambda c=chave: self.definir_vento(c))
            b.pack(side="left", expand=True, fill="x", padx=3)
            self.b_vento[chave] = b

        ctk.CTkLabel(dir_, text="Extras", font=F(12), text_color=APAGADO, anchor="w", height=16).pack(
            fill="x", pady=(12, 0))
        le = ctk.CTkFrame(dir_, fg_color="transparent")
        le.pack(fill="x", pady=(4, 0))
        self.b_extra = {}
        for chave, ic, txt in self.EXTRAS:
            b = ctk.CTkButton(le, text=f" {txt}", image=icone(ic, CINZA, 16), compound="left", width=10, height=40,
                              corner_radius=10, font=F(11), fg_color=TILE, hover_color=TILE_HOVER, border_width=1,
                              border_color=BORDA, text_color=CINZA, command=lambda c=chave: self.extra(c))
            b.icone_nome = ic
            b.pack(side="left", expand=True, fill="x", padx=2)
            self.b_extra[chave] = b

        li = ctk.CTkFrame(dir_, fg_color="transparent")
        li.pack(fill="x", pady=(14, 0))
        self.l_info = {}
        self.t_info = []
        for chave, ic, rot in self.INFOS:
            t = ctk.CTkFrame(li, fg_color=TILE, corner_radius=10, border_width=1, border_color=BORDA)
            self.t_info.append(t)
            t.pack(side="left", expand=True, fill="x", padx=3)
            topo_i = ctk.CTkFrame(t, fg_color="transparent")
            topo_i.pack(anchor="w", padx=12, pady=(8, 0))
            ctk.CTkLabel(topo_i, text="", image=icone(ic, CIANO, 18), height=22).pack(side="left")
            v = ctk.CTkLabel(topo_i, text="--", font=F(16, True), text_color=BRANCO, height=18)
            v.pack(side="left", padx=(6, 0))
            ctk.CTkLabel(t, text=rot, font=F(11), text_color=CINZA, height=14).pack(anchor="w", padx=12, pady=(0, 8))
            self.l_info[chave] = v

    # ---------- pintura ----------
    def pintar(self, ligado, alvo, modo_neutro, vento_neutro, extras, infos, ambiente, pill=None):
        fundo = CARTAO_ON if ligado else CARTAO
        if ligado != self.ligado:
            self.ligado = ligado
            self.f.configure(fg_color=fundo, border_color=BORDA_CIANO if ligado else BORDA_CARTAO,
                             border_width=1)
            self.l_nome.configure(text_color=BRANCO)
        if ligado:  # power ligado: ciano translúcido com borda ciano (design system)
            self.b_power.configure(fg_color=CIANO_ESC, hover_color=CIANO_ESC_HOVER, border_color=CIANO,
                                   image=icone("power", CIANO_ARCO, 24))
            self.l_power.configure(text="ON", text_color=CIANO_ARCO)
        else:
            self.b_power.configure(fg_color=TILE, hover_color=TILE_HOVER, border_color=BORDA,
                                   image=icone("power", CINZA, 24))
            self.l_power.configure(text="OFF", text_color=APAGADO)
        l1 = ACOES.get(self.MAPA_MODO.get(modo_neutro), "Ligado") if ligado else "Desligado"
        self.mostrador.desenhar(alvo, ligado, l1, f"Ambiente {fmt(ambiente)} °C", fundo)

        for chave, b in self.b_modo.items():
            if chave not in self.MAPA_MODO:
                continue
            b.pintar(ligado and chave == modo_neutro, apagado=not ligado)
        # desligado: controles esmaecidos para o ar ligado e o botão power se destacarem
        normal = "#e2e8f0" if ligado else OFF_TXT
        base, borda_base = (TILE, BORDA) if ligado else (OFF_TILE, OFF_BORDA)
        for chave, b in self.b_vento.items():
            on = ligado and chave == vento_neutro
            b.configure(fg_color=CIANO_ESC if on else base, hover_color=CIANO_ESC_HOVER if on else TILE_HOVER,
                        border_color=BORDA_ATIVO if on else borda_base, text_color=CIANO_TXT if on else normal)
        for chave, b in self.b_extra.items():
            on = ligado and bool(extras.get(chave))
            cor = CIANO_TXT if on else normal
            b.configure(fg_color=CIANO_ESC if on else base, hover_color=CIANO_ESC_HOVER if on else TILE_HOVER,
                        border_color=BORDA_ATIVO if on else borda_base, text_color=cor,
                        image=icone(b.icone_nome, cor, 16))
        for chave, l in self.l_info.items():
            l.configure(text=infos.get(chave, "--"), text_color=BRANCO if ligado else OFF_TXT)
        for t in self.t_info:
            t.configure(fg_color=base, border_color=borda_base)
        self.atualizar_manut()

        # ligado/desligado já aparece no botão ON/OFF: a etiqueta só aparece em situações especiais
        # (conectando, enviando, sem conexão, erro)
        if pill:
            txt, fu, co = pill
            self.pill.configure(text=txt, fg_color=fu, text_color=co, border_color=co)
            if not self.pill.winfo_ismapped():
                self.pill.pack(side="left", padx=(10, 0), before=self.b_manut)
        else:
            txt, fu, co = "", TILE, CINZA
            self.pill.pack_forget()
        self.web.update(ligado=bool(ligado), alvo=alvo, ambiente=ambiente, modo=modo_neutro, vento=vento_neutro,
                        linha=l1, extras={k: bool(ligado and extras.get(k)) for k in self.b_extra},
                        infos=dict(infos), pill=[txt, fu, co])

    def para_celular(self, i):
        """Estado deste ar no formato que a tela do celular usa."""
        w = self.web
        return {
            "i": i, "comodo": self.comodo, "icone": self.icone_comodo, "marca": self.MARCA,
            "ligado": w["ligado"], "alvo": w["alvo"], "ambiente": w["ambiente"], "linha": w["linha"],
            "modo": w["modo"], "vento": w["vento"], "pill": w["pill"], "manut": w["manut"],
            "modos": [[c, ic, t] for c, ic, t in MODOS if c in self.MAPA_MODO],
            "ventos": [[c, t] for c, t in VENTOS if c in self.MAPA_VENTO],
            "extras": [[c, ic, t, w["extras"].get(c, False)] for c, ic, t in self.EXTRAS],
            "infos": [[ic, rot, w["infos"].get(c, "--")] for c, ic, rot in self.INFOS],
        }

    # ---------- manutenção ----------
    def atualizar_manut(self):
        if self.sensor_filtro:
            texto, fundo, cor, ic = "Filtro sujo (sensor)", VERM_ESC, VERM_TXT, "filtro"
        else:
            tipo, nivel, txt = manutencao.resumo(self.CHAVE)
            ic = "spray" if tipo == "higienizacao" else "filtro"
            nome = manutencao.TIPOS[tipo]['nome']
            if nivel == "ok":
                texto, fundo, cor, ic = "Manutenção em dia", TILE, CINZA, "escudo"
            elif nivel == "aviso":
                texto, fundo, cor = f"{nome}: {txt.lower()}", LARANJA_ESC, LARANJA_TXT
            elif nivel == "sem_registro":
                texto, fundo, cor = f"{nome} pendente", LARANJA_ESC, LARANJA_TXT
            else:
                texto, fundo, cor = f"{nome} atrasada", VERM_ESC, VERM_TXT
        self.b_manut.configure(text=f" {texto}", fg_color=fundo, text_color=cor, image=icone(ic, cor, 14),
                               border_color=cor if cor != CINZA else BORDA)
        self.web["manut"] = [texto, fundo, cor]

    def abrir_manutencao(self):
        JanelaManutencao(self.root, self, self.CHAVE, self.comodo)

    def enviando(self):
        self.pill.configure(text="⟳ Enviando…", fg_color=CIANO_ESC, text_color=CIANO_TXT, border_color=BORDA_ATIVO)
        if not self.pill.winfo_ismapped():
            self.pill.pack(side="left", padx=(10, 0), before=self.b_manut)
        self.web["pill"] = ["⟳ Enviando…", CIANO_ESC, CIANO_TXT]
        self.ao_mudar(self)

    def erro(self, msg):
        self.pill.configure(text=f"⚠ {msg[:40]}", fg_color=VERM_ESC, text_color=VERM_TXT, border_color=VERM_TXT)
        if not self.pill.winfo_ismapped():
            self.pill.pack(side="left", padx=(10, 0), before=self.b_manut)
        self.web["pill"] = [f"⚠ {msg[:40]}", VERM_ESC, VERM_TXT]

    # ---------- interface comum ----------
    def estado(self):
        """(ligado, alvo, modo_neutro, vento_neutro)"""
        raise NotImplementedError

    def aplicar(self, ligado, alvo, modo, vento):
        """Aplica um estado vindo de outro ar (sincronizar)."""
        raise NotImplementedError

    def ambiente(self):
        return None


# ---------------------------------------------------------------------
class CartaoLG(Cartao):
    CHAVE = "lg"
    MARCA = "LG ThinQ"
    MAPA_MODO = {"frio": "COOL", "vent": "FAN", "desum": "AIR_DRY"}
    MAPA_VENTO = {"baixa": "LOW", "media": "MID", "alta": "HIGH", "auto": "AUTO"}
    EXTRAS = [("swing", "swing", "Swing"), ("timer", "timer", "Timer")]  # este LG não tem controle do visor
    INFOS = [("ambiente", "termo", "Ambiente"), ("timer", "timer", "Desliga em")]
    TIMERS = [0, 1, 2, 4, 8]

    def __init__(self, pai, root, lg, comodo, icone, ao_mudar):
        self.lg, self.st, self.ocupado = lg, {}, False
        self.pendente = None
        super().__init__(pai, root, lg.nome, comodo, icone, "LG ThinQ", ao_mudar)

    def atualizar(self):
        if not self.ocupado:
            self.lg.status(self._retorno)

    def enviar(self, *payloads):
        if self.ocupado:
            self.pendente = payloads  # manda depois que o comando atual terminar (o último vence)
            return
        self.ocupado = True
        self.enviando()

        self.lg.enviar(*payloads, cb=self._retorno)

    def ligar(self, on):
        self.enviar({"operation": {"airConOperationMode": "POWER_ON" if on else "POWER_OFF"}})

    def mudar_temp(self, d):
        t = self.st.get("temperature", {})
        if t.get("targetTemperature") is None:
            return
        self.enviar({"temperature": {"targetTemperature": max(TMIN, min(TMAX, t["targetTemperature"] + d)), "unit": "C"}})

    def definir_temp(self, v):
        self.enviar({"temperature": {"targetTemperature": max(TMIN, min(TMAX, round(v * 2) / 2)), "unit": "C"}})

    def definir_modo(self, c):
        self.enviar({"airConJobMode": {"currentJobMode": self.MAPA_MODO[c]}})

    def definir_vento(self, c):
        self.enviar({"airFlow": {"windStrength": self.MAPA_VENTO[c]}})

    def _timer(self):
        s = self.st.get("sleepTimer", {})
        return s.get("relativeHourToStop", 0) if s.get("relativeStopTimer") == "SET" else 0

    def extra(self, c):
        if c == "swing":
            self.enviar({"windDirection": {"rotateUpDown": not self.st.get("windDirection", {}).get("rotateUpDown", False)}})
        elif c == "luz":
            self.enviar({"display": {"light": "OFF" if self.st.get("display", {}).get("light", "ON") == "ON" else "ON"}})
        elif c == "timer":
            atual = self._timer()
            prox = self.TIMERS[(self.TIMERS.index(atual) + 1) % len(self.TIMERS)] if atual in self.TIMERS else 1
            if prox:
                self.enviar({"sleepTimer": {"relativeHourToStop": prox, "relativeMinuteToStop": 0}})
            else:
                self.enviar({"sleepTimer": {"relativeStopTimer": "UNSET"}})

    def estado(self):
        st = self.st
        return (st.get("operation", {}).get("airConOperationMode") == "POWER_ON",
                st.get("temperature", {}).get("targetTemperature"),
                self.inv_modo.get(st.get("airConJobMode", {}).get("currentJobMode")),
                self.inv_vento.get(st.get("airFlow", {}).get("windStrength")))

    def aplicar(self, ligado, alvo, modo, vento):
        p = [{"operation": {"airConOperationMode": "POWER_ON" if ligado else "POWER_OFF"}}]
        if ligado:
            if modo in self.MAPA_MODO:
                p.append({"airConJobMode": {"currentJobMode": self.MAPA_MODO[modo]}})
            if alvo is not None:
                p.append({"temperature": {"targetTemperature": alvo, "unit": "C"}})
            if vento in self.MAPA_VENTO:
                p.append({"airFlow": {"windStrength": self.MAPA_VENTO[vento]}})
        self.enviar(*p)

    def ambiente(self):
        return self.st.get("temperature", {}).get("currentTemperature")

    def _retorno(self, fut):
        self.root.after(0, self._aplicar, fut)

    def _aplicar(self, fut):
        self.ocupado = False
        if self.pendente:
            p, self.pendente = self.pendente, None
            self.enviar(*p)
        try:
            self.st = fut.result() or {}
        except Exception as e:
            logging.warning("LG: %s", e)
            self.erro(f"Erro LG: {e}")
            return
        ligado, alvo, modo, vento = self.estado()
        tm = self._timer()
        pill = ("⚠ Aparelho informou erro", VERM_ESC, VERM_TXT) if \
            self.st.get("runState", {}).get("currentState") == "ERROR" else None
        self.pintar(ligado, alvo, modo, vento,
                    {"swing": self.st.get("windDirection", {}).get("rotateUpDown"),
                     "luz": self.st.get("display", {}).get("light") == "ON", "timer": tm > 0},
                    {"ambiente": f"{fmt(self.ambiente())}°", "timer": f"{tm}h" if tm else "—"},
                    self.ambiente(), pill)


# ---------------------------------------------------------------------
class CartaoMidea(Cartao):
    CHAVE = "midea"
    MARCA = "Midea"
    MAPA_MODO = {"frio": 2, "vent": 5, "desum": 3, "auto": 1}
    MAPA_VENTO = {"baixa": 40, "media": 60, "alta": 80, "auto": 102}
    EXTRAS = [("swing_vertical", "swing", "Swing"), ("boost_mode", "boost", "Boost"), ("eco_mode", "folha", "ECO"),
              ("sleep_mode", "lua", "Sono")]
    # Display ficou de fora: este modelo não aceita comando de visor pela rede (testado em 08/12/2026)
    INFOS = [("ambiente", "termo", "Ambiente"), ("externa", "nuvem", "Externa"), ("compressor", "engrenagem", "Compressor")]

    def __init__(self, pai, root, midea, comodo, icone, ao_mudar):
        self.m, self.a, self.disp = midea, {}, False
        self.sem_conexao_desde = dt.datetime.now()
        super().__init__(pai, root, midea.nome, comodo, icone, "Midea", ao_mudar)

    def _set(self, attr, valor):
        self.enviando()
        self.m.definir(attr, valor)
        self.root.after(2500, self.atualizar)

    def ligar(self, on):
        self._set("power", bool(on))

    def mudar_temp(self, d):
        alvo = self.a.get("target_temperature")
        if alvo is None:
            return
        # este Midea só aceita graus inteiros: meio grau seria arredondado de volta para o mesmo valor
        passo = max(0.5, float(getattr(self.m.dev, "temperature_step", 1) or 1))
        self.enviando()
        self.m.temperatura(max(TMIN, min(TMAX, float(alvo) + (passo if d > 0 else -passo))))
        self.root.after(2500, self.atualizar)

    def definir_temp(self, v):
        self.enviando()
        self.m.temperatura(max(TMIN, min(TMAX, float(round(v)))))
        self.root.after(2500, self.atualizar)

    def definir_modo(self, c):
        self._set("mode", self.MAPA_MODO[c])

    def definir_vento(self, c):
        self._set("fan_speed", self.MAPA_VENTO[c])

    def extra(self, c):
        if c == "screen_display":
            self.enviando()
            self.m.alternar_display()
            self.root.after(2500, self.atualizar)
            return
        self._set(c, not bool(self.a.get(c)))

    def estado(self):
        a = self.a
        return (bool(a.get("power")) and self.disp, a.get("target_temperature"),
                self.inv_modo.get(a.get("mode")), self.inv_vento.get(a.get("fan_speed")))

    def aplicar(self, ligado, alvo, modo, vento):
        self.enviando()
        if not ligado:
            self.m.definir("power", False)
        else:
            if modo in self.MAPA_MODO:
                self.m.definir("mode", self.MAPA_MODO[modo])  # também liga
            else:
                self.m.definir("power", True)
            if alvo is not None:
                self.root.after(1200, lambda: self.m.temperatura(float(alvo)))
            if vento in self.MAPA_VENTO:
                self.root.after(2400, lambda: self.m.definir("fan_speed", self.MAPA_VENTO[vento]))
        self.root.after(4000, self.atualizar)

    def ambiente(self):
        return self.a.get("indoor_temperature")

    def atualizar(self):
        try:
            self.a, self.disp = self.m.attrs()
        except Exception as e:
            logging.warning("Midea: %s", e)
            self.erro(f"Erro Midea: {e}")
            return
        a = self.a
        if self.disp:
            self.sem_conexao_desde = dt.datetime.now()
        ligado, alvo, modo, vento = self.estado()
        self.sensor_filtro = bool(a.get("full_dust"))
        pill = None
        if not self.disp:
            espera = (dt.datetime.now() - self.sem_conexao_desde).total_seconds()
            if espera > 60:
                pill = ("● Sem conexão com o aparelho", VERM_ESC, VERM_TXT)
            else:
                pill = ("◌ Conectando ao aparelho…", LARANJA_ESC, LARANJA_TXT)
        elif a.get("error_code"):
            pill = (f"⚠ Erro {a.get('error_code')}", VERM_ESC, VERM_TXT)
        # compressor girando = está gelando; parado com o ar ligado = já chegou na temperatura
        comp = ("Ligado" if (a.get("compressor_frequency") or 0) > 0 else "Em pausa") if a.get("power") else "—"
        # o estado do visor que o aparelho informa não é confiável: o botão só alterna, sem acender
        extras = {k: v for k, v in a.items() if k != "screen_display"}
        self.pintar(ligado, alvo, modo, vento, extras,
                    {"ambiente": f"{fmt(a.get('indoor_temperature'))}°",
                     "externa": f"{fmt(a.get('outdoor_temperature'))}°",
                     "compressor": comp},
                    self.ambiente(), pill)


# =====================================================================
# Janela
# =====================================================================
class JanelaManutencao(ctk.CTkToplevel):
    """Situação de cada tipo de manutenção, histórico e botões para registrar."""

    def __init__(self, root, cartao, chave, comodo):
        super().__init__(root)
        self.root_, self.cartao, self.chave, self.comodo = root, cartao, chave, comodo
        self.title(f"ArCasa · Manutenção · {comodo}")
        self.configure(fg_color=FUNDO)
        self.attributes("-topmost", True)
        self.resizable(False, False)
        alt = 600
        x = cartao.f.winfo_rootx() + 30
        topo_tela = root.winfo_rooty()
        y = max(topo_tela + 10, min(cartao.f.winfo_rooty() - 150, topo_tela + root.winfo_height() - alt - 10))
        self.geometry(f"560x{alt}+{x}+{y}")
        self.after(250, self._icone)

        cab = ctk.CTkFrame(self, fg_color="transparent")
        cab.pack(anchor="w", padx=20, pady=(16, 6))
        ctk.CTkLabel(cab, text="", image=icone("ferramentas", CIANO, 20), width=36, height=36, corner_radius=10,
                     fg_color=CIANO_ESC).pack(side="left", padx=(0, 10))
        ctk.CTkLabel(cab, text=f"Manutenção · {comodo}", font=F(18, True), text_color=BRANCO).pack(side="left")
        self.linhas = {}
        for tipo, info in manutencao.TIPOS.items():
            f = ctk.CTkFrame(self, fg_color=CARTAO, corner_radius=16, border_width=1, border_color=BORDA)
            f.pack(fill="x", padx=16, pady=5)
            ctk.CTkLabel(f, text="", image=icone("spray" if tipo == "higienizacao" else "filtro", CIANO, 20),
                         width=36, height=36, corner_radius=10, fg_color=CIANO_ESC).pack(side="left", padx=(14, 0))
            esq = ctk.CTkFrame(f, fg_color="transparent")
            esq.pack(side="left", padx=12, pady=10, fill="x", expand=True)
            ctk.CTkLabel(esq, text=info['nome'], font=F(14, True), text_color=BRANCO,
                         anchor="w").pack(anchor="w")
            l_ult = ctk.CTkLabel(esq, text="", font=F(12), text_color=CINZA, anchor="w")
            l_ult.pack(anchor="w")
            l_sit = ctk.CTkLabel(esq, text="", font=F(12, True), anchor="w")
            l_sit.pack(anchor="w")
            if tipo == "higienizacao":
                cmd, txt = self.abrir_formulario, "Registrar"
            else:
                cmd, txt = (lambda t=tipo: self.fiz(t)), "Fiz hoje"
            ctk.CTkButton(f, text=txt, width=100, height=38, corner_radius=10, font=F(13, True),
                          fg_color=CIANO_ESC, hover_color=CIANO_ESC_HOVER, text_color=CIANO_TXT, border_width=1,
                          border_color=BORDA_CIANO, command=cmd).pack(side="right", padx=14)
            self.linhas[tipo] = (l_ult, l_sit)

        # histórico
        topo_h = ctk.CTkFrame(self, fg_color="transparent")
        topo_h.pack(fill="x", padx=20, pady=(10, 2))
        ctk.CTkLabel(topo_h, text="Histórico", font=F(15, True), text_color=BRANCO).pack(side="left")
        self.l_total = ctk.CTkLabel(topo_h, text="", font=F(12), text_color=CINZA)
        self.l_total.pack(side="right")
        self.lista = ctk.CTkScrollableFrame(self, fg_color=PAINEL, corner_radius=16, height=200)
        self.lista.pack(fill="both", expand=True, padx=16, pady=(4, 6))

        rodape = ctk.CTkFrame(self, fg_color="transparent")
        rodape.pack(fill="x", padx=16, pady=(0, 12))
        ctk.CTkLabel(rodape, text=f"Filtro a cada {manutencao.intervalo('filtro')} dias · higienização a cada "
                                  f"{manutencao.intervalo('higienizacao')} dias",
                     font=F(11), text_color=APAGADO).pack(side="left")
        ctk.CTkButton(rodape, text="Fechar", width=90, height=34, corner_radius=10, fg_color=TILE,
                      hover_color=TILE_HOVER, text_color=CINZA, border_width=1, border_color=BORDA,
                      command=self.destroy).pack(side="right")
        self.atualizar()

    def _icone(self):
        try:
            self.iconbitmap(str(ICONE))
        except Exception:
            pass

    def atualizar(self):
        cores = {"ok": VERDE, "aviso": LARANJA_TXT, "sem_registro": LARANJA_TXT, "atrasada": VERM_TXT}
        for tipo, (l_ult, l_sit) in self.linhas.items():
            u = manutencao.ultima(self.chave, tipo)
            l_ult.configure(text=f"Última: {u.strftime('%d/%m/%Y')}" if u else "Última: sem registro")
            nivel, txt = manutencao.situacao(self.chave, tipo)
            l_sit.configure(text=txt, text_color=cores[nivel])

        for w in self.lista.winfo_children():
            w.destroy()
        hist = manutencao.historico(self.chave)
        if not hist:
            ctk.CTkLabel(self.lista, text="Nenhum registro ainda.", font=F(12), text_color=APAGADO).pack(pady=20)
        for item in hist:
            self._linha_historico(item)
        total = manutencao.total_gasto(self.chave)
        self.l_total.configure(text=f"Total gasto: {manutencao.moeda(total)}" if total else "")
        self.cartao.atualizar_manut()

    def _linha_historico(self, i):
        info = manutencao.TIPOS[i["tipo"]]
        data = dt.date.fromisoformat(i["data"])
        higi = i["tipo"] == "higienizacao"
        f = ctk.CTkFrame(self.lista, fg_color=CARTAO, corner_radius=14, border_width=1,
                         border_color=BORDA_CIANO if higi else BORDA)
        f.pack(fill="x", pady=4, padx=2)

        # bloco de data (estilo calendário)
        cal = ctk.CTkFrame(f, fg_color=CIANO_ESC if higi else TILE, corner_radius=10, width=58, height=58,
                           border_width=1, border_color=BORDA_CIANO if higi else BORDA)
        cal.pack(side="left", padx=(10, 12), pady=10)
        cal.pack_propagate(False)
        ctk.CTkLabel(cal, text=data.strftime("%d"), font=F(20, True),
                     text_color=CIANO_TXT if higi else BRANCO, height=24).pack(pady=(7, 0))
        ctk.CTkLabel(cal, text=f"{MESES[data.month - 1]}/{data.strftime('%y')}", font=F(10),
                     text_color=CINZA, height=14).pack()

        # direita: em cima valor + lixeira discreta; embaixo WhatsApp (separados para evitar clique errado)
        dir_ = ctk.CTkFrame(f, fg_color="transparent")
        dir_.pack(side="right", padx=(6, 10), pady=8, fill="y")
        cima = ctk.CTkFrame(dir_, fg_color="transparent")
        cima.pack(anchor="e")
        if i.get("valor") is not None:
            ctk.CTkLabel(cima, text=manutencao.moeda(i["valor"]), font=F(15, True), text_color=CIANO,
                         height=20).pack(side="left")
        ctk.CTkButton(cima, text="", image=icone("lixeira", APAGADO, 15), width=26, height=26, corner_radius=8,
                      fg_color="transparent", hover_color=VERM_ESC,
                      command=lambda r=i.get("registrado_em"): self.apagar(r)).pack(side="left", padx=(8, 0))
        if manutencao.link_whatsapp(i.get("telefone"), self.comodo):
            ctk.CTkButton(dir_, text=" WhatsApp", image=icone("whatsapp", VERDE, 14), compound="left", width=100,
                          height=28, corner_radius=8, font=F(11, True), fg_color=VERDE_ESC, hover_color="#14452f",
                          text_color=VERDE, border_width=1, border_color="#1d5a3c",
                          command=lambda t=i.get("telefone"): self.whatsapp(t)).pack(side="bottom", anchor="e")

        # meio: tipo, profissional, observação
        meio = ctk.CTkFrame(f, fg_color="transparent")
        meio.pack(side="left", fill="both", expand=True, pady=8)
        ctk.CTkLabel(meio, text=f" {info['nome']}", image=icone("spray" if higi else "filtro", CIANO, 16),
                     compound="left", font=F(14, True), text_color=BRANCO, anchor="w", height=20).pack(anchor="w")
        quem = i.get("profissional") or ""
        tel = manutencao.telefone(i.get("telefone"))
        if quem or tel:
            ctk.CTkLabel(meio, text="   ·   ".join(x for x in (quem, tel) if x), font=F(12),
                         text_color=CINZA, anchor="w", height=18).pack(anchor="w", pady=(2, 0))
        if i.get("obs"):
            ctk.CTkLabel(meio, text=i["obs"], font=F(11), text_color=APAGADO, anchor="w", height=16,
                         wraplength=260, justify="left").pack(anchor="w", pady=(1, 0))

    def whatsapp(self, telefone):
        import webbrowser
        webbrowser.open(manutencao.link_whatsapp(telefone, self.comodo))

    def apagar(self, registrado_em):
        if registrado_em:
            manutencao.remover(self.chave, registrado_em)
            self.atualizar()

    def fiz(self, tipo):
        manutencao.registrar(self.chave, tipo)
        self.atualizar()

    def abrir_formulario(self):
        FormHigienizacao(self, self.chave, self.comodo)


class FormHigienizacao(ctk.CTkToplevel):
    """Formulário da higienização: data, valor, profissional, telefone e observação."""

    def __init__(self, janela, chave, comodo):
        super().__init__(janela)
        self.janela, self.chave = janela, chave
        self.title(f"ArCasa · Nova higienização · {comodo}")
        self.configure(fg_color=FUNDO)
        self.attributes("-topmost", True)
        self.resizable(False, False)
        self.geometry(f"440x600+{janela.winfo_rootx() + 70}+{janela.winfo_rooty() + 20}")
        self.grab_set()
        self.after(250, lambda: self._icone())

        cab = ctk.CTkFrame(self, fg_color="transparent")
        cab.pack(anchor="w", padx=20, pady=(16, 10))
        ctk.CTkLabel(cab, text="", image=icone("spray", CIANO, 20), width=36, height=36, corner_radius=10,
                     fg_color=CIANO_ESC).pack(side="left", padx=(0, 10))
        ctk.CTkLabel(cab, text=f"Nova higienização · {comodo}", font=F(16, True), text_color=BRANCO).pack(side="left")
        ultimo = manutencao.ultimo_profissional(chave) or manutencao.ultimo_profissional()
        self.campos = {}
        for chave_c, rotulo, inicial, dica in (
            ("data", "Data", dt.date.today().strftime("%d/%m/%Y"), "dd/mm/aaaa"),
            ("valor", "Valor (R$)", "", "250,00"),
            ("profissional", "Profissional / empresa", ultimo.get("profissional", ""), "Nome"),
            ("telefone", "Telefone", ultimo.get("telefone", ""), "(12) 99999-9999"),
            ("obs", "Observação", "", "Opcional"),
        ):
            ctk.CTkLabel(self, text=rotulo, font=F(12), text_color=CINZA, anchor="w").pack(fill="x", padx=20)
            if chave_c == "obs":  # observação: caixa de 3 linhas
                e = ctk.CTkTextbox(self, height=70, corner_radius=10, font=F(13), fg_color="#09141f",
                                   border_color=BORDA, border_width=1, text_color=BRANCO)
                e.pack(fill="x", padx=20, pady=(2, 8))
            else:
                e = ctk.CTkEntry(self, height=36, corner_radius=10, font=F(13), placeholder_text=dica,
                                 fg_color="#09141f", border_color=BORDA, text_color=BRANCO)
                if inicial:
                    e.insert(0, inicial)
                e.pack(fill="x", padx=20, pady=(2, 8))
            # foco em ciano no campo em edição
            e.bind("<FocusIn>", lambda _e, w=e: w.configure(border_color=CIANO))
            e.bind("<FocusOut>", lambda _e, w=e: w.configure(border_color=BORDA))
            self.campos[chave_c] = e
        self.l_erro = ctk.CTkLabel(self, text="", font=F(12), text_color=VERM_TXT)
        self.l_erro.pack()
        bt = ctk.CTkFrame(self, fg_color="transparent")
        bt.pack(fill="x", padx=20, pady=(2, 16), side="bottom")
        # Cancelar e Salvar alinhados à direita, na base
        ctk.CTkButton(bt, text="Salvar", width=120, height=38, corner_radius=10, font=F(13, True),
                      fg_color=CIANO, hover_color=CIANO_HOVER, text_color="#06202e",
                      command=self.salvar).pack(side="right")
        ctk.CTkButton(bt, text="Cancelar", width=110, height=38, corner_radius=10, fg_color=TILE,
                      hover_color=TILE_HOVER, text_color=CINZA, border_width=1, border_color=BORDA,
                      command=self.destroy).pack(side="right", padx=(0, 10))
        for e in self.campos.values():
            e.bind("<Key>", lambda _e: self.l_erro.configure(text=""))

    def _icone(self):
        try:
            self.iconbitmap(str(ICONE))
        except Exception:
            pass

    def salvar(self):
        v = {k: (e.get("1.0", "end") if isinstance(e, ctk.CTkTextbox) else e.get()).strip()
             for k, e in self.campos.items()}
        try:
            data = dt.datetime.strptime(v["data"], "%d/%m/%Y").date()
        except ValueError:
            self.l_erro.configure(text="Data inválida — use dd/mm/aaaa")
            return
        if data > dt.date.today():
            self.l_erro.configure(text="A data não pode ser no futuro")
            return
        try:
            valor = manutencao.ler_valor(v["valor"])
        except ValueError:
            self.l_erro.configure(text="Valor inválido — exemplo: 250,00")
            return
        manutencao.registrar(self.chave, "higienizacao", data, valor, v["profissional"], v["telefone"], v["obs"])
        self.janela.atualizar()
        self.destroy()


class Painel:
    TIMERS = [0, 30, 60, 120, 240]  # minutos

    def __init__(self, root, cfg, titulo, motor, fabricas, tela):
        self.root, self.cfg = root, cfg
        self.ultimo = None
        self.fim_timer = None
        self.idx_timer = 0

        x, y, w, h = tela
        root.overrideredirect(True)
        try:  # abre no último tamanho/posição usados; senão, ocupa a tela do tablet
            g = json.loads(ARQ_JANELA.read_text())
            root.geometry(f"{g['w']}x{g['h']}+{g['x']}+{g['y']}")
        except Exception:
            root.geometry(f"{w}x{h}+{x}+{y}")
        root.configure(fg_color=FUNDO)
        self._fundo = tk.Canvas(root, bg=FUNDO, highlightthickness=0)
        self._fundo.place(x=0, y=0, relwidth=1, relheight=1)
        self._fundo.bind("<Configure>", lambda e: self._desenhar_fundo(e.width, e.height))

        # barra superior
        cab = ctk.CTkFrame(root, fg_color=CABECALHO, corner_radius=0)
        cab.pack(fill="x")
        barra = ctk.CTkFrame(cab, fg_color="transparent", height=50)
        barra.pack(fill="x", padx=20, pady=10)
        ctk.CTkFrame(root, fg_color=LINHA_CAB, height=2, corner_radius=0).pack(fill="x", pady=(0, 12))
        ctk.CTkLabel(barra, text="", image=icone("floco", CIANO_ARCO, 36), width=40, height=40,
                     fg_color="transparent").pack(side="left")
        tit = ctk.CTkFrame(barra, fg_color="transparent")
        tit.pack(side="left", padx=(10, 0))
        ctk.CTkLabel(tit, text=titulo, font=F(18, True), text_color=BRANCO, height=22).pack(anchor="w")
        linha_sub = ctk.CTkFrame(tit, fg_color="transparent")
        linha_sub.pack(anchor="w")
        self.l_resumo = ctk.CTkLabel(linha_sub, text="", font=F(12), text_color=CINZA, height=16)
        self.l_resumo.pack(side="left")
        # versão e atualização (clique: procura atualização na versão instalada)
        self.l_versao = ctk.CTkLabel(linha_sub, text="", font=F(11), text_color=APAGADO, height=16, cursor="hand2")
        self.l_versao.pack(side="left", padx=(12, 0))
        self.l_versao.bind("<Button-1>", lambda e: self._clique_versao())
        self.tela = tela
        for nome_ic, cmd in (("fechar", self.fechar), ("menos", self.minimizar), ("refresh", self.atualizar_tudo),
                             ("maximizar", self.voltar_tablet)):
            ctk.CTkButton(barra, text="", image=icone(nome_ic, BRANCO, 20), width=46, height=46, corner_radius=10,
                          fg_color=TILE, hover_color=TILE_HOVER, border_width=1, border_color=BORDA,
                          command=cmd).pack(side="right", padx=(8, 0))
        # arrastar pela barra de cima (clique duplo volta para o tablet)
        for w in (barra, tit, *tit.winfo_children()):
            w.bind("<ButtonPress-1>", self._ini_arraste)
            w.bind("<B1-Motion>", self._arrastar)
            w.bind("<Double-Button-1>", lambda e: self.voltar_tablet())
        self.l_hora = ctk.CTkLabel(barra, text="", font=F(22, True), text_color=BRANCO)
        self.l_hora.pack(side="right", padx=(0, 16))
        self.l_data = ctk.CTkLabel(barra, text="", font=F(12), text_color=CINZA)
        self.l_data.pack(side="right", padx=(0, 10))

        # cartões (criados antes do clima para ele ler as temperaturas internas)
        area = ctk.CTkFrame(root, fg_color="transparent")
        self.cartoes = [fab(area, self._marcar_ultimo) for fab in fabricas]
        for i, c in enumerate(self.cartoes):
            area.grid_columnconfigure(i, weight=1, uniform="cartoes")
            c.f.grid(row=0, column=i, sticky="nsew", padx=8)
        area.grid_rowconfigure(0, weight=1)

        # clima
        cl = cfg.get("clima", {})
        self.clima = PainelClima(root, root, Clima(motor, cl.get("lat", -23.18), cl.get("lon", -45.88)),
                                 cl.get("cidade", "São José dos Campos"), self.cartoes)
        area.pack(fill="both", expand=True, padx=8)

        # barra inferior
        baixo = ctk.CTkFrame(root, fg_color="transparent")
        baixo.pack(fill="x", padx=16, pady=(12, 16))
        estilo = dict(height=54, corner_radius=10, font=F(15), fg_color=TILE, hover_color=TILE_HOVER,
                      text_color=BRANCO, border_width=1, border_color=BORDA, compound="left")
        ctk.CTkButton(baixo, text="  Desligar os dois", image=icone("power", VERM_TXT, 18), text_color=BRANCO,
                      command=self.desligar_todos,
                      **{**{k: v for k, v in estilo.items() if k != "text_color"},
                         "fg_color": "#2a2631", "hover_color": "#352f3c", "border_color": "#5a4450"}).pack(
            side="left", expand=True, fill="x", padx=6)
        ctk.CTkButton(baixo, text="  Ligar os dois", image=icone("floco", CIANO, 18), command=self.ligar_todos,
                      **{**estilo, "fg_color": "#1a3041", "hover_color": "#213a4e", "border_color": "#42657c"}).pack(
            side="left", expand=True, fill="x", padx=6)
        self.b_timer = ctk.CTkButton(baixo, text="  Timer geral: desligado", image=icone("timer", CINZA, 18),
                                     command=self.ciclar_timer,
                                     **{**estilo, "fg_color": "#162635", "border_color": LINHA_CAB})
        self.b_timer.pack(side="left", expand=True, fill="x", padx=6)
        # sincronizar: ciano translúcido com borda ciano (sem bloco sólido pesado)
        self.b_sync = ctk.CTkButton(baixo, text="Sincronizar os dois", command=self.sincronizar, height=54, corner_radius=10,
                                    font=F(14), fg_color=SYNC, hover_color=CIANO_ESC,
                                    text_color=CIANO_TXT, border_width=2, border_color=BORDA_ATIVO)
        self.b_sync.pack(side="left", expand=True, fill="x", padx=6)

        # versão para celular (site na rede de casa)
        cel = cfg.get("celular", {})
        self.celular = None
        if cel.get("ativo", True):
            self.celular = ServidorCelular(motor, int(cel.get("porta", PORTA_PADRAO)))
            self.celular.iniciar()
            # mostra quantos celulares estão com a tela aberta; clicar mostra o endereço por alguns segundos
            self.mostrar_endereco = False
            self.l_celular = ctk.CTkLabel(barra, text="Celular", font=F(12), text_color=APAGADO, cursor="hand2")
            self.l_celular.pack(side="right", padx=(0, 16))
            self.l_celular.bind("<Button-1>", lambda e: self._ver_endereco())
            self._publicar_celular()
            self._comandos_celular()

        self.motor = motor
        # ícone perto do relógio do Windows: o ✕ esconde o painel e ele continua rodando ali
        self.bandeja = Bandeja(self, ICONE, titulo)
        self._avisou_bandeja = False
        self._ciclos_bandeja = 0
        self._loop_bandeja()

        # versão instalada (.exe): confere no GitHub se tem instalador novo (ao abrir e a cada 3 h)
        self.versao_nova = None
        self._versao_cache = self._versao_atual()
        self._mostrar_versao(recem_atualizado="--esperar" in sys.argv)
        self.repositorio = cfg.get("repositorio", atualizador_pc.REPOSITORIO)
        if INSTALADO:
            root.after(20000, self._conferir_atualizacao)

        self._versao = self._assinatura()
        if not INSTALADO:  # na versão instalada (.exe) a atualização é pelo instalador novo
            root.after(3000, self._vigiar_codigo)

        self._relogio()
        self._escutar_outra_copia()
        root.after(50, self._mostrar_na_barra)
        self.atualizar_tudo()
        self.clima.atualizar_clima()
        for atraso in (5000, 15000, 45000):
            root.after(atraso, self.atualizar_ares)
        root.after(ATUALIZAR_SEG * 1000, self._ciclo)
        self._vigiar_midea()
        root.after(CLIMA_MIN * 60 * 1000, self._ciclo_clima)
        root.bind("<Escape>", lambda e: self.fechar())

        # alça no canto inferior direito para redimensionar (janela sem borda do Windows)
        self.alca = ctk.CTkLabel(root, text="◢", font=F(16), text_color=APAGADO, cursor="bottom_right_corner",
                                 fg_color="transparent", width=18, height=18)
        self.alca.place(relx=1.0, rely=1.0, anchor="se", x=-2, y=-2)
        self.alca.bind("<ButtonPress-1>", self._ini_redim)
        self.alca.bind("<B1-Motion>", self._redim)
        self.alca.bind("<ButtonRelease-1>", lambda e: self._salvar_janela())

    # ---------- fundo ----------
    def _desenhar_fundo(self, w, h):
        """Linhas de circuito suaves no fundo, como na imagem de referência do ArCasa."""
        cv = self._fundo
        cv.delete("all")
        cor, ponto = "#16283a", "#1f3a52"
        passo = 220
        for ox in range(0, w + passo, passo):
            for oy in range(0, h + passo, passo):
                for linha in ((0, 40, 60, 40, 80, 60, 140, 60), (220, 120, 170, 120, 150, 100, 90, 100),
                              (40, 220, 40, 170, 60, 150, 60, 110), (180, 0, 180, 50, 160, 70, 160, 100)):
                    cv.create_line(*[v + (ox if i % 2 == 0 else oy) for i, v in enumerate(linha)], fill=cor, width=1)
                for cx, cy in ((140, 60), (90, 100), (60, 110), (160, 100)):
                    cv.create_oval(ox + cx - 3, oy + cy - 3, ox + cx + 3, oy + cy + 3, outline=ponto)
        cv.lower()

    # ---------- janela ----------
    def _ini_arraste(self, e):
        self._dx, self._dy = e.x_root - self.root.winfo_x(), e.y_root - self.root.winfo_y()

    def _arrastar(self, e):
        self.root.geometry(f"+{e.x_root - self._dx}+{e.y_root - self._dy}")
        self._salvar_janela()

    def _ini_redim(self, e):
        self._rx, self._ry = e.x_root, e.y_root
        self._rw, self._rh = self.root.winfo_width(), self.root.winfo_height()

    def _redim(self, e):
        w = max(MIN_LARG, self._rw + e.x_root - self._rx)
        h = max(MIN_ALT, self._rh + e.y_root - self._ry)
        self.root.geometry(f"{w}x{h}")

    def _salvar_janela(self):
        try:
            ARQ_JANELA.write_text(json.dumps({"x": self.root.winfo_x(), "y": self.root.winfo_y(),
                                              "w": self.root.winfo_width(), "h": self.root.winfo_height()}))
        except Exception:
            pass

    def minimizar(self):
        # No Windows minimiza direto pela janela (sem mexer na borda), assim o ícone
        # continua na barra de tarefas ao minimizar e ao voltar.
        try:
            import ctypes
            u32 = ctypes.windll.user32
            hwnd = u32.GetParent(self.root.winfo_id())
            u32.ShowWindow(hwnd, 6)  # SW_MINIMIZE
            return
        except Exception:
            pass
        # fora do Windows: devolve a borda, minimiza e tira de novo quando voltar
        self.root.overrideredirect(False)
        self.root.iconify()
        self.root.bind("<Map>", self._ao_restaurar)

    def _ao_restaurar(self, _e=None):
        if self.root.state() == "normal":
            self.root.unbind("<Map>")
            self.root.after(10, lambda: self.root.overrideredirect(True))

    def _mostrar_na_barra(self):
        """Janela sem borda normalmente não aparece na barra de tarefas do Windows; isto força a aparecer."""
        try:
            import ctypes
            self.root.update_idletasks()
            GWL_EXSTYLE, WS_EX_APPWINDOW, WS_EX_TOOLWINDOW = -20, 0x00040000, 0x00000080
            u32 = ctypes.windll.user32
            hwnd = u32.GetParent(self.root.winfo_id())
            estilo = u32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            novo = (estilo & ~WS_EX_TOOLWINDOW) | WS_EX_APPWINDOW
            if novo != estilo:
                u32.SetWindowLongW(hwnd, GWL_EXSTYLE, novo)
                self.root.withdraw()
                self.root.after(10, self.root.deiconify)
        except Exception:
            pass  # fora do Windows não precisa

    def trazer_para_frente(self):
        if self.root.state() in ("iconic", "withdrawn"):
            self.root.deiconify()
            self.root.after(50, self._mostrar_na_barra)
        self.root.lift()
        self.root.attributes("-topmost", True)
        self.root.after(300, lambda: self.root.attributes("-topmost", False))
        self.root.focus_force()

    def _escutar_outra_copia(self):
        """Se alguém abrir o atalho de novo, a outra cópia avisa por aqui e esta janela vem para a frente."""
        import threading
        trava = globals().get("_trava")
        if trava is None:
            return

        def ouvir():
            while True:
                try:
                    con, _ = trava.accept()
                    con.close()
                    self.root.after(0, self.trazer_para_frente)
                except OSError:
                    break

        threading.Thread(target=ouvir, daemon=True).start()

    def voltar_tablet(self):
        """Encaixa de novo na tela do tablet, ocupando tudo."""
        x, y, w, h = self.tela
        self.root.geometry(f"{w}x{h}+{x}+{y}")
        self.root.after(200, self._salvar_janela)

    # ---------- ciclos ----------
    def _ciclo(self):
        self.atualizar_ares()
        self.root.after(ATUALIZAR_SEG * 1000, self._ciclo)

    def _vigiar_midea(self):
        """O Midea avisa quando o status muda; aqui a tela é atualizada na hora."""
        for c in self.cartoes:
            m = getattr(c, "m", None)
            if m is not None and getattr(m, "mudou", False):
                m.mudou = False
                c.atualizar()
        self.root.after(700, self._vigiar_midea)

    def _ciclo_clima(self):
        self.clima.atualizar_clima()
        self.root.after(CLIMA_MIN * 60 * 1000, self._ciclo_clima)

    def atualizar_ares(self):
        for c in self.cartoes:
            c.atualizar()
        self.root.after(1500, self._resumo)

    def atualizar_tudo(self):
        self.atualizar_ares()
        self.clima.atualizar_clima()

    def _resumo(self):
        n = sum(1 for c in self.cartoes if c.ligado)
        if getattr(self, "_sync_livre", True):
            self._texto_sync()
        self.l_resumo.configure(text=f"{n} de {len(self.cartoes)} ligado{'s' if n != 1 else ''}")
        self.clima.atualizar_dentro()

    def _relogio(self):
        agora = dt.datetime.now()
        self.l_hora.configure(text=agora.strftime("%H:%M"))
        self.l_data.configure(text=f"{DIAS[agora.weekday()]}, {agora.strftime('%d/%m')}")
        if self.fim_timer:
            resta = self.fim_timer - agora
            if resta.total_seconds() <= 0:
                self.fim_timer, self.idx_timer = None, 0
                self.b_timer.configure(text="  Timer geral: desligado", fg_color="#162635", border_color=LINHA_CAB)
                self.desligar_todos()
            else:
                m = int(resta.total_seconds() // 60)
                self.b_timer.configure(text=f"  Desliga os dois em {m // 60}h{m % 60:02d}")
        self.root.after(1000, self._relogio)

    # ---------- atualização automática ----------
    @staticmethod
    def _assinatura():
        """Data da última alteração no código, na tela do celular e no config.json."""
        arquivos = [*(RAIZ / "app").rglob("*.py"), *(RAIZ / "app" / "web" / "static").glob("*"),
                    *(RAIZ / "assets").glob("*"),
                    RAIZ / "config" / "config.json", RAIZ / ".env"]
        ult = 0.0
        for a in arquivos:
            try:
                ult = max(ult, a.stat().st_mtime)
            except OSError:
                pass
        return ult

    def _vigiar_codigo(self):
        """Quando um arquivo do projeto muda, o painel se reinicia sozinho com a versão nova."""
        atual = self._assinatura()
        if atual != self._versao:
            self._versao = atual
            logging.warning("Atualização automática: arquivo do projeto mudou, reiniciando o painel")
            self.l_resumo.configure(text="⟳ Atualizando para a versão nova…", text_color=CIANO_TXT)
            self.root.after(2000, self.reiniciar)  # espera terminar de copiar todos os arquivos
            return
        self.root.after(3000, self._vigiar_codigo)

    # ---------- bandeja / fechar ----------
    def fechar(self):
        """✕: com o ícone na bandeja, só esconde a janela (o celular continua funcionando)."""
        if not self.bandeja.ativa:
            return self.sair()
        self._salvar_janela()
        self.root.withdraw()
        if not self._avisou_bandeja:
            self._avisou_bandeja = True
            self.bandeja.avisar("O painel continua rodando aqui, perto do relógio. "
                                "Clique duas vezes no ícone para abrir.")

    def sair(self):
        """Fecha de vez: encerra a conexão com o Midea, tira o ícone e sai."""
        self._fechar_midea()
        self.bandeja.parar()
        self.root.destroy()
        os._exit(0)

    def _loop_bandeja(self):
        while True:
            try:
                acao = self.bandeja.fila.get_nowait()
            except Exception:
                break
            try:
                if acao[0] == "abrir":
                    self.trazer_para_frente()
                elif acao[0] == "alternar":
                    c = self.cartoes[acao[1]]
                    c.ligar(not c.web.get("ligado"))
                elif acao[0] == "ligar_todos":
                    self.ligar_todos()
                elif acao[0] == "desligar_todos":
                    self.desligar_todos()
                elif acao[0] == "sair":
                    self.sair()
                elif acao[0] == "procurar":
                    self._conferir_atualizacao(avisar=True, agendar=False)
                elif acao[0] == "atualizar":
                    self._baixar_e_instalar()
                elif acao[0] == "versao_nova":
                    self.versao_nova = acao[1]
                    self._mostrar_versao()
                    self.bandeja.avisar(f"Atualização disponível: versão {acao[1]}. "
                                        "Clique com o botão direito no ❄ e escolha Atualizar.")
                    self.bandeja.atualizar()
                elif acao[0] == "aviso":
                    self.bandeja.avisar(acao[1])
                elif acao[0] == "instalar":
                    self._instalar(acao[1])
            except Exception:
                logging.exception("Bandeja: ação %s", acao)
        self._ciclos_bandeja += 1
        if self._ciclos_bandeja % 13 == 0:  # ~2 s
            self.bandeja.atualizar()
        self.root.after(150, self._loop_bandeja)

    # ---------- versão na tela ----------
    def _versao_atual(self):
        """Versão única do ArCasa (app/versao.py) — a mesma do celular, do app Android e do instalador."""
        from app.versao import VERSAO
        return VERSAO

    def _mostrar_versao(self, recem_atualizado=False):
        hora = dt.datetime.now().strftime("%H:%M")
        if self.versao_nova:
            txt, cor = f"⬆ Nova versão {self.versao_nova} disponível — clique para atualizar", CIANO_TXT
        elif recem_atualizado:
            txt, cor = f"✓ Atualizado agora · versão {self._versao_atual()}", VERDE
            self.root.after(15000, self._mostrar_versao)  # depois de 15 s volta ao texto normal
        elif INSTALADO:
            txt, cor = f"Versão {self._versao_atual()} · clique para procurar atualização", APAGADO
        else:
            txt, cor = f"Versão {self._versao_atual()} · atualiza sozinho", APAGADO
        self.l_versao.configure(text=txt, text_color=cor)

    def _clique_versao(self):
        if self.versao_nova:
            self._baixar_e_instalar()
        elif INSTALADO:
            self.l_versao.configure(text="Procurando atualização…", text_color=CINZA)
            self._conferir_atualizacao(avisar=True, agendar=False)
            self.root.after(5000, self._mostrar_versao)

    # ---------- atualização da versão instalada ----------
    def _conferir_atualizacao(self, avisar=False, agendar=True):
        import threading

        def conferir():
            try:
                nova = atualizador_pc.versao_nova(self.repositorio)
                if nova:
                    self.bandeja.fila.put(("versao_nova", nova))
                elif avisar:
                    self.bandeja.fila.put(("aviso", f"Você já está na versão mais nova "
                                                    f"({atualizador_pc.versao_instalada()})."))
            except Exception as e:
                logging.warning("Atualização: %s", e)
                if avisar:
                    self.bandeja.fila.put(("aviso", "Não consegui procurar atualização agora."))

        threading.Thread(target=conferir, daemon=True).start()
        if agendar:
            self.root.after(3 * 60 * 60 * 1000, self._conferir_atualizacao)

    def _baixar_e_instalar(self):
        import threading
        self.bandeja.avisar("Baixando a atualização… o painel vai fechar e abrir de novo sozinho.")

        def baixar():
            try:
                self.bandeja.fila.put(("instalar", atualizador_pc.baixar_instalador(self.repositorio)))
            except Exception as e:
                logging.warning("Atualização: %s", e)
                self.bandeja.fila.put(("aviso", "Não consegui baixar a atualização. Tente de novo mais tarde."))

        threading.Thread(target=baixar, daemon=True).start()

    def _instalar(self, instalador):
        """Roda o instalador novo em modo silencioso (ele reabre o painel no fim) e fecha este."""
        try:
            subprocess.Popen([str(instalador), "/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART"],
                             creationflags=getattr(subprocess, "DETACHED_PROCESS", 0))
        except Exception:
            logging.exception("Falha ao abrir o instalador")
            self.bandeja.avisar("Não consegui abrir o instalador.")
            return
        self.sair()

    def _fechar_midea(self):
        for c in self.cartoes:
            m = getattr(c, "m", None)
            if m is not None:
                try:
                    self.motor.rodar(m.dev.close()).result(timeout=3)
                except Exception:
                    pass

    def reiniciar(self):
        """Fecha a conexão com o Midea, abre uma cópia nova do painel e encerra esta."""
        self.bandeja.parar()
        for c in self.cartoes:
            m = getattr(c, "m", None)
            if m is not None:
                try:
                    self.motor.rodar(m.dev.close()).result(timeout=3)
                except Exception:
                    pass
        try:
            flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
            comando = [sys.executable, "--esperar"] if INSTALADO else \
                [sys.executable, "-m", "app.ui.painel", "--esperar"]
            subprocess.Popen(comando, cwd=str(RAIZ),
                             creationflags=flags, close_fds=True)
        except Exception:
            logging.exception("Falha ao reiniciar o painel")
            self.l_resumo.configure(text="Não consegui reiniciar — feche e abra o painel", text_color=VERM_TXT)
            return
        self.root.destroy()
        os._exit(0)

    # ---------- celular ----------
    def _publicar_celular(self):
        """Copia o que está na tela para o site do celular ler."""
        try:
            self.celular.estado = {
                "titulo": self.root.title(),
                "hora": dt.datetime.now().strftime("%H:%M:%S"),
                "clima": self.clima.web,
                "timer": self.b_timer.cget("text").strip(),
                "timer_ativo": self.fim_timer is not None,
                "versao": getattr(self, "_versao_cache", ""),
                "sync": self.b_sync.cget("text").split("\n")[0].strip(),
                "ares": [c.para_celular(i) for i, c in enumerate(self.cartoes)],
            }
        except Exception:
            logging.exception("Celular: falha ao publicar estado")
        if not self.mostrar_endereco:
            n = self.celular.conectados()
            if n:
                txt, cor = f"● Celular: {n} conectado{'s' if n > 1 else ''}", VERDE
            else:
                txt, cor = "○ Celular: nenhum conectado", APAGADO
            self.l_celular.configure(text=txt, text_color=cor)
        self.root.after(1000, self._publicar_celular)

    def _ver_endereco(self):
        self.mostrar_endereco = True
        self.l_celular.configure(text=f"Abra no celular: {self.celular.endereco}", text_color=CIANO)
        self.root.after(8000, lambda: setattr(self, "mostrar_endereco", False))

    def _comandos_celular(self):
        """Executa na tela os comandos que chegaram do celular."""
        while True:
            try:
                cmd = self.celular.comandos.get_nowait()
            except Exception:
                break
            try:
                self._executar(cmd)
            except Exception:
                logging.exception("Celular: comando %s", cmd)
        self.root.after(150, self._comandos_celular)

    def _executar(self, cmd):
        acao, valor = cmd.get("acao"), cmd.get("valor")
        if acao == "desligar_todos":
            return self.desligar_todos()
        if acao == "ligar_todos":
            return self.ligar_todos()
        if acao == "timer":
            return self.ciclar_timer()
        if acao == "igualar":
            return self.sincronizar()
        if acao == "atualizar":
            return self.atualizar_tudo()
        i = cmd.get("i")
        if not isinstance(i, int) or not 0 <= i < len(self.cartoes):
            return
        c = self.cartoes[i]
        if acao == "ligar":
            c.ligar(bool(valor))
        elif acao == "temp" and valor in (-1, 1):
            c.mudar_temp(0.5 * valor)
        elif acao == "temp_alvo" and isinstance(valor, (int, float)):
            c.definir_temp(float(valor))
        elif acao == "modo" and valor in c.MAPA_MODO:
            c.definir_modo(valor)
        elif acao == "vento" and valor in c.MAPA_VENTO:
            c.definir_vento(valor)
        elif acao == "extra" and valor in c.b_extra:
            c.extra(valor)

    # ---------- ações ----------
    def _marcar_ultimo(self, cartao):
        self.ultimo = cartao
        self._texto_sync()

    def _origem_sync(self):
        if self.ultimo in self.cartoes:
            return self.ultimo
        return next((c for c in self.cartoes if c.ligado), self.cartoes[0] if self.cartoes else None)

    def _texto_sync(self):
        """O botão mostra a direção da cópia: ex. 'Copiar Escritório → Sala'."""
        origem = self._origem_sync()
        if not origem or len(self.cartoes) < 2:
            return
        destino = next(c for c in self.cartoes if c is not origem)
        self.b_sync.configure(text=f"Sincronizar {destino.comodo} com {origem.comodo}\n"
                                   f"copia modo, temperatura e ventilação")

    def desligar_todos(self):
        for c in self.cartoes:
            c.ligar(False)

    def ligar_todos(self):
        for c in self.cartoes:
            c.ligar(True)

    def ciclar_timer(self):
        self.idx_timer = (self.idx_timer + 1) % len(self.TIMERS)
        minutos = self.TIMERS[self.idx_timer]
        if minutos:
            self.fim_timer = dt.datetime.now() + dt.timedelta(minutes=minutos)
            self.b_timer.configure(fg_color=CIANO_ESC, border_color=BORDA_ATIVO)
        else:
            self.fim_timer = None
            self.b_timer.configure(text="  Timer geral: desligado", fg_color="#162635", border_color=LINHA_CAB)

    def sincronizar(self):
        """Copia o estado do último ar que você mexeu (ou do que estiver ligado) para o outro."""
        origem = self._origem_sync()
        if not origem:
            return
        estado = origem.estado()
        for c in self.cartoes:
            if c is not origem:
                c.aplicar(*estado)
        self._sync_livre = False
        self.b_sync.configure(text=f"  {origem.comodo} copiado para o outro ar")
        self.root.after(3000, lambda: (setattr(self, "_sync_livre", True), self._texto_sync()))


def mostrar_splash(root):
    """Tela de abertura com a arte do ArCasa (não aparece nos reinícios automáticos)."""
    try:
        from PIL import Image
        img = Image.open(PASTA_ASSETS / "splash.png")
        sp = ctk.CTkToplevel(root)
        sp.overrideredirect(True)
        sp.attributes("-topmost", True)
        w, h = img.size
        x = (sp.winfo_screenwidth() - w) // 2
        y = (sp.winfo_screenheight() - h) // 2
        sp.geometry(f"{w}x{h}+{x}+{y}")
        ctk.CTkLabel(sp, text="", image=ctk.CTkImage(light_image=img, dark_image=img, size=(w, h))).pack()
        sp.update()
        return sp
    except Exception:
        logging.exception("Splash")
        return None


def achar_tela(cfg):
    """Procura a tela do tablet (1280x800). Pode ser fixada no config.json em "painel": {"x":..,"y":..}."""
    p = cfg.get("painel", {})
    if "x" in p and "y" in p:
        return p["x"], p["y"], p.get("largura", LARG), p.get("altura", ALT)
    try:
        from screeninfo import get_monitors
        for m in get_monitors():
            if (m.width, m.height) == (LARG, ALT):
                return m.x, m.y, m.width, m.height
    except Exception as e:
        logging.warning("screeninfo: %s", e)
    return 40, 40, LARG, ALT


PORTA_TRAVA = 47231  # usada só para saber se o painel já está aberto


def ja_aberto():
    """Impede duas cópias do painel ao mesmo tempo (o Midea aceita uma conexão por vez)."""
    import socket
    global _trava
    _trava = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        _trava.bind(("127.0.0.1", PORTA_TRAVA))
        _trava.listen(1)
        return False
    except OSError:
        return True


def main():
    if "--esperar" in sys.argv:
        # reinício automático: espera a cópia antiga terminar de fechar (até 15 s)
        for _ in range(30):
            if not ja_aberto():
                logging.warning("Atualização automática: versão nova aberta")
                break
            _trava.close()
            time.sleep(0.5)
        else:
            logging.warning("Atualização automática: a cópia antiga não fechou a tempo")
            return
    elif ja_aberto():
        # já tem um painel aberto: pede para ele vir para a frente e sai
        import socket
        try:
            with socket.create_connection(("127.0.0.1", PORTA_TRAVA), timeout=2) as c:
                c.sendall(b"mostrar")
        except OSError:
            pass
        return
    prefs = preferencias()
    titulo = prefs.get("titulo", "ArCasa")
    comodos = prefs.get("comodos", {})
    motor = Motor()

    try:  # ícone próprio e agrupamento na barra de tarefas do Windows
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Endrews.ClimatizacaoCasa")
    except Exception:
        pass
    root = ctk.CTk()
    # sem terminal (pythonw), erros da tela sumiriam: manda para o log
    root.report_callback_exception = lambda tipo, valor, tb: logging.error(
        "Erro na tela", exc_info=(tipo, valor, tb))
    root.title(titulo)
    try:
        root.iconbitmap(str(ICONE))
    except Exception:
        pass

    fabricas = []
    cfg_midea = midea_config()
    if cfg_midea:
        cm = comodos.get("midea", {"nome": "Escritório", "icone": "💻"})
        try:
            midea = Midea(motor, cfg_midea, cm.get("aparelho", "Midea"))
            fabricas.append(lambda pai, cb, cm=cm: CartaoMidea(pai, root, midea, cm["nome"], cm["icone"], cb))
        except Exception:
            logging.exception("Falha ao iniciar Midea")
    cfg_lg = lg_config()
    if cfg_lg:
        lg = LG(motor, cfg_lg["token"], cfg_lg["pais"], cfg_lg["client_id"])
        cl = comodos.get("lg", {"nome": "Sala", "icone": "🛋"})
        fabricas.append(lambda pai, cb, cl=cl: CartaoLG(pai, root, lg, cl["nome"], cl["icone"], cb))

    if not fabricas:
        # nenhum ar configurado ainda (primeira vez): mostra onde preencher as chaves
        from tkinter import messagebox
        root.withdraw()
        messagebox.showinfo(
            titulo,
            "Nenhum ar-condicionado configurado ainda.\n\n"
            f"Preencha as chaves do LG e/ou do Midea no arquivo:\n{ARQ_ENV}\n\n"
            "Vou abrir essa pasta agora. O passo a passo está no README do projeto no GitHub "
            "(docs/CONFIGURAR.md). Depois de salvar, abra o ArCasa de novo.")
        try:
            os.startfile(str(ARQ_ENV.parent))  # só existe no Windows
        except Exception:
            pass
        root.destroy()
        return
    splash = None if "--esperar" in sys.argv else mostrar_splash(root)
    Painel(root, prefs, titulo, motor, fabricas, achar_tela(prefs))
    if splash:
        root.after(1600, splash.destroy)
    root.mainloop()


if __name__ == "__main__":
    main()
