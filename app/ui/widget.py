"""
Widget flutuante e compacto (fica por cima das outras janelas).
Arraste pela barra de cima; "–" recolhe/expande; "⟳" atualiza; "×" fecha.

Rodar (na raiz do projeto):  .venv/Scripts/python.exe -m app.ui.widget
"""
import json
import logging
import math

import customtkinter as ctk

from app.aparelhos.lg import LG
from app.aparelhos.midea import Midea
from app.config import ARQ_POS_WIDGET, ICONE, lg_config, midea_config, preferencias
from app.motor import Motor

ctk.set_appearance_mode("dark")
ATUALIZAR_SEG = 30
# =====================================================================


# paleta
FUNDO = "#0f1420"
CARTAO = "#18202e"
CARTAO_ON = "#172434"
BORDA = "#263043"
CIANO = "#38bdf8"
CIANO_HOVER = "#22a6e0"
CIANO_ESC = "#0c3349"
CIANO_TXT = "#7dd3fc"
TRILHO = "#273244"
TILE = "#202a3b"
TILE_HOVER = "#2a3649"
BRANCO = "#f1f5f9"
CINZA_TXT = "#94a3b8"
APAGADO = "#5b677a"
LARANJA_ESC = "#3d2a0f"
LARANJA_TXT = "#f0b060"
VERMELHO_ESC = "#3d1414"
VERMELHO_TXT = "#f47b7b"

TMIN, TMAX = 16.0, 30.0
LARG_CARTAO = 300


def F(tam, negrito=False):
    return ctk.CTkFont(family="Segoe UI", size=tam, weight="bold" if negrito else "normal")


def curto(txt, n=17):
    return txt if len(txt) <= n else txt[: n - 1] + "…"


def fmt(v):
    if v is None:
        return "--"
    return f"{float(v):.1f}".rstrip("0").rstrip(".").replace(".", ",")


ACOES = {
    "COOL": "Refrigerando até", "FAN": "Ventilando", "AIR_DRY": "Desumidificando",
    2: "Refrigerando até", 5: "Ventilando", 3: "Desumidificando", 1: "Automático em",
}


# ---------------------------------------------------------------------
class Mostrador:
    """Arco de temperatura (16–30 °C) desenhado num Canvas."""

    def __init__(self, pai, tam=200):
        self.tam = tam
        self.cv = ctk.CTkCanvas(pai, width=tam, height=int(tam * 0.86), bg=CARTAO, highlightthickness=0)
        self.cv.pack(pady=(4, 0))

    def fundo(self, cor):
        self.cv.configure(bg=cor)

    def desenhar(self, alvo, ligado, linha1, linha2, cor_fundo):
        cv, t = self.cv, self.tam
        cv.delete("all")
        cv.configure(bg=cor_fundo)
        cx, cy, r = t / 2, t / 2 + 4, t / 2 - 18
        caixa = (cx - r, cy - r, cx + r, cy + r)

        # tracinhos
        for i in range(29):
            ang = math.radians(225 - 270 * i / 28)
            r1, r2 = r + 9, r + (14 if i % 7 == 0 else 12)
            cv.create_line(cx + r1 * math.cos(ang), cy - r1 * math.sin(ang),
                           cx + r2 * math.cos(ang), cy - r2 * math.sin(ang),
                           fill=TRILHO if not ligado else "#34445c", width=1)

        cv.create_arc(*caixa, start=225, extent=-270, style="arc", outline=TRILHO, width=10)
        frac = 0.0 if alvo is None else max(0.0, min(1.0, (float(alvo) - TMIN) / (TMAX - TMIN)))
        cor = CIANO if ligado else APAGADO
        if frac > 0:
            cv.create_arc(*caixa, start=225, extent=-270 * frac, style="arc", outline=cor, width=10)
        ang = math.radians(225 - 270 * frac)
        kx, ky = cx + r * math.cos(ang), cy - r * math.sin(ang)
        cv.create_oval(kx - 8, ky - 8, kx + 8, ky + 8, fill=BRANCO if ligado else CINZA_TXT, outline=cor, width=3)

        # textos
        cv.create_text(cx, cy - 26, text=linha1, fill=CINZA_TXT, font=("Segoe UI", 10))
        cv.create_text(cx, cy + 4, text=f"{fmt(alvo)}°", fill=BRANCO if ligado else CINZA_TXT,
                       font=("Segoe UI", 30, "bold"))
        cv.create_text(cx, cy + 34, text=linha2, fill=CINZA_TXT, font=("Segoe UI", 9))
        cv.create_text(cx - r + 6, cy + r - 2, text="16°", fill=APAGADO, font=("Segoe UI", 9))
        cv.create_text(cx + r - 6, cy + r - 2, text="30°", fill=APAGADO, font=("Segoe UI", 9))


