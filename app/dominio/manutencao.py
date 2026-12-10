"""
Controle de manutenção dos ares (limpeza do filtro e higienização completa).

- Intervalos e datas iniciais: config/config.json -> "manutencao"
- Registros e histórico:        dados/manutencao.json
"""
import datetime as dt
import json

from app.config import PASTA_DADOS, preferencias

ARQ = PASTA_DADOS / "manutencao.json"

TIPOS = {
    "filtro": {"nome": "Limpeza do filtro", "icone": "🧽", "intervalo_padrao": 30},
    "higienizacao": {"nome": "Higienização completa", "icone": "🧴", "intervalo_padrao": 180},
}
AVISO_DIAS = 7  # começa a avisar quando faltar isso


def _cfg():
    return preferencias().get("manutencao", {})


def _ler():
    if ARQ.exists():
        return json.loads(ARQ.read_text(encoding="utf-8"))
    return {}


def _salvar(dados):
    ARQ.write_text(json.dumps(dados, indent=2, ensure_ascii=False), encoding="utf-8")


def historico(aparelho, tipo=None):
    """Lista de registros (mais recente primeiro). Cada um: data, tipo, valor, profissional, telefone, obs."""
    itens = _ler().get(aparelho, {}).get("historico", [])
    if tipo:
        itens = [i for i in itens if i["tipo"] == tipo]
    return sorted(itens, key=lambda i: i["data"], reverse=True)


def ultima(aparelho, tipo):
    """Data da última vez: o mais recente entre o histórico e a data inicial do config."""
    datas = [i["data"] for i in historico(aparelho, tipo)]
    antigo = _ler().get(aparelho, {}).get(tipo)  # formato da 1ª versão (só a data)
    if isinstance(antigo, str):
        datas.append(antigo)
    inicial = _cfg().get(aparelho, {}).get(tipo)
    if inicial:
        datas.append(inicial)
    return dt.date.fromisoformat(max(datas)) if datas else None


def ultimo_profissional(aparelho=None):
    """Último profissional usado (de qualquer ar, se `aparelho` for None) para pré-preencher o formulário."""
    dados = _ler()
    aparelhos = [aparelho] if aparelho else list(dados)
    itens = [i for a in aparelhos for i in dados.get(a, {}).get("historico", []) if i.get("profissional")]
    if not itens:
        return {}
    i = max(itens, key=lambda x: x["data"])
    return {"profissional": i.get("profissional", ""), "telefone": i.get("telefone", "")}


def registrar(aparelho, tipo, data=None, valor=None, profissional="", telefone="", obs=""):
    dados = _ler()
    reg = {
        "data": (data or dt.date.today()).isoformat(),
        "tipo": tipo,
        "valor": valor,
        "profissional": profissional.strip(),
        "telefone": telefone.strip(),
        "obs": obs.strip(),
        "registrado_em": dt.datetime.now().isoformat(timespec="seconds"),
    }
    dados.setdefault(aparelho, {}).setdefault("historico", []).append(reg)
    _salvar(dados)
    return reg


def remover(aparelho, registrado_em):
    """Apaga um registro do histórico (identificado pelo momento em que foi registrado)."""
    dados = _ler()
    if aparelho not in dados:
        return
    hist = dados[aparelho].get("historico", [])
    dados[aparelho]["historico"] = [i for i in hist if i.get("registrado_em") != registrado_em]
    _salvar(dados)


def total_gasto(aparelho=None):
    dados = _ler()
    aparelhos = [aparelho] if aparelho else list(dados)
    return sum((i.get("valor") or 0) for a in aparelhos for i in dados.get(a, {}).get("historico", []))


def intervalo(tipo):
    return int(_cfg().get("intervalos_dias", {}).get(tipo, TIPOS[tipo]["intervalo_padrao"]))


