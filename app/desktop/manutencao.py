"""Janela de manutenção (filtro e higienização) e formulário de nova higienização."""
import datetime as dt
import webbrowser

import customtkinter as ctk

from app.config import ICONE
from app.desktop import tema as t
from app.dominio import manutencao
from app.dominio.formatos import MESES


def usar_icone(janela):
    """Põe o ❄ do ArCasa na barra de título (o Windows só aceita depois que a janela aparece)."""
    try:
        janela.iconbitmap(str(ICONE))
    except Exception:
        pass


class JanelaManutencao(ctk.CTkToplevel):
    """Situação de cada tipo de manutenção, histórico e botões para registrar."""

    def __init__(self, root, cartao):
        super().__init__(root)
        self.cartao = cartao
        self.chave, self.comodo = cartao.ar.CHAVE, cartao.ar.comodo
        comodo = self.comodo
        self.title(f"ArCasa · Manutenção · {comodo}")
        self.configure(fg_color=t.FUNDO)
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
        ctk.CTkLabel(cab, text="", image=t.icone("ferramentas", t.CIANO, 20), width=36, height=36, corner_radius=10,
                     fg_color=t.CIANO_ESC).pack(side="left", padx=(0, 10))
        ctk.CTkLabel(cab, text=f"Manutenção · {comodo}", font=t.F(18, True), text_color=t.BRANCO).pack(side="left")
        self.linhas = {}
        for tipo, info in manutencao.TIPOS.items():
            f = ctk.CTkFrame(self, fg_color=t.CARTAO, corner_radius=16, border_width=1, border_color=t.BORDA)
            f.pack(fill="x", padx=16, pady=5)
            ctk.CTkLabel(f, text="", image=t.icone("spray" if tipo == "higienizacao" else "filtro", t.CIANO, 20),
                         width=36, height=36, corner_radius=10, fg_color=t.CIANO_ESC).pack(side="left", padx=(14, 0))
            esq = ctk.CTkFrame(f, fg_color="transparent")
            esq.pack(side="left", padx=12, pady=10, fill="x", expand=True)
            ctk.CTkLabel(esq, text=info['nome'], font=t.F(14, True), text_color=t.BRANCO,
                         anchor="w").pack(anchor="w")
            l_ult = ctk.CTkLabel(esq, text="", font=t.F(12), text_color=t.CINZA, anchor="w")
            l_ult.pack(anchor="w")
            l_sit = ctk.CTkLabel(esq, text="", font=t.F(12, True), anchor="w")
            l_sit.pack(anchor="w")
            if tipo == "higienizacao":
                cmd, txt = self.abrir_formulario, "Registrar"
            else:
                cmd, txt = (lambda t=tipo: self.fiz(t)), "Fiz hoje"
            ctk.CTkButton(f, text=txt, width=100, height=38, corner_radius=10, font=t.F(13, True),
                          fg_color=t.CIANO_ESC, hover_color=t.CIANO_ESC_HOVER, text_color=t.BRANCO, border_width=1,
                          border_color=t.BORDA_CIANO, command=cmd).pack(side="right", padx=14)
            self.linhas[tipo] = (l_ult, l_sit)

        # histórico
        topo_h = ctk.CTkFrame(self, fg_color="transparent")
        topo_h.pack(fill="x", padx=20, pady=(10, 2))
        ctk.CTkLabel(topo_h, text="Histórico", font=t.F(15, True), text_color=t.BRANCO).pack(side="left")
        self.l_total = ctk.CTkLabel(topo_h, text="", font=t.F(12), text_color=t.CINZA)
        self.l_total.pack(side="right")
        self.lista = ctk.CTkScrollableFrame(self, fg_color=t.CARTAO, corner_radius=16, height=200)
        self.lista.pack(fill="both", expand=True, padx=16, pady=(4, 6))

        rodape = ctk.CTkFrame(self, fg_color="transparent")
        rodape.pack(fill="x", padx=16, pady=(0, 12))
        ctk.CTkLabel(rodape, text=f"Filtro a cada {manutencao.intervalo('filtro')} dias · higienização a cada "
                                  f"{manutencao.intervalo('higienizacao')} dias",
                     font=t.F(11), text_color=t.APAGADO).pack(side="left")
        ctk.CTkButton(rodape, text="Fechar", width=90, height=34, corner_radius=10, fg_color=t.TILE,
                      hover_color=t.TILE_HOVER, text_color=t.CINZA, border_width=1, border_color=t.BORDA,
                      command=self.destroy).pack(side="right")
        self.atualizar()

    def _icone(self):
        usar_icone(self)

    def atualizar(self):
        cores = {"ok": t.VERDE, "aviso": t.LARANJA_TXT, "sem_registro": t.LARANJA_TXT, "atrasada": t.VERM_TXT}
        for tipo, (l_ult, l_sit) in self.linhas.items():
            u = manutencao.ultima(self.chave, tipo)
            l_ult.configure(text=f"Última: {u.strftime('%d/%m/%Y')}" if u else "Última: sem registro")
            nivel, txt = manutencao.situacao(self.chave, tipo)
            l_sit.configure(text=txt, text_color=cores[nivel])

        for w in self.lista.winfo_children():
            w.destroy()
        hist = manutencao.historico(self.chave)
        if not hist:
            ctk.CTkLabel(self.lista, text="Nenhum registro ainda.", font=t.F(12), text_color=t.APAGADO).pack(pady=20)
        for item in hist:
            self._linha_historico(item)
        total = manutencao.total_gasto(self.chave)
        self.l_total.configure(text=f"Total gasto: {manutencao.moeda(total)}" if total else "")
        self.cartao.atualizar_manutencao()

    def _linha_historico(self, i):
        info = manutencao.TIPOS[i["tipo"]]
        data = dt.date.fromisoformat(i["data"])
        higi = i["tipo"] == "higienizacao"
        f = ctk.CTkFrame(self.lista, fg_color=t.CARTAO, corner_radius=14, border_width=1,
                         border_color=t.BORDA_CIANO if higi else t.BORDA)
        f.pack(fill="x", pady=4, padx=2)

        # bloco de data (estilo calendário)
        cal = ctk.CTkFrame(f, fg_color=t.CIANO_ESC if higi else t.TILE, corner_radius=10, width=58, height=58,
                           border_width=1, border_color=t.BORDA_CIANO if higi else t.BORDA)
        cal.pack(side="left", padx=(10, 12), pady=10)
        cal.pack_propagate(False)
        ctk.CTkLabel(cal, text=data.strftime("%d"), font=t.F(20, True),
                     text_color=t.BRANCO, height=24).pack(pady=(7, 0))
        ctk.CTkLabel(cal, text=f"{MESES[data.month - 1]}/{data.strftime('%y')}", font=t.F(10),
                     text_color=t.CINZA, height=14).pack()

        # direita: em cima valor + lixeira discreta; embaixo WhatsApp (separados para evitar clique errado)
        dir_ = ctk.CTkFrame(f, fg_color="transparent")
        dir_.pack(side="right", padx=(6, 10), pady=8, fill="y")
        cima = ctk.CTkFrame(dir_, fg_color="transparent")
        cima.pack(anchor="e")
        if i.get("valor") is not None:
            ctk.CTkLabel(cima, text=manutencao.moeda(i["valor"]), font=t.F(15, True), text_color=t.CIANO,
                         height=20).pack(side="left")
        ctk.CTkButton(cima, text="", image=t.icone("lixeira", t.APAGADO, 15), width=26, height=26, corner_radius=8,
                      fg_color="transparent", hover_color=t.VERM_ESC,
                      command=lambda r=i.get("registrado_em"): self.apagar(r)).pack(side="left", padx=(8, 0))
        if manutencao.link_whatsapp(i.get("telefone"), self.comodo):
            ctk.CTkButton(dir_, text=" WhatsApp", image=t.icone("whatsapp", t.VERDE, 14), compound="left", width=100,
                          height=28, corner_radius=8, font=t.F(11, True), fg_color=t.VERDE_ESC, hover_color="#14452f",
                          text_color=t.VERDE, border_width=1, border_color="#1d5a3c",
                          command=lambda t=i.get("telefone"): self.whatsapp(t)).pack(side="bottom", anchor="e")

        # meio: tipo, profissional, observação
        meio = ctk.CTkFrame(f, fg_color="transparent")
        meio.pack(side="left", fill="both", expand=True, pady=8)
        ctk.CTkLabel(meio, text=f" {info['nome']}", image=t.icone("spray" if higi else "filtro", t.CIANO, 16),
                     compound="left", font=t.F(14, True), text_color=t.BRANCO, anchor="w", height=20).pack(anchor="w")
        quem = i.get("profissional") or ""
        tel = manutencao.telefone(i.get("telefone"))
        if quem or tel:
            ctk.CTkLabel(meio, text="   ·   ".join(x for x in (quem, tel) if x), font=t.F(12),
                         text_color=t.CINZA, anchor="w", height=18).pack(anchor="w", pady=(2, 0))
        if i.get("obs"):
            ctk.CTkLabel(meio, text=i["obs"], font=t.F(11), text_color=t.APAGADO, anchor="w", height=16,
                         wraplength=260, justify="left").pack(anchor="w", pady=(1, 0))

    def whatsapp(self, telefone):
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
    """Formulário da higienização: data, valor, profissional, telefone e observação.

    Máscaras enquanto digita (data, valor, telefone) e erro embaixo de cada campo.
    As regras ficam em app/dominio/manutencao.py (validar_higienizacao), com testes.
    """
    CAMPOS = (
        # chave, rótulo, dica, máscara
        ("data", "Data", "dd/mm/aaaa", manutencao.mascara_data),
        ("valor", "Valor (R$)", "250,00", manutencao.mascara_valor),
        ("profissional", "Profissional / empresa", "Nome", None),
        ("telefone", "Telefone", "(12) 99999-9999", manutencao.mascara_telefone),
        ("obs", "Observação", "Opcional", None),
    )

    def __init__(self, janela, chave, comodo):
        super().__init__(janela)
        self.janela, self.chave = janela, chave
        self.title(f"ArCasa · Nova higienização · {comodo}")
        self.configure(fg_color=t.FUNDO)
        self.attributes("-topmost", True)
        self.resizable(False, False)
        self.geometry(f"440x660+{janela.winfo_rootx() + 70}+{janela.winfo_rooty() + 10}")
        self.grab_set()
        self.after(250, lambda: usar_icone(self))

        cab = ctk.CTkFrame(self, fg_color="transparent")
        cab.pack(anchor="w", padx=20, pady=(16, 8))
        ctk.CTkLabel(cab, text="", image=t.icone("spray", t.CIANO, 20), width=36, height=36, corner_radius=10,
                     fg_color=t.CIANO_ESC).pack(side="left", padx=(0, 10))
        ctk.CTkLabel(cab, text=f"Nova higienização · {comodo}", font=t.F(16, True),
                     text_color=t.BRANCO).pack(side="left")

        ultimo = manutencao.ultimo_profissional(chave) or manutencao.ultimo_profissional()
        iniciais = {"data": dt.date.today().strftime("%d/%m/%Y"), "profissional": ultimo.get("profissional", ""),
                    "telefone": manutencao.telefone(ultimo.get("telefone", ""))}
        self.campos, self.erros = {}, {}
        for chave_c, rotulo, dica, mascara in self.CAMPOS:
            ctk.CTkLabel(self, text=rotulo, font=t.F(12), text_color=t.CINZA, anchor="w", height=16).pack(
                fill="x", padx=20)
            if chave_c == "obs":  # observação: caixa de 3 linhas
                e = ctk.CTkTextbox(self, height=64, corner_radius=10, font=t.F(13), fg_color=t.CAMPO,
                                   border_color=t.BORDA, border_width=1, text_color=t.BRANCO)
            else:
                e = ctk.CTkEntry(self, height=36, corner_radius=10, font=t.F(13), placeholder_text=dica,
                                 fg_color=t.CAMPO, border_color=t.BORDA, text_color=t.BRANCO)
                if iniciais.get(chave_c):
                    e.insert(0, iniciais[chave_c])
                if mascara:
                    e.bind("<KeyRelease>", lambda _e, w=e, m=mascara: self._aplicar_mascara(w, m))
            e.pack(fill="x", padx=20, pady=(2, 0))
            erro = ctk.CTkLabel(self, text="", font=t.F(11), text_color=t.VERM_TXT, anchor="w", height=16)
            erro.pack(fill="x", padx=22, pady=(0, 4))
            e.bind("<FocusIn>", lambda _e, c=chave_c: self._foco(c, True))
            e.bind("<FocusOut>", lambda _e, c=chave_c: self._foco(c, False))
            e.bind("<Key>", lambda _e, c=chave_c: self._limpar_erro(c), add="+")
            self.campos[chave_c], self.erros[chave_c] = e, erro

        bt = ctk.CTkFrame(self, fg_color="transparent")
        bt.pack(fill="x", padx=20, pady=(2, 16), side="bottom")
        ctk.CTkButton(bt, text="Salvar", width=120, height=38, corner_radius=10, font=t.F(13, True),
                      fg_color=t.CIANO, hover_color=t.CIANO_HOVER, text_color="#06202e",
                      command=self.salvar).pack(side="right")
        ctk.CTkButton(bt, text="Cancelar", width=110, height=38, corner_radius=10, fg_color=t.TILE,
                      hover_color=t.TILE_HOVER, text_color=t.CINZA, border_width=1, border_color=t.BORDA,
                      command=self.destroy).pack(side="right", padx=(0, 10))

    @staticmethod
    def _aplicar_mascara(campo, mascara):
        atual = campo.get()
        novo = mascara(atual)
        if novo != atual:
            campo.delete(0, "end")
            campo.insert(0, novo)

    def _foco(self, chave, dentro):
        if self.erros[chave].cget("text"):
            return  # com erro, a borda continua vermelha
        self.campos[chave].configure(border_color=t.CIANO if dentro else t.BORDA)

    def _limpar_erro(self, chave):
        if self.erros[chave].cget("text"):
            self.erros[chave].configure(text="")
            self.campos[chave].configure(border_color=t.CIANO)

    def _texto(self, chave):
        e = self.campos[chave]
        return (e.get("1.0", "end") if isinstance(e, ctk.CTkTextbox) else e.get()).strip()

    def salvar(self):
        dados, erros = manutencao.validar_higienizacao(*(self._texto(c) for c, *_ in self.CAMPOS))
        for chave, e in self.campos.items():
            msg = erros.get(chave, "")
            self.erros[chave].configure(text=msg)
            e.configure(border_color=t.VERM_TXT if msg else t.BORDA)
        if erros:
            return
        manutencao.registrar(self.chave, "higienizacao", dados["data"], dados["valor"], dados["profissional"],
                             dados["telefone"], dados["obs"])
        self.janela.atualizar()
        self.destroy()