class Bloco:
    """Botão quadrado com ícone, título e valor embaixo (estilo do exemplo)."""

    def __init__(self, pai, icone, titulo, cmd):
        self.f = ctk.CTkFrame(pai, fg_color="transparent")
        self.b = ctk.CTkButton(self.f, text=icone, width=48, height=40, corner_radius=14, font=F(17),
                               fg_color=TILE, hover_color=TILE_HOVER, text_color=CINZA_TXT, command=cmd)
        self.b.pack()
        ctk.CTkLabel(self.f, text=titulo, font=F(11, True), text_color=BRANCO, height=16).pack(pady=(4, 0))
        self.l_valor = ctk.CTkLabel(self.f, text="--", font=F(10), text_color=CINZA_TXT, height=14)
        self.l_valor.pack()

    def pintar(self, valor, ativo):
        self.l_valor.configure(text=valor)
        self.b.configure(fg_color=CIANO if ativo else TILE, hover_color=CIANO_HOVER if ativo else TILE_HOVER,
                         text_color="#06202e" if ativo else CINZA_TXT)


class Info:
    """Mini-cartão de informação (ambiente, externa, consumo)."""

    def __init__(self, pai, icone, rotulo):
        self.f = ctk.CTkFrame(pai, fg_color=TILE, corner_radius=12)
        topo = ctk.CTkFrame(self.f, fg_color="transparent")
        topo.pack(padx=10, pady=(6, 0), anchor="w")
        ctk.CTkLabel(topo, text=icone, font=F(12), text_color=CIANO_TXT, height=16).pack(side="left")
        self.l_valor = ctk.CTkLabel(topo, text="--", font=F(13, True), text_color=BRANCO, height=16)
        self.l_valor.pack(side="left", padx=(5, 0))
        ctk.CTkLabel(self.f, text=rotulo, font=F(10), text_color=CINZA_TXT, height=14).pack(
            padx=10, pady=(0, 6), anchor="w")


