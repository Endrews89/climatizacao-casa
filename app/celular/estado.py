"""Monta o estado que o celular (página e widget do Android) lê em /api/estado.

O formato é um contrato com o app Android já instalado nos celulares: não renomeie campos.
"""

# cores das etiquetas (o widget do Android só usa o texto; a página escolhe a cor pelo texto)
CORES_AVISO = {"info": ["#275a73", "#ffffff"], "alerta": ["#3a3220", "#fbbf24"], "erro": ["#3a1f26", "#f87171"]}
CORES_MANUT = {"ok": ["#273d51", "#94a3b8"], "alerta": CORES_AVISO["alerta"], "erro": CORES_AVISO["erro"]}


def ar_para_celular(i, ar, etiqueta_manutencao):
    """Um ar no formato do celular. etiqueta_manutencao = (texto, nivel, ícone)."""
    e = ar.estado
    aviso = [e.aviso.texto, *CORES_AVISO[e.aviso.nivel]] if e.aviso else ["", "", ""]
    texto_m, nivel_m, _ = etiqueta_manutencao
    return {
        "i": i, "chave": ar.CHAVE, "comodo": ar.comodo, "icone": ar.icone_comodo, "marca": ar.MARCA,
        "ligado": e.ligado, "alvo": e.alvo, "ambiente": e.ambiente, "linha": e.linha,
        "modo": e.modo, "vento": e.vento, "pill": aviso, "manut": [texto_m, *CORES_MANUT[nivel_m]],
        "modos": [[o.chave, o.icone, o.rotulo] for o in ar.modos],
        "ventos": [[o.chave, o.rotulo] for o in ar.ventos],
        "extras": [[o.chave, o.icone, o.rotulo, e.extra_ativo(o.chave)] for o in ar.EXTRAS],
        "infos": [[o.icone, o.rotulo, e.infos.get(o.chave, "--")] for o in ar.INFOS],
    }


def montar_estado(titulo, versao, casa, clima, etiquetas_manutencao):
    """Estado completo da casa. A hora é colocada pelo servidor a cada pedido."""
    titulo_sync, _ = casa.texto_sync
    return {
        "titulo": titulo,
        "clima": clima.previsao.para_celular() if clima and clima.previsao else None,
        "timer": casa.texto_timer,
        "timer_ativo": casa.timer_ativo,
        "versao": versao,
        "sync": titulo_sync,
        "ares": [ar_para_celular(i, ar, etiquetas_manutencao[i]) for i, ar in enumerate(casa.ares)],
    }
