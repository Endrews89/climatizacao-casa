"""Formatação de números, datas e textos no padrão brasileiro (usado pelo PC e pelo celular)."""

DIAS = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


def graus(valor):
    """22.5 -> '22,5' · 23.0 -> '23' · None -> '--'."""
    if valor is None:
        return "--"
    return f"{float(valor):.1f}".rstrip("0").rstrip(".").replace(".", ",")


def plural(n, singular, plural_=None):
    """plural(1, 'ligado') -> 'ligado' · plural(2, 'ligado') -> 'ligados'."""
    return singular if n == 1 else (plural_ or singular + "s")


def resumo_ligados(ligados, total):
    """'1 de 2 ligado' / '0 de 2 ligados'."""
    return f"{ligados} de {total} {plural(ligados, 'ligado')}"