# ---------------------------------------------------------------------
class Cartao:
    MODOS = []    # [(codigo, "rótulo")]
    VENTO = []
    CHIPS = []    # [(chave, "rótulo")]
    passo = 0.5

    def __init__(self, pai, root, nome, local):
        self.root = root
        self.ligado = None
        self.estado = {}
        self.f = ctk.CTkFrame(pai, fg_color=CARTAO, corner_radius=18, border_width=1, border_color=BORDA,
                              width=LARG_CARTAO)
        self.f.pack(side="left", fill="y", padx=6)

        # cabeçalho: nome + interruptor
        topo = ctk.CTkFrame(self.f, fg_color="transparent")
        topo.pack(fill="x", padx=16, pady=(14, 0))
        self.var_power = ctk.BooleanVar(value=False)
        self.sw = ctk.CTkSwitch(topo, text="", variable=self.var_power, command=self._switch,
                                width=52, switch_width=46, switch_height=24,
                                progress_color=CIANO, button_color=BRANCO, button_hover_color="#e2e8f0",
                                fg_color=TRILHO)
        self.sw.pack(side="right", padx=(12, 0))
        esq = ctk.CTkFrame(topo, fg_color="transparent")
        esq.pack(side="left", fill="x", expand=True)
        self.l_nome = ctk.CTkLabel(esq, text=curto(nome), font=F(14, True), text_color=BRANCO, anchor="w", height=20)
        self.l_nome.pack(anchor="w")
        self.l_sub = ctk.CTkLabel(esq, text=local, font=F(11), text_color=CINZA_TXT, anchor="w", height=16)
        self.l_sub.pack(anchor="w")

        # etiqueta de estado
        self.pill = ctk.CTkLabel(self.f, text="  ◌ Conectando…  ", font=F(10), corner_radius=10,
                                 fg_color=LARANJA_ESC, text_color=LARANJA_TXT, height=20)
        self.pill.pack(anchor="w", padx=16, pady=(6, 0))

        # mostrador + / −
        self.mostrador = Mostrador(self.f)
        botoes = ctk.CTkFrame(self.f, fg_color="transparent")
        botoes.pack(pady=(0, 4))
        for txt, d in (("−", -1), ("+", 1)):
            ctk.CTkButton(botoes, text=txt, width=40, height=40, corner_radius=20, font=F(18),
                          fg_color=TILE, hover_color=TILE_HOVER, text_color=BRANCO,
                          command=lambda s=d: self.mudar_temp(s * self.passo)).pack(side="left", padx=14)

        # blocos de ação
        linha = ctk.CTkFrame(self.f, fg_color="transparent")
        linha.pack(fill="x", padx=12, pady=(8, 0))
        self.blocos = {}
        for chave, icone, titulo in self.BLOCOS:
            bl = Bloco(linha, icone, titulo, lambda c=chave: self.bloco_clicado(c))
            bl.f.pack(side="left", expand=True)
            self.blocos[chave] = bl

        # chips extras
        chips = ctk.CTkFrame(self.f, fg_color="transparent")
        chips.pack(fill="x", padx=14, pady=(10, 0))
        self.chips = {}
        for chave, txt in self.CHIPS:
            b = ctk.CTkButton(chips, text=txt, height=24, width=10, corner_radius=12, font=F(10),
                              fg_color="transparent", hover_color=TILE, border_width=1, border_color=BORDA,
                              text_color=CINZA_TXT, command=lambda c=chave: self.chip_clicado(c))
            b.pack(side="left", padx=(0, 5))
            self.chips[chave] = b

        # informações
        infos = ctk.CTkFrame(self.f, fg_color="transparent")
        infos.pack(fill="x", padx=14, pady=(12, 14))
        self.infos = {}
        for chave, icone, rotulo in self.INFOS:
            i = Info(infos, icone, rotulo)
            i.f.pack(side="left", expand=True, fill="x", padx=3)
            self.infos[chave] = i

    # ---------- helpers ----------
    def _switch(self):
        self.ligar(self.var_power.get())

    @staticmethod
    def proximo(opcoes, atual):
        cods = [c for c, _ in opcoes]
        i = cods.index(atual) if atual in cods else -1
        return cods[(i + 1) % len(cods)]

    @staticmethod
    def rotulo(opcoes, atual):
        return dict(opcoes).get(atual, "--")

    def pintar(self, ligado, alvo, modo, blocos, chips, infos, pill=None):
        cor_fundo = CARTAO_ON if ligado else CARTAO
        if ligado != self.ligado:
            self.ligado = ligado
            self.f.configure(fg_color=cor_fundo, border_color=CIANO if ligado else BORDA)
            self.l_nome.configure(text_color=BRANCO if ligado else CINZA_TXT)
        self.var_power.set(bool(ligado))

        linha1 = ACOES.get(modo, "Ligado") if ligado else "Desligado"
        linha2 = infos.get("ambiente_txt", "")
        self.mostrador.desenhar(alvo, ligado, linha1, linha2, cor_fundo)

        for chave, (valor, ativo) in blocos.items():
            self.blocos[chave].pintar(valor, ativo and ligado)
        for chave, b in self.chips.items():
            on = bool(chips.get(chave)) and ligado
            b.configure(fg_color=CIANO_ESC if on else "transparent", border_color=CIANO if on else BORDA,
                        text_color=CIANO_TXT if on else CINZA_TXT)
        for chave, i in self.infos.items():
            i.l_valor.configure(text=infos.get(chave, "--"))

        if pill:
            texto, fundo, cor = pill
        elif ligado:
            texto, fundo, cor = "● Ligado", "#0f3d2e", "#34d399"
        else:
            texto, fundo, cor = "● Desligado", VERMELHO_ESC, VERMELHO_TXT
        self.pill.configure(text=f"  {texto}  ", fg_color=fundo, text_color=cor)

    def enviando(self):
        self.pill.configure(text="  ⟳ Enviando…  ", fg_color=CIANO_ESC, text_color=CIANO_TXT)

    def erro(self, msg):
        self.pill.configure(text=f"  ⚠ {msg[:38]}  ", fg_color=VERMELHO_ESC, text_color=VERMELHO_TXT)

    # subclasses
    def ligar(self, on): ...
    def mudar_temp(self, delta): ...
    def bloco_clicado(self, chave): ...
    def chip_clicado(self, chave): ...
    def atualizar(self): ...


