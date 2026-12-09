# Receita do PyInstaller: gera a pasta dist/Climatizacao com o Climatizacao.exe
# Rodar na raiz:  pyinstaller instalador/climatizacao.spec --noconfirm
from PyInstaller.utils.hooks import collect_all

datas, binaries, hidden = [], [], []
for pacote in ("customtkinter", "thinqconnect", "midealocal"):
    d, b, h = collect_all(pacote)
    datas += d
    binaries += b
    hidden += h

datas += [
    ("../app/celular/static", "app/celular/static"),
    ("../assets", "assets"),
    ("../config/config.json", "config"),
    ("../.env.example", "."),
]
hidden += ["pystray._win32", "PIL._tkinter_finder"]

a = Analysis(["../climatizacao.py"], pathex=[".."], datas=datas, binaries=binaries, hiddenimports=hidden)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="Climatizacao", console=False,
          icon="../assets/climatizacao.ico")
coll = COLLECT(exe, a.binaries, a.datas, name="Climatizacao")
