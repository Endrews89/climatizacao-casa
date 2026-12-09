"""Cartão de um ar na tela do PC. O mesmo cartão serve para qualquer marca."""
import customtkinter as ctk

from app.desktop import tema as t
from app.desktop.componentes import BotaoIcone, Mostrador, botao, etiqueta
from app.dominio import manutencao
from app.dominio.ar import MODOS, nome_icone_comodo
from app.dominio.formatos import graus


class CartaoAr:
    def __init__(self, pai, ar, abrir_manutencao):
        """ar: controlador (app/controle/ar_*.py). abrir_manutencao(cartao): abre a janela de manutenção."""
        self.ar = ar
        self._ligado_pintado = None
        self._filtro_sujo = None
        self.manutencao = ("", "ok", "escudo")   # (texto, nível, ícone) da etiqueta de manutenção
        self.f = ctk.CTkFrame(pai, fg_color=t.CARTAO, corner_radius=16, border_width=1, border_color=t.BORDA_CARTAO)
        self._montar_topo(abrir_manutencao)
        corpo = ctk.CTkFrame(self.f, fg_color="transparent")
        corpo.pack(fill="both", expand=True, padx=16, pady=(8, 16))
        self._montar_temperatura(corpo)
        self._montar_controles(corpo)
        ar.ouvir(lambda _ar: self.pintar())
        self.pintar()

    # ---------- montagem ----------
    def _montar_topo(self, abrir_manutencao):
        ar = self.ar
        topo = ctk.CTkFrame(self.f, fg_color="transparent")
        topo.pack(fill="x", padx=20, pady=(16, 0))
        bloco = ctk.CTkFrame(topo, fg_color="transparent")
        bloco.pack(side="right", padx=(12, 0))
        self.b_power = ctk.CTkButton(bloco, text="", image=t.icone("power", t.CINZA, 24), width=78, height=46,
                                     corner_radius=23, fg_color=t.TILE, hover_color=t.TILE_HOVER, border_width=2,
                                     border_color=t.BORDA, command=ar.alternar)
        self.b_power.pack()
        self.l_power = ctk.CTkLabel(bloco, text="OFF", font=t.F(12, True), text_color=t.APAGADO, height=16)
        self.l_power.pack(pady=(3, 0))

        esq = ctk.CTkFrame(topo, fg_color="transparent")
        esq.pack(side="left", fill="x", expand=True)
        nome = ctk.CTkFrame(esq, fg_color="transparent")
        nome.pack(anchor="w")
        ctk.CTkLabel(nome, text="", image=t.icone(nome_icone_comodo(ar.comodo), t.BRANCO, 28), width=32,
                     height=32).pack(side="left", padx=(0, 10))
        ctk.CTkLabel(nome, text=ar.comodo, font=t.F(22, True), text_color=t.BRANCO, anchor="w",
                     height=26).pack(side="left")

        etiquetas = ctk.CTkFrame(esq, fg_color="transparent")
        etiquetas.pack(anchor="w", pady=(2, 0))
        # selo da marca: nuvem = pela internet (LG ThinQ), Wi-Fi = pela rede de casa (Midea)
        etiqueta(etiquetas, f" {ar.MARCA}", ar.ICONE_MARCA, negrito=True).pack(side="left")
        self.e_aviso = etiqueta(etiquetas)   # só aparece em casos especiais (conectando, erro…)
        self.e_manut = etiqueta(etiquetas, "…", "escudo", t.CINZA, comando=lambda: abrir_manutencao(self))
        self.e_manut.pack(side="left", padx=(8, 0))

    def _montar_temperatura(self, corpo):
        esq = ctk.CTkFrame(corpo, fg_color="transparent")
        esq.pack(side="left", padx=(0, 10))
        self.mostrador = Mostrador(esq)
        botoes = ctk.CTkFrame(esq, fg_color="transparent")
        botoes.pack(pady=(2, 0))
        for texto, direcao in (("−", -1), ("+", 1)):
            botao(botoes, texto, lambda d=direcao: self.ar.mudar_temp(d), width=56, height=56, corner_radius=28,
                  font=t.F(24), text_color=t.BRANCO).pack(side="left", padx=8)

    def _rotulo(self, pai, texto, topo=12):
        ctk.CTkLabel(pai, text=texto, font=t.F(12), text_color=t.APAGADO, anchor="w", height=16).pack(
            fill="x", pady=(topo, 0))
        linha = ctk.CTkFrame(pai, fg_color="transparent")
        linha.pack(fill="x", pady=(4, 0))
        return linha

    def _montar_controles(self, corpo):
        ar = self.ar
        dir_ = ctk.CTkFrame(corpo, fg_color="transparent")
        dir_.pack(side="left", fill="x", expand=True)
        linha = self._rotulo(dir_, "Modo", topo=0)
        self.b_modo = {}
        for o in MODOS:   # todos os modos aparecem; os que o aparelho não tem ficam apagados
            cmd = (lambda c=o.chave: ar.definir_modo(c)) if o.chave in ar.MAPA_MODO else None
            b = BotaoIcone(linha, o.icone, o.rotulo, cmd)
            b.pack(side="left", expand=True, fill="x", padx=3)
            if cmd:
                self.b_modo[o.chave] = b

        linha = self._rotulo(dir_, "Ventilação")
        self.b_vento = {}
        for o in ar.ventos:
            b = botao(linha, o.rotulo, lambda c=o.chave: ar.definir_vento(c), width=10, height=40)
            b.pack(side="left", expand=True, fill="x", padx=3)
            self.b_vento[o.chave] = b

        linha = self._rotulo(dir_, "Extras")
        self.b_extra = {}
        for o in ar.EXTRAS:
            b = botao(linha, f" {o.rotulo}", lambda c=o.chave: ar.alternar_extra(c), width=10, height=40,
                      font=t.F(11), image=t.icone(o.icone, t.CINZA, 16), compound="left")
            b.icone_nome = o.icone
            b.pack(side="left", expand=True, fill="x", padx=2)
            self.b_extra[o.chave] = b

        linha = ctk.CTkFrame(dir_, fg_color="transparent")
        linha.pack(fill="x", pady=(14, 0))
        self.infos = {}
        for o in ar.INFOS:
            quadro = ctk.CTkFrame(linha, fg_color=t.TILE, corner_radius=10, border_width=1, border_color=t.BORDA)
            quadro.pack(side="left", expand=True, fill="x", padx=3)
            topo = ctk.CTkFrame(quadro, fg_color="transparent")
            topo.pack(anchor="w", padx=12, pady=(8, 0))
            ctk.CTkLabel(topo, text="", image=t.icone(o.icone, t.CIANO, 18), height=22).pack(side="left")
            valor = ctk.CTkLabel(topo, text="--", font=t.F(16, True), text_color=t.BRANCO, height=18)
            valor.pack(side="left", padx=(6, 0))
            ctk.CTkLabel(quadro, text=o.rotulo, font=t.F(11), text_color=t.CINZA, height=14).pack(
                anchor="w", padx=12, pady=(0, 8))
            self.infos[o.chave] = (quadro, valor)

    # ---------- pintura ----------
    def pintar(self):
        e = self.ar.estado
        ligado = e.ligado
        fundo = t.CARTAO_ON if ligado else t.CARTAO
        if ligado != self._ligado_pintado:
            self._ligado_pintado = ligado
            self.f.configure(fg_color=fundo, border_color=t.BORDA_CIANO if ligado else t.BORDA_CARTAO)
            if ligado:
                self.b_power.configure(fg_color=t.CIANO_ESC, hover_color=t.CIANO_ESC_HOVER, border_color=t.CIANO,
                                       image=t.icone("power", t.CIANO, 24))
                self.l_power.configure(text="ON", text_color=t.CIANO)
            else:
                self.b_power.configure(fg_color=t.TILE, hover_color=t.TILE_HOVER, border_color=t.BORDA,
                                       image=t.icone("power", t.CINZA, 24))
                self.l_power.configure(text="OFF", text_color=t.APAGADO)
        self.mostrador.desenhar(e.alvo, ligado, e.linha, f"Ambiente {graus(e.ambiente)} °C", fundo)

        # desligado: controles esmaecidos para o ar ligado e o botão power se destacarem
        texto = t.TEXTO if ligado else t.OFF_TXT
        base, borda = (t.TILE, t.BORDA) if ligado else (t.OFF_TILE, t.OFF_BORDA)
        for chave, b in self.b_modo.items():
            b.pintar(ligado and chave == e.modo, apagado=not ligado)
        for chave, b in self.b_vento.items():
            self._pintar_botao(b, ligado and chave == e.vento, base, borda, texto)
        for chave, b in self.b_extra.items():
            self._pintar_botao(b, e.extra_ativo(chave), base, borda, texto, b.icone_nome)
        for chave, (quadro, valor) in self.infos.items():
            quadro.configure(fg_color=base, border_color=borda)
            valor.configure(text=e.infos.get(chave, "--"), text_color=t.BRANCO if ligado else t.OFF_TXT)

        if e.aviso:
            fundo_a, cor_a = t.CORES_NIVEL[e.aviso.nivel]
            self.e_aviso.configure(text=e.aviso.texto, fg_color=fundo_a, text_color=cor_a,
                                   border_color=t.BORDA_ATIVO if e.aviso.nivel == "info" else cor_a)
            if not self.e_aviso.winfo_ismapped():
                self.e_aviso.pack(side="left", padx=(10, 0), before=self.e_manut)
        else:
            self.e_aviso.pack_forget()
        if e.filtro_sujo != self._filtro_sujo:   # a etiqueta de manutenção só muda com o sensor ou um registro novo
            self._filtro_sujo = e.filtro_sujo
            self.atualizar_manutencao()

    @staticmethod
    def _pintar_botao(b, ativo, base, borda, texto, icone_nome=None):
        cor = t.BRANCO if ativo else texto
        extra = {"image": t.icone(icone_nome, cor, 16)} if icone_nome else {}
        b.configure(fg_color=t.CIANO_ESC if ativo else base, hover_color=t.CIANO_ESC_HOVER if ativo else t.TILE_HOVER,
                    border_color=t.BORDA_ATIVO if ativo else borda, text_color=cor, **extra)

    def atualizar_manutencao(self):
        """Relê a situação da manutenção (ao abrir, após registrar algo e uma vez por hora)."""
        self.manutencao = manutencao.etiqueta(self.ar.CHAVE, self.ar.estado.filtro_sujo)
        texto, nivel, ic = self.manutencao
        fundo, cor = t.CORES_NIVEL[nivel]
        self.e_manut.configure(text=f" {texto}", fg_color=fundo, text_color=cor, image=t.icone(ic, cor, 14),
                               border_color=t.BORDA if nivel == "ok" else cor)
