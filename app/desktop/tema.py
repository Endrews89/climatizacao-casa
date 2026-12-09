"""Cores, fontes e ícones do ArCasa no PC (as mesmas cores da página do celular)."""
import customtkinter as ctk

from app.config import PASTA_ASSETS  # noqa: F401 (usado também por componentes.Carregando)

# ---------- paleta: cores medidas na imagem de referência (Gemini) ----------
FUNDO = "#0b1622"          # fundo da janela (com as linhas de circuito por cima)
CIRCUITO, CIRCUITO_PONTO = "#16283a", "#1f3a52"
CABECALHO = "#132634"      # barra superior
LINHA_CAB = "#2d3e51"      # linha embaixo da barra superior
CARTAO = "#192d3d"         # cartões (clima e ares)
CARTAO_ON = "#1a2f40"
BORDA_CARTAO = "#33495c"
BORDA = "#3b526a"          # botões e sub-cartões
BORDA_CIANO = "#3d7d9c"    # cartão do ar ligado
BORDA_ATIVO = "#5fb3d6"    # botão ativo, "Hoje" e sincronizar
CIANO = "#38bdf8"
CIANO_HOVER = "#22a6e0"
CIANO_ESC = "#275a73"      # fundo do botão ativo
CIANO_ESC_HOVER = "#2e6683"
HOJE = "#255771"
SYNC = "#1d4054"
TRILHO = "#2c3e50"         # trilha do arco de temperatura
TRACO_ON = "#2b4258"
ARCO_OFF = "#3b4b5c"
TILE = "#273d51"           # botões e sub-cartões
TILE_HOVER = "#30485f"
OFF_TILE = "#1f3142"       # controles de um ar desligado
OFF_BORDA = "#2d3e50"
OFF_TXT = "#8794a3"
INDISPONIVEL = "#33414f"   # opção que o aparelho não tem
CAMPO = "#09141f"          # caixas de texto
BRANCO = "#f8fafc"
TEXTO = "#e2e8f0"
CINZA = "#94a3b8"
APAGADO = "#64748b"
AMARELO = "#fbbf24"
VERDE = "#22c55e"
VERDE_ESC = "#0f2e22"
LARANJA_ESC = "#3a3220"
LARANJA_TXT = "#fbbf24"
VERM_ESC = "#3a1f26"
VERM_TXT = "#f87171"

# rodapé
DESLIGAR = {"fg_color": "#2a2631", "hover_color": "#352f3c", "border_color": "#5a4450"}
LIGAR = {"fg_color": "#1a3041", "hover_color": "#213a4e", "border_color": "#42657c"}
TIMER_OFF = {"fg_color": "#162635", "border_color": LINHA_CAB}
TIMER_ON = {"fg_color": CIANO_ESC, "border_color": BORDA_ATIVO}

# etiquetas por nível (fundo, texto)
CORES_NIVEL = {"info": (CIANO_ESC, BRANCO), "alerta": (LARANJA_ESC, LARANJA_TXT), "erro": (VERM_ESC, VERM_TXT),
               "ok": (TILE, CINZA)}

FONTE = "Segoe UI"
_FONTES = {}
_ICONES = {}


def F(tamanho, negrito=False):  # noqa: N802 (nome curto, usado em todas as telas)
    chave = (tamanho, negrito)
    if chave not in _FONTES:
        _FONTES[chave] = ctk.CTkFont(family=FONTE, size=tamanho, weight="bold" if negrito else "normal")
    return _FONTES[chave]


def icone(nome, cor=CINZA, tam=18):
    """Ícone de linha (PNG branco em assets/icones) pintado na cor pedida. Guardado em cache."""
    chave = (nome, cor, tam)
    if chave not in _ICONES:
        try:
            from PIL import Image
            base = Image.open(PASTA_ASSETS / "icones" / f"{nome}.png").convert("RGBA")
            r, g, b = (int(cor[i:i + 2], 16) for i in (1, 3, 5))
            pintado = Image.new("RGBA", base.size, (r, g, b, 255))
            pintado.putalpha(base.getchannel("A"))
            _ICONES[chave] = ctk.CTkImage(light_image=pintado, dark_image=pintado, size=(tam, tam))
        except Exception:
            _ICONES[chave] = None
    return _ICONES[chave]