def situacao(aparelho, tipo):
    """(nivel, texto) — nivel: 'ok', 'aviso', 'atrasada' ou 'sem_registro'."""
    u = ultima(aparelho, tipo)
    if u is None:
        return "sem_registro", "Sem registro"
    resta = (u + dt.timedelta(days=intervalo(tipo)) - dt.date.today()).days
    if resta < 0:
        return "atrasada", f"Atrasada há {-resta} dia{'s' if resta != -1 else ''}"
    if resta == 0:
        return "aviso", "Vence hoje"
    if resta <= AVISO_DIAS:
        return "aviso", f"Vence em {resta} dia{'s' if resta != 1 else ''}"
    return "ok", f"Em dia · próxima em {resta} dias"


def resumo(aparelho):
    """Situação mais urgente entre os tipos, para a etiqueta do cartão."""
    ordem = {"atrasada": 0, "sem_registro": 1, "aviso": 2, "ok": 3}
    itens = [(tipo, *situacao(aparelho, tipo)) for tipo in TIPOS]
    tipo, nivel, texto = min(itens, key=lambda x: ordem[x[1]])
    return tipo, nivel, texto


def moeda(v):
    if v is None:
        return "—"
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def ler_valor(txt):
    """Converte 'R$ 1.250,50' / '250' / '250,00' em float (ou None se vazio)."""
    t = (txt or "").replace("R$", "").replace(" ", "").strip()
    if not t:
        return None
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    return float(t)


def _digitos(tel):
    """Só os dígitos, sem o 55 do país; celular antigo de 8 dígitos ganha o 9 na frente."""
    d = "".join(c for c in (tel or "") if c.isdigit())
    if d.startswith("55") and len(d) in (12, 13):
        d = d[2:]
    if len(d) == 10 and d[2] in "6789":  # DDD + celular sem o 9
        d = d[:2] + "9" + d[2:]
    return d


def telefone(txt):
    """Formata 11987654321 -> (11) 98765-4321 e 1133334444 -> (11) 3333-4444; senão devolve como veio."""
    d = _digitos(txt)
    if len(d) == 11:
        return f"({d[:2]}) {d[2:7]}-{d[7:]}"
    if len(d) == 10:
        return f"({d[:2]}) {d[2:6]}-{d[6:]}"
    return (txt or "").strip()


def link_whatsapp(tel, comodo=""):
    """Link do WhatsApp com mensagem pronta para agendar a higienização (None se o número for inválido)."""
    from urllib.parse import quote
    d = _digitos(tel)
    if len(d) not in (10, 11):
        return None
    msg = (f"Olá! Tudo bem? Gostaria de agendar uma higienização do ar-condicionado"
           f"{' do ' + comodo.lower() if comodo else ''}. Qual a disponibilidade de vocês?")
    return f"https://wa.me/55{d}?text={quote(msg)}"


def etiqueta(aparelho, filtro_sujo=False):
    """Etiqueta do cartão: (texto, nivel, ícone). nivel: 'ok', 'alerta' ou 'erro'."""
    if filtro_sujo:
        return "Filtro sujo (sensor)", "erro", "filtro"
    tipo, nivel, txt = resumo(aparelho)
    nome = TIPOS[tipo]["nome"]
    icone = "spray" if tipo == "higienizacao" else "filtro"
    if nivel == "ok":
        return "Manutenção em dia", "ok", "escudo"
    if nivel == "aviso":
        return f"{nome}: {txt.lower()}", "alerta", icone
    if nivel == "sem_registro":
        return f"{nome} pendente", "alerta", icone
    return f"{nome} atrasada", "erro", icone


# ---------- formulário de higienização ----------
LIMITE_VALOR = 100_000.0
LIMITE_NOME, LIMITE_OBS = 60, 300


def mascara_data(txt):
    """Só dígitos, com as barras colocadas sozinhas: '08122026' -> '08/12/2026'."""
    d = "".join(c for c in (txt or "") if c.isdigit())[:8]
    partes = [d[:2], d[2:4], d[4:]]
    return "/".join(p for p in partes if p)