# ---------------------------------------------------------------------
class CartaoLG(Cartao):
    MODOS = [("COOL", "Frio"), ("FAN", "Ventilar"), ("AIR_DRY", "Desumid.")]
    VENTO = [("LOW", "Baixa"), ("MID", "Média"), ("HIGH", "Alta"), ("AUTO", "Auto")]
    TIMER = [(0, "Desligado"), (1, "1 hora"), (2, "2 horas"), (4, "4 horas"), (8, "8 horas")]
    BLOCOS = [("modo", "❄", "Modo"), ("vento", "≋", "Ventilação"), ("timer", "⏱", "Timer")]
    CHIPS = [("swing", "Swing"), ("luz", "Luz do display")]
    INFOS = [("ambiente", "🌡", "Ambiente")]

    def __init__(self, pai, root, lg):
        self.lg = lg
        self.st, self.ocupado = {}, False
        super().__init__(pai, root, lg.nome, "LG ThinQ")

    def atualizar(self):
        if not self.ocupado:
            self.lg.status(self._retorno)

    def enviar(self, payload):
        if self.ocupado:
            return
        self.ocupado = True
        self.enviando()
        self.lg.enviar(payload, cb=self._retorno)

    def ligar(self, on):
        self.enviar({"operation": {"airConOperationMode": "POWER_ON" if on else "POWER_OFF"}})

    def mudar_temp(self, delta):
        t = self.st.get("temperature", {})
        if t.get("targetTemperature") is None:
            return
        novo = max(t.get("minTargetTemperature", 16), min(t.get("maxTargetTemperature", 30),
                                                          t["targetTemperature"] + delta))
        self.enviar({"temperature": {"targetTemperature": novo, "unit": "C"}})

    def _timer_atual(self):
        s = self.st.get("sleepTimer", {})
        return s.get("relativeHourToStop", 0) if s.get("relativeStopTimer") == "SET" else 0

    def bloco_clicado(self, chave):
        if chave == "modo":
            self.enviar({"airConJobMode": {"currentJobMode": self.proximo(
                self.MODOS, self.st.get("airConJobMode", {}).get("currentJobMode"))}})
        elif chave == "vento":
            self.enviar({"airFlow": {"windStrength": self.proximo(
                self.VENTO, self.st.get("airFlow", {}).get("windStrength"))}})
        elif chave == "timer":
            prox = self.proximo(self.TIMER, self._timer_atual())
            if prox == 0:
                self.enviar({"sleepTimer": {"relativeStopTimer": "UNSET"}})
            else:
                self.enviar({"sleepTimer": {"relativeHourToStop": prox, "relativeMinuteToStop": 0}})

    def chip_clicado(self, chave):
        if chave == "swing":
            self.enviar({"windDirection": {"rotateUpDown": not self.st.get("windDirection", {}).get("rotateUpDown", False)}})
        elif chave == "luz":
            atual = self.st.get("display", {}).get("light", "ON")
            self.enviar({"display": {"light": "OFF" if atual == "ON" else "ON"}})

    def _retorno(self, fut):
        self.root.after(0, self._aplicar, fut)

    def _aplicar(self, fut):
        self.ocupado = False
        try:
            self.st = fut.result() or {}
        except Exception as e:
            logging.warning("LG: %s", e)
            self.erro(f"Erro LG: {e}")
            return
        st = self.st
        self.l_nome.configure(text=curto(self.lg.nome))
        t = st.get("temperature", {})
        ligado = st.get("operation", {}).get("airConOperationMode") == "POWER_ON"
        modo = st.get("airConJobMode", {}).get("currentJobMode")
        vento = st.get("airFlow", {}).get("windStrength")
        timer = self._timer_atual()
        amb = fmt(t.get("currentTemperature"))
        pill = None
        if st.get("runState", {}).get("currentState") == "ERROR":
            pill = ("⚠ Aparelho informou erro", VERMELHO_ESC, VERMELHO_TXT)
        self.pintar(
            ligado, t.get("targetTemperature"), modo,
            {"modo": (self.rotulo(self.MODOS, modo), True),
             "vento": (self.rotulo(self.VENTO, vento), True),
             "timer": (self.rotulo(self.TIMER, timer), timer > 0)},
            {"swing": st.get("windDirection", {}).get("rotateUpDown"),
             "luz": st.get("display", {}).get("light") == "ON"},
            {"ambiente": f"{amb}°", "ambiente_txt": f"Ambiente {amb} °C"},
            pill,
        )


