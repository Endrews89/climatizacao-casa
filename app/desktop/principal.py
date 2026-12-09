"""Ponto de partida do painel do PC: monta as peças (serviços -> controladores -> telas) e abre a janela.

Rodar (na raiz do projeto):  .venv/Scripts/python.exe -m app
"""
import logging
import os
import sys

import customtkinter as ctk

from app.celular.servidor import PORTA_PADRAO, ServidorCelular
from app.config import ARQ_ENV, ICONE, PASTA_ASSETS, PASTA_DADOS, lg_config, midea_config, preferencias
from app.controle.ar_lg import ControladorLG
from app.controle.ar_midea import ControladorMidea
from app.controle.casa import Casa
from app.controle.clima import ControladorClima
from app.desktop.agenda_tk import AgendaTk
from app.desktop.janela import Painel
from app.desktop.processo import Trava
from app.dominio.contas import Contas
from app.servicos import atualizador
from app.servicos.clima import OpenMeteo
from app.servicos.motor import Motor

LARG, ALT = 1280, 800   # tela do tablet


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


def criar_ares(prefs, motor, agenda):
    """Cria um controlador para cada ar configurado no .env (Midea primeiro, depois LG)."""
    comodos = prefs.get("comodos", {})
    ares = []
    cfg_midea = midea_config()
    if cfg_midea:
        cm = comodos.get("midea", {"nome": "Escritório", "icone": "💻"})
        try:
            from app.servicos.midea import Midea
            cliente = Midea(motor, cfg_midea, cm.get("aparelho", "Midea"))
            ares.append(ControladorMidea(cliente, cm["nome"], cm.get("icone", ""), agenda))
        except Exception:
            logging.exception("Falha ao iniciar Midea")
    cfg_lg = lg_config()
    if cfg_lg:
        from app.servicos.lg import LG
        cl = comodos.get("lg", {"nome": "Sala", "icone": "🛋"})
        cliente = LG(motor, cfg_lg["token"], cfg_lg["pais"], cfg_lg["client_id"])
        ares.append(ControladorLG(cliente, cl["nome"], cl.get("icone", ""), agenda))
    return ares


def mostrar_splash(root):
    """Tela de abertura com a arte do ArCasa (não aparece nos reinícios automáticos)."""
    try:
        from PIL import Image
        img = Image.open(PASTA_ASSETS / "splash.png")
        sp = ctk.CTkToplevel(root)
        sp.overrideredirect(True)
        sp.attributes("-topmost", True)
        w, h = img.size
        sp.geometry(f"{w}x{h}+{(sp.winfo_screenwidth() - w) // 2}+{(sp.winfo_screenheight() - h) // 2}")
        ctk.CTkLabel(sp, text="", image=ctk.CTkImage(light_image=img, dark_image=img, size=(w, h))).pack()
        sp.update()
        return sp
    except Exception:
        logging.exception("Splash")
        return None


def avisar_sem_ares(root, titulo):
    """Primeira vez, nenhum ar configurado: mostra onde preencher as chaves."""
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


def main():
    reinicio = "--esperar" in sys.argv
    trava = Trava()
    if reinicio:
        if not trava.esperar():
            logging.warning("Atualização automática: a cópia antiga não fechou a tempo")
            return
        logging.warning("Atualização automática: versão nova aberta")
    elif not trava.pegar():
        Trava.chamar_aberta()   # já tem um painel aberto: ele vem para a frente
        return

    ctk.set_appearance_mode("dark")
    prefs = preferencias()
    titulo = prefs.get("titulo", "ArCasa")
    try:  # ícone próprio e agrupamento na barra de tarefas do Windows
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Endrews.ClimatizacaoCasa")
    except Exception:
        pass
    root = ctk.CTk()
    # sem terminal (pythonw), erros da tela sumiriam: manda para o log
    root.report_callback_exception = lambda tipo, valor, tb: logging.error("Erro na tela", exc_info=(tipo, valor, tb))
    root.title(titulo)
    try:
        root.iconbitmap(str(ICONE))
    except Exception:
        pass

    motor = Motor()
    agenda = AgendaTk(root)
    ares = criar_ares(prefs, motor, agenda)
    if not ares:
        avisar_sem_ares(root, titulo)
        root.destroy()
        return

    splash = None if reinicio else mostrar_splash(root)
    casa = Casa(ares, agenda)
    cl = prefs.get("clima", {})
    clima = ControladorClima(OpenMeteo(motor, cl.get("lat", -23.18), cl.get("lon", -45.88)),
                             cl.get("cidade", "São José dos Campos"), agenda)
    cel = prefs.get("celular", {})
    celular = None
    if cel.get("ativo", True):
        contas = Contas(PASTA_DADOS / "usuarios.json")
        celular = ServidorCelular(motor, int(cel.get("porta", PORTA_PADRAO)), contas=contas)
    Painel(root, agenda, casa, clima, celular, titulo, achar_tela(prefs), trava,
           prefs.get("repositorio", atualizador.REPOSITORIO))
    if splash:
        root.after(1600, splash.destroy)
    root.mainloop()