def mascara_telefone(txt):
    """Só dígitos, formatado enquanto digita: '12999998888' -> '(12) 99999-8888'."""
    d = "".join(c for c in (txt or "") if c.isdigit())[:11]
    if len(d) <= 2:
        return f"({d}" if d else ""
    meio = 5 if len(d) == 11 else 4
    if len(d) <= 2 + meio:
        return f"({d[:2]}) {d[2:]}"
    return f"({d[:2]}) {d[2:2 + meio]}-{d[2 + meio:]}"


def mascara_valor(txt):
    """Só dígitos e uma vírgula, com no máximo 2 casas: 'R$ 25a0,555' -> '250,55'."""
    limpo = "".join(c for c in (txt or "") if c.isdigit() or c in ",.").replace(".", ",")
    if "," in limpo:
        inteiro, _, centavos = limpo.partition(",")
        return f"{inteiro},{centavos.replace(',', '')[:2]}"
    return limpo


def validar_higienizacao(data, valor="", profissional="", telefone_="", obs="", hoje=None):
    """Confere o formulário. Devolve (dados, erros): dados prontos para registrar() ou erros por campo."""
    hoje = hoje or dt.date.today()
    erros, dados = {}, {}
    try:
        dados["data"] = dt.datetime.strptime((data or "").strip(), "%d/%m/%Y").date()
        if dados["data"] > hoje:
            erros["data"] = "A data não pode ser no futuro"
        elif dados["data"].year < 2000:
            erros["data"] = "Confira o ano"
    except ValueError:
        erros["data"] = "Data inválida — use dd/mm/aaaa"
    try:
        dados["valor"] = ler_valor(valor)
        if dados["valor"] is not None and not 0 < dados["valor"] <= LIMITE_VALOR:
            erros["valor"] = "Valor deve ser maior que zero"
    except ValueError:
        erros["valor"] = "Valor inválido — exemplo: 250,00"
    nome = (profissional or "").strip()
    if nome and not any(c.isalpha() for c in nome):
        erros["profissional"] = "Digite o nome do profissional ou da empresa"
    elif len(nome) > LIMITE_NOME:
        erros["profissional"] = f"Máximo de {LIMITE_NOME} caracteres"
    dados["profissional"] = nome
    tel = (telefone_ or "").strip()
    if tel and len(_digitos(tel)) not in (10, 11):
        erros["telefone"] = "Telefone com DDD: (12) 99999-9999"
    dados["telefone"] = telefone(tel) if tel else ""
    dados["obs"] = (obs or "").strip()
    if len(dados["obs"]) > LIMITE_OBS:
        erros["obs"] = f"Máximo de {LIMITE_OBS} caracteres"
    return (None if erros else dados), erros


def ficha(aparelho, comodo=""):
    """Tudo da manutenção de um ar, pronto para a tela do celular."""
    itens = []
    for tipo, info in TIPOS.items():
        nivel, texto = situacao(aparelho, tipo)
        ult = ultima(aparelho, tipo)
        itens.append({"tipo": tipo, "nome": info["nome"], "nivel": nivel, "texto": texto,
                      "ultima": ult.strftime("%d/%m/%Y") if ult else None, "intervalo": intervalo(tipo)})
    hist = []
    for r in historico(aparelho):
        d = dt.date.fromisoformat(r["data"])
        hist.append({"registrado_em": r.get("registrado_em", ""), "tipo": r["tipo"],
                     "nome": TIPOS.get(r["tipo"], {}).get("nome", r["tipo"]), "data": d.strftime("%d/%m/%Y"),
                     "valor": moeda(r["valor"]) if r.get("valor") else "", "profissional": r.get("profissional", ""),
                     "telefone": r.get("telefone", ""), "obs": r.get("obs", ""),
                     "whatsapp": link_whatsapp(r.get("telefone", ""), comodo) if r.get("telefone") else None})
    total = total_gasto(aparelho)
    ultimo = ultimo_profissional(aparelho) or ultimo_profissional()
    return {"itens": itens, "historico": hist, "total": moeda(total) if total else "",
            "sugestao": {"profissional": ultimo.get("profissional", ""),
                         "telefone": telefone(ultimo.get("telefone", "")) if ultimo.get("telefone") else ""}}