# ---------------------------------------------------------------------
class CartaoMidea(Cartao):
    MODOS = [(2, "Frio"), (5, "Ventilar"), (3, "Desumid."), (1, "Auto")]
    VENTO = [(40, "Baixa"), (60, "Média"), (80, "Alta"), (102, "Auto")]
    BLOCOS = [("modo", "❄", "Modo"), ("vento", "≋", "Ventilação"), ("boost_mode", "⚡", "Boost")]
    CHIPS = [("swing_vertical", "Swing"), ("eco_mode", "ECO"), ("sleep_mode", "Sono"), ("screen_display", "LED")]
    INFOS = [("ambiente", "🌡", "Ambiente"), ("externa", "☁", "Externa"), ("compressor", "⚙", "Compressor")]

    def __init__(self, pai, root, midea):
        self.m = midea
        self.a = {}
        super().__init__(pai, root, midea.nome, "Midea · rede local")

    def _enviar(self, attr, valor):
        self.enviando()
        self.m.definir(attr, valor)
        self.root.after(2500, self.atualizar)

    def ligar(self, on):
        self._enviar("power", bool(on))

    def mudar_temp(self, delta):
        alvo = self.a.get("target_temperature")
        if alvo is None:
            return
        self.enviando()
        self.m.temperatura(max(TMIN, min(TMAX, float(alvo) + delta)))
        self.root.after(2500, self.atualizar)

    def bloco_clicado(self, chave):
        if chave == "modo":
            self._enviar("mode", self.proximo(self.MODOS, self.a.get("mode")))
        elif chave == "vento":
            self._enviar("fan_speed", self.proximo(self.VENTO, self.a.get("fan_speed")))
        else:
            self._enviar(chave, not bool(self.a.get(chave)))

    def chip_clicado(self, chave):
        self._enviar(chave, not bool(self.a.get(chave)))

    def atualizar(self):
        try:
            a, disponivel = self.m.attrs()
        except Exception as e:
            logging.warning("Midea: %s", e)
            self.erro(f"Erro Midea: {e}")
            return
        self.a = a
        ligado = bool(a.get("power")) and disponivel
        pill = None
        if not disponivel:
            pill = ("◌ Conectando ao aparelho…", LARANJA_ESC, LARANJA_TXT)
        elif a.get("error_code"):
            pill = (f"⚠ Erro {a.get('error_code')}", VERMELHO_ESC, VERMELHO_TXT)
        amb = fmt(a.get("indoor_temperature"))
        # compressor girando = está gelando; parado com o ar ligado = já chegou na temperatura
        comp = ("Ligado" if (a.get("compressor_frequency") or 0) > 0 else "Em pausa") if a.get("power") else "—"
        self.pintar(
            ligado, a.get("target_temperature"), a.get("mode"),
            {"modo": (self.rotulo(self.MODOS, a.get("mode")), True),
             "vento": (self.rotulo(self.VENTO, a.get("fan_speed")), True),
             "boost_mode": ("Ligado" if a.get("boost_mode") else "Desligado", bool(a.get("boost_mode")))},
            a,
            {"ambiente": f"{amb}°", "externa": f"{fmt(a.get('outdoor_temperature'))}°",
             "compressor": comp, "ambiente_txt": f"Ambiente {amb} °C"},
            pill,
        )


class CartaoAviso:
    def __init__(self, pai, titulo, texto):
        f = ctk.CTkFrame(pai, fg_color=CARTAO, corner_radius=18, border_width=1, border_color=BORDA,
                         width=LARG_CARTAO)
        f.pack(side="left", fill="y", padx=6)
        ctk.CTkLabel(f, text=titulo, font=F(15, True), text_color=CINZA_TXT, anchor="w").pack(
            fill="x", padx=16, pady=(14, 0))
        ctk.CTkLabel(f, text=texto, font=F(11), text_color=VERMELHO_TXT, anchor="w", wraplength=260,
                     justify="left").pack(fill="x", padx=16, pady=(4, 14))

    def atualizar(self):
        pass


