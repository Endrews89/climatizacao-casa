"""A casa inteira: os ares juntos, o timer geral, o sincronizar e os comandos vindos de fora.

É aqui que chegam os pedidos do celular, do widget do Android e do ícone da bandeja,
todos no mesmo formato: {"acao": "ligar", "i": 0, "valor": true}.
"""
import datetime as dt

from app.dominio.formatos import resumo_ligados

ATUALIZAR_MS = 15_000                       # pergunta o estado dos ares a cada 15 s
PRIMEIRAS_ATUALIZACOES_MS = (5_000, 15_000, 45_000)  # logo ao abrir, até todos responderem
MENSAGEM_SYNC_MS = 3_000


class Casa:
    TIMERS_MIN = (0, 30, 60, 120, 240)   # opções do timer geral, em minutos

    def __init__(self, ares, agenda, relogio=dt.datetime.now):
        self.ares = list(ares)
        self.agenda = agenda
        self.relogio = relogio
        self.ultimo = None          # último ar em que o usuário mexeu (origem do sincronizar)
        self.fim_timer = None
        self.idx_timer = 0
        self._mensagem_sync = None  # "Escritório copiado para o outro ar" por alguns segundos
        self._texto_timer = self.texto_timer
        self._ouvintes = []
        for ar in self.ares:
            ar.ouvir(lambda _ar: self._notificar())
            ar.ao_comando(self._marcar_ultimo)

    # ---------- avisos ----------
    def ouvir(self, fn):
        """fn() é chamada quando algo da casa muda (algum ar, timer, sincronizar)."""
        self._ouvintes.append(fn)

    def _notificar(self):
        for fn in list(self._ouvintes):
            fn()

    # ---------- ciclo ----------
    def iniciar(self):
        self.atualizar_ares()
        for atraso in PRIMEIRAS_ATUALIZACOES_MS:
            self.agenda.depois(atraso, self.atualizar_ares)
        self.agenda.depois(ATUALIZAR_MS, self._ciclo)
        self.agenda.depois(1000, self._relogio)

    def _ciclo(self):
        self.atualizar_ares()
        self.agenda.depois(ATUALIZAR_MS, self._ciclo)

    def _relogio(self):
        self.conferir_timer()
        self.agenda.depois(1000, self._relogio)

    def atualizar_ares(self):
        for ar in self.ares:
            ar.atualizar()

    def fechar(self):
        for ar in self.ares:
            ar.fechar()

    # ---------- resumo ----------
    @property
    def ligados(self):
        return sum(1 for ar in self.ares if ar.estado.ligado)

    @property
    def resumo(self):
        return resumo_ligados(self.ligados, len(self.ares))

    def temperaturas_dentro(self):
        return [ar.estado.ambiente for ar in self.ares]

    # ---------- ligar / desligar os dois ----------
    def ligar_todos(self):
        for ar in self.ares:
            ar.ligar(True)

    def desligar_todos(self):
        for ar in self.ares:
            ar.ligar(False)

    # ---------- sincronizar ----------
    def _marcar_ultimo(self, ar):
        self.ultimo = ar

    def origem_sync(self):
        """O último ar que você mexeu; senão o que estiver ligado; senão o primeiro."""
        if self.ultimo in self.ares:
            return self.ultimo
        return next((ar for ar in self.ares if ar.estado.ligado), self.ares[0] if self.ares else None)

    @property
    def pode_sincronizar(self):
        return len(self.ares) > 1

    @property
    def texto_sync(self):
        """(título, legenda) do botão. Ex.: ('Sincronizar Sala com Escritório', 'copia modo…')."""
        if self._mensagem_sync:
            return self._mensagem_sync, ""
        origem = self.origem_sync()
        if not origem or not self.pode_sincronizar:
            return "Sincronizar os dois", ""
        destino = next(ar for ar in self.ares if ar is not origem)
        return f"Sincronizar {destino.comodo} com {origem.comodo}", "copia modo, temperatura e ventilação"

    def sincronizar(self):
        """Copia o estado do ar de origem para os outros."""
        origem = self.origem_sync()
        if not origem or not self.pode_sincronizar:
            return
        for ar in self.ares:
            if ar is not origem:
                ar.copiar_de(origem.estado)
        self.ultimo = origem   # copiar_de marca o destino como "último"; a origem continua sendo a mesma
        self._mensagem_sync = f"{origem.comodo} copiado para o outro ar"
        self._notificar()
        self.agenda.depois(MENSAGEM_SYNC_MS, self._limpar_mensagem_sync)

    def _limpar_mensagem_sync(self):
        self._mensagem_sync = None
        self._notificar()

    # ---------- timer geral ----------
    @property
    def timer_ativo(self):
        return self.fim_timer is not None

    @property
    def texto_timer(self):
        if not self.fim_timer:
            return "Timer geral: desligado"
        minutos = max(0, int((self.fim_timer - self.relogio()).total_seconds() // 60))
        return f"Desliga os dois em {minutos // 60}h{minutos % 60:02d}"

    def ciclar_timer(self):
        """Cada toque passa para a próxima opção: 30 min, 1 h, 2 h, 4 h, desligado."""
        self.idx_timer = (self.idx_timer + 1) % len(self.TIMERS_MIN)
        minutos = self.TIMERS_MIN[self.idx_timer]
        self.fim_timer = self.relogio() + dt.timedelta(minutes=minutos) if minutos else None
        self._texto_timer = self.texto_timer
        self._notificar()

    def conferir_timer(self):
        """Chamado a cada segundo: desliga os dois quando o tempo acaba."""
        if self.fim_timer and self.relogio() >= self.fim_timer:
            self.fim_timer, self.idx_timer = None, 0
            self.desligar_todos()
        texto = self.texto_timer
        if texto != self._texto_timer:   # só avisa as telas quando o texto muda (1x por minuto)
            self._texto_timer = texto
            self._notificar()

    # ---------- comandos vindos de fora (celular, widget, bandeja) ----------
    def executar(self, cmd):
        """Executa um comando {"acao": ..., "i": ..., "valor": ...}. Devolve True se reconheceu."""
        if not isinstance(cmd, dict):
            return False
        acao, valor = cmd.get("acao"), cmd.get("valor")
        gerais = {"desligar_todos": self.desligar_todos, "ligar_todos": self.ligar_todos,
                  "timer": self.ciclar_timer, "igualar": self.sincronizar, "atualizar": self.atualizar_ares}
        if acao in gerais:
            gerais[acao]()
            return True
        i = cmd.get("i")
        if isinstance(i, bool) or not isinstance(i, int) or not 0 <= i < len(self.ares):
            return False
        ar = self.ares[i]
        if acao == "ligar":
            ar.ligar(bool(valor))
        elif acao == "alternar":
            ar.alternar()
        elif acao == "temp" and valor in (-1, 1) and not isinstance(valor, bool):
            ar.mudar_temp(valor)
        elif acao == "temp_alvo" and isinstance(valor, (int, float)) and not isinstance(valor, bool):
            ar.definir_temp(float(valor))
        elif acao == "modo" and valor in ar.MAPA_MODO:
            ar.definir_modo(valor)
        elif acao == "vento" and valor in ar.MAPA_VENTO:
            ar.definir_vento(valor)
        elif acao == "extra" and ar.tem_extra(valor):
            ar.alternar_extra(valor)
        else:
            return False
        return True