# =====================================================================
# Janela
# =====================================================================
class Widget:
    def __init__(self, root, fabricas, titulo="Climatização Casa"):
        self.titulo = titulo
        self.root = root
        self.recolhido = False
        root.overrideredirect(True)
        root.attributes("-topmost", True)
        root.configure(fg_color=FUNDO)
        self._posicionar()

        barra = ctk.CTkFrame(root, fg_color="transparent")
        barra.pack(fill="x", padx=14, pady=(10, 6))
        self.l_titulo = ctk.CTkLabel(barra, text=f"❄  {titulo}", font=F(12, True), text_color=CINZA_TXT)
        self.l_titulo.pack(side="left")
        for txt, cmd in (("✕", root.destroy), ("–", self.recolher), ("⟳", self.atualizar)):
            b = ctk.CTkButton(barra, text=txt, width=28, height=26, corner_radius=9, font=F(12),
                              fg_color=CARTAO, hover_color=TILE_HOVER, text_color=CINZA_TXT, command=cmd)
            b.pack(side="right", padx=(5, 0))
            if txt == "–":
                self.b_rec = b
        for w in (barra, self.l_titulo):
            w.bind("<ButtonPress-1>", self._ini_arraste)
            w.bind("<B1-Motion>", self._arrastar)

        self.corpo = ctk.CTkFrame(root, fg_color="transparent")
        self.corpo.pack(fill="both", padx=8, pady=(0, 12))
        self.cartoes = [fab(self.corpo) for fab in fabricas]

        self.atualizar()
        for atraso in (5000, 15000, 45000):  # a Midea demora um pouco na 1ª conexão
            root.after(atraso, self.atualizar)
        self._agendar()

    def atualizar(self):
        for c in self.cartoes:
            c.atualizar()
        self.root.after(300, self._titulo)

    def _titulo(self):
        n = sum(1 for c in self.cartoes if getattr(c, "ligado", False))
        self.l_titulo.configure(text=f"❄  {self.titulo} · {n} ligado{'s' if n != 1 else ''}")

    def _agendar(self):
        self.root.after(ATUALIZAR_SEG * 1000, lambda: (self.atualizar(), self._agendar()))

    def _posicionar(self):
        try:
            p = json.loads(ARQ_POS_WIDGET.read_text())
            self.root.geometry(f"+{p['x']}+{p['y']}")
        except Exception:
            self.root.geometry(f"+{self.root.winfo_screenwidth() - 700}+60")

    def _ini_arraste(self, e):
        self._dx, self._dy = e.x_root - self.root.winfo_x(), e.y_root - self.root.winfo_y()

    def _arrastar(self, e):
        x, y = e.x_root - self._dx, e.y_root - self._dy
        self.root.geometry(f"+{x}+{y}")
        try:
            ARQ_POS_WIDGET.write_text(json.dumps({"x": x, "y": y}))
        except Exception:
            pass

    def recolher(self):
        self.recolhido = not self.recolhido
        if self.recolhido:
            self.corpo.pack_forget()
            self.b_rec.configure(text="+")
        else:
            self.corpo.pack(fill="both", padx=8, pady=(0, 12))
            self.b_rec.configure(text="–")


def main():
    prefs = preferencias()
    titulo = prefs.get("titulo", "Climatização Casa")
    comodos = prefs.get("comodos", {})
    motor = Motor()
    root = ctk.CTk()
    root.title(titulo)
    try:
        root.iconbitmap(str(ICONE))
    except Exception:
        pass
    fabricas = []

    cfg_midea = midea_config()
    if cfg_midea:
        nome = comodos.get("midea", {}).get("aparelho", "Midea Escritório")
        try:
            midea = Midea(motor, cfg_midea, nome)
            fabricas.append(lambda pai: CartaoMidea(pai, root, midea))
        except Exception as e:
            logging.exception("Falha ao iniciar Midea")
            msg = f"Não foi possível iniciar: {str(e)[:80]}"
            fabricas.append(lambda pai: CartaoAviso(pai, nome, msg))

    cfg_lg = lg_config()
    if cfg_lg:
        lg = LG(motor, cfg_lg["token"], cfg_lg["pais"], cfg_lg["client_id"])
        fabricas.append(lambda pai: CartaoLG(pai, root, lg))

    Widget(root, fabricas, titulo)
    root.mainloop()


if __name__ == "__main__":
    main()
