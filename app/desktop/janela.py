"""A janela do painel: junta o clima, os cartões dos ares e as barras, e cuida da janela em si."""
import json
import logging
import os
import sys
import tkinter as tk

import customtkinter as ctk

from app.celular.estado import montar_estado
from app.config import ICONE, INSTALADO, PASTA_DADOS
from app.desktop import tema as t
from app.desktop.atualizacao import AtualizacaoPainel
from app.desktop.bandeja import Bandeja
from app.desktop.barras import Cabecalho, Rodape
from app.desktop.cartao_ar import CartaoAr
from app.desktop.componentes import Carregando
from app.desktop.contas import JanelaContas
from app.desktop.manutencao import JanelaManutencao
from app.desktop.painel_clima import PainelClima
from app.desktop.processo import VigiaCodigo, abrir_nova_copia
from app.versao import VERSAO

ARQ_JANELA = PASTA_DADOS / "painel_janela.json"
MIN_LARG, MIN_ALT = 1200, 780
RELEITURA_MANUTENCAO_MS = 60 * 60 * 1000   # a situação da manutenção muda com a data: relê de hora em hora
ATUALIZAR_CELULAR_MS = 2000                # contador de celulares conectados


class Painel:
    def __init__(self, root, agenda, casa, clima, celular, titulo, tela, trava, repositorio):
        self.root, self.agenda, self.casa, self.clima, self.celular = root, agenda, casa, clima, celular
        self.titulo, self.tela, self.trava = titulo, tela, trava
        self.janela_contas = None
        self._avisou_bandeja = False
        self._celular_sujo = True

        self._preparar_janela()
        self.cab = Cabecalho(root, titulo, [("fechar", self.fechar), ("menos", self.minimizar),
                                            ("refresh", self.botao_atualizar), ("maximizar", self.voltar_tablet)],
                             abrir_celular=self.abrir_contas)
        self.cab.arrastavel(self._ini_arraste, self._arrastar, self._salvar_janela, self.voltar_tablet)
        self.cab.l_versao.bind("<Button-1>", lambda e: self._clique_versao())

        area = ctk.CTkFrame(root, fg_color="transparent")
        self.cartoes = [CartaoAr(area, ar, self._abrir_manutencao) for ar in casa.ares]
        for i, c in enumerate(self.cartoes):
            area.grid_columnconfigure(i, weight=1, uniform="cartoes")
            c.f.grid(row=0, column=i, sticky="nsew", padx=8)
        area.grid_rowconfigure(0, weight=1)
        self.painel_clima = PainelClima(root, clima, casa)
        self.painel_clima.f.pack(fill="x", padx=16, pady=(0, 12))
        area.pack(fill="both", expand=True, padx=8)
        Rodape(root, casa)
        self._alca_redimensionar()

        # ícone perto do relógio do Windows: o ✕ esconde o painel e ele continua rodando ali
        self.atualizacao = AtualizacaoPainel(agenda, repositorio, self._avisar, self._mostrar_versao, self.sair)
        self.bandeja = Bandeja(titulo, ICONE, casa, lambda acao: agenda.na_tela(lambda: self._acao_bandeja(acao)),
                               versao_nova=lambda: self.atualizacao.versao_nova, instalado=INSTALADO)
        self._mostrar_versao(recem_atualizado="--esperar" in sys.argv)
        if INSTALADO:
            self.atualizacao.iniciar()
        else:   # em desenvolvimento: reinicia sozinho quando o código muda
            VigiaCodigo(agenda, self._codigo_mudou)

        casa.ouvir(self._casa_mudou)
        clima.ouvir(self._casa_mudou)
        if celular:
            celular.ao_comando = lambda cmd: agenda.na_tela(lambda: casa.executar(cmd))
            celular.ao_cadastro = lambda nome: agenda.na_tela(lambda: self._novo_cadastro(nome))
            celular.ao_mudar_contas = lambda: agenda.na_tela(self._contas_mudaram)
            celular.ao_mudar_manutencao = lambda: agenda.na_tela(self._manutencao_mudou)
            celular.iniciar()
            self._ciclo_celular()
        trava.ouvir(lambda: agenda.na_tela(self.trazer_para_frente))

        self._relogio()
        self.agenda.depois(RELEITURA_MANUTENCAO_MS, self._reler_manutencao)
        root.after(50, self._mostrar_na_barra)
        root.bind("<Escape>", lambda e: self.fechar())
        casa.iniciar()
        clima.iniciar()
        self._casa_mudou()

    # ---------- montagem da janela ----------
    def _preparar_janela(self):
        root = self.root
        x, y, w, h = self.tela
        root.overrideredirect(True)
        try:  # abre no último tamanho/posição usados; senão, ocupa a tela do tablet
            g = json.loads(ARQ_JANELA.read_text())
            root.geometry(f"{g['w']}x{g['h']}+{g['x']}+{g['y']}")
        except Exception:
            root.geometry(f"{w}x{h}+{x}+{y}")
        root.configure(fg_color=t.FUNDO)
        self._fundo = tk.Canvas(root, bg=t.FUNDO, highlightthickness=0)
        self._fundo.place(x=0, y=0, relwidth=1, relheight=1)
        self._tam_fundo = None
        self._fundo.bind("<Configure>", lambda e: self._desenhar_fundo(e.width, e.height))

    def _desenhar_fundo(self, w, h):
        """Linhas de circuito suaves no fundo (só redesenha se o tamanho mudou)."""
        if (w, h) == self._tam_fundo:
            return
        self._tam_fundo = (w, h)
        cv = self._fundo
        cv.delete("all")
        passo = 220
        for ox in range(0, w + passo, passo):
            for oy in range(0, h + passo, passo):
                for linha in ((0, 40, 60, 40, 80, 60, 140, 60), (220, 120, 170, 120, 150, 100, 90, 100),
                              (40, 220, 40, 170, 60, 150, 60, 110), (180, 0, 180, 50, 160, 70, 160, 100)):
                    cv.create_line(*[v + (ox if i % 2 == 0 else oy) for i, v in enumerate(linha)],
                                   fill=t.CIRCUITO, width=1)
                for cx, cy in ((140, 60), (90, 100), (60, 110), (160, 100)):
                    cv.create_oval(ox + cx - 3, oy + cy - 3, ox + cx + 3, oy + cy + 3, outline=t.CIRCUITO_PONTO)
        tk.Misc.lower(cv)   # Canvas.lower() mexe nos desenhos; este manda o fundo para trás das telas

    def _alca_redimensionar(self):
        """Alça no canto inferior direito (a janela não tem a borda do Windows)."""
        alca = ctk.CTkLabel(self.root, text="◢", font=t.F(16), text_color=t.APAGADO, cursor="bottom_right_corner",
                            fg_color="transparent", width=18, height=18)
        alca.place(relx=1.0, rely=1.0, anchor="se", x=-2, y=-2)
        alca.bind("<ButtonPress-1>", self._ini_redim)
        alca.bind("<B1-Motion>", self._redim)
        alca.bind("<ButtonRelease-1>", lambda e: self._salvar_janela())

    # ---------- reação às mudanças ----------
    def _casa_mudou(self):
        self.cab.mostrar(self.cab.l_resumo, self.casa.resumo)
        self.bandeja.atualizar()
        self._celular_sujo = True
        if self.celular:
            self._publicar_celular()

    def _relogio(self):
        self.cab.relogio()
        self.agenda.depois(1000, self._relogio)

    def _reler_manutencao(self):
        for c in self.cartoes:
            c.atualizar_manutencao()
        self._casa_mudou()
        self.agenda.depois(RELEITURA_MANUTENCAO_MS, self._reler_manutencao)

    def _abrir_manutencao(self, cartao):
        JanelaManutencao(self.root, cartao)

    def botao_atualizar(self):
        """Botão ⟳ do topo: floco girando por 2,5 s enquanto pede o estado novo."""
        if getattr(self, "_carregando", None) and self._carregando.aberto:
            return
        self._carregando = Carregando(self.root)
        self.atualizar_tudo()

    def atualizar_tudo(self):
        self.casa.atualizar_ares()
        self.clima.atualizar()

    # ---------- celular ----------
    def _publicar_celular(self):
        """Monta o estado que o celular lê. Só roda quando algo mudou."""
        if not self._celular_sujo:
            return
        self._celular_sujo = False
        try:
            self.celular.estado = montar_estado(self.titulo, VERSAO, self.casa, self.clima,
                                                [c.manutencao for c in self.cartoes])
        except Exception:
            logging.exception("Celular: falha ao publicar estado")

    def _ciclo_celular(self):
        contas = self.celular.contas
        pendentes = len(contas.pendentes()) if contas else 0
        self.cab.indicar_celular(self.celular.conectados(), pendentes)
        self.agenda.depois(ATUALIZAR_CELULAR_MS, self._ciclo_celular)

    def abrir_contas(self):
        """Clique no "Celular" do topo: endereço, cadastros para aprovar e contas."""
        if not self.celular or not self.celular.contas:
            return
        if self.janela_contas and self.janela_contas.winfo_exists():
            self.janela_contas.atualizar()
            self.janela_contas.lift()
            return
        self.janela_contas = JanelaContas(self.root, self.celular.contas, self.celular.endereco)

    def _manutencao_mudou(self):
        """Alguém registrou manutenção pelo celular: atualiza as etiquetas e o estado do celular."""
        for c in self.cartoes:
            c.atualizar_manutencao()
        self._casa_mudou()

    def _contas_mudaram(self):
        if self.janela_contas and self.janela_contas.winfo_exists():
            self.janela_contas.atualizar()

    def _novo_cadastro(self, nome):
        self.bandeja.avisar(f"Novo cadastro no celular: {nome}. Abra o painel para aprovar.")
        self.trazer_para_frente()
        self.abrir_contas()

    # ---------- bandeja ----------
    def _acao_bandeja(self, acao):
        nome = acao[0]
        if nome == "abrir":
            self.trazer_para_frente()
        elif nome == "alternar":
            self.casa.executar({"acao": "alternar", "i": acao[1]})
        elif nome in ("ligar_todos", "desligar_todos"):
            self.casa.executar({"acao": nome})
        elif nome == "procurar_atualizacao":
            self.atualizacao.procurar(avisar_se_nada=True)
        elif nome == "instalar_atualizacao":
            self.atualizacao.instalar()
        elif nome == "sair":
            self.sair()

    def _avisar(self, texto):
        self.bandeja.avisar(texto)

    # ---------- versão ----------
    def _mostrar_versao(self, recem_atualizado=False):
        nova = self.atualizacao.versao_nova
        if nova:
            texto, cor = f"⬆ Nova versão {nova} disponível — clique para atualizar", t.BRANCO
        elif recem_atualizado:
            texto, cor = f"✓ Atualizado agora · versão {VERSAO}", t.VERDE
            self.agenda.depois(15000, self._mostrar_versao)   # depois de 15 s volta ao texto normal
        elif INSTALADO:
            texto, cor = f"Versão {VERSAO} · clique para procurar atualização", t.APAGADO
        else:
            texto, cor = f"Versão {VERSAO} · atualiza sozinho", t.APAGADO
        self.cab.mostrar(self.cab.l_versao, texto, cor)
        self.bandeja.atualizar()

    def _clique_versao(self):
        if self.atualizacao.versao_nova:
            self.atualizacao.instalar()
        elif INSTALADO:
            self.cab.mostrar(self.cab.l_versao, "Procurando atualização…", t.CINZA)
            self.atualizacao.procurar(avisar_se_nada=True)
            self.agenda.depois(5000, self._mostrar_versao)

    def _codigo_mudou(self):
        self.cab.mostrar(self.cab.l_resumo, "⟳ Atualizando para a versão nova…", t.BRANCO)
        self.agenda.depois(2000, self.reiniciar)   # espera terminar de copiar todos os arquivos

    # ---------- janela ----------
    def _ini_arraste(self, e):
        self._dx, self._dy = e.x_root - self.root.winfo_x(), e.y_root - self.root.winfo_y()

    def _arrastar(self, e):
        self.root.geometry(f"+{e.x_root - self._dx}+{e.y_root - self._dy}")

    def _ini_redim(self, e):
        self._rx, self._ry = e.x_root, e.y_root
        self._rw, self._rh = self.root.winfo_width(), self.root.winfo_height()

    def _redim(self, e):
        w = max(MIN_LARG, self._rw + e.x_root - self._rx)
        h = max(MIN_ALT, self._rh + e.y_root - self._ry)
        self.root.geometry(f"{w}x{h}")

    def _salvar_janela(self):
        try:
            ARQ_JANELA.write_text(json.dumps({"x": self.root.winfo_x(), "y": self.root.winfo_y(),
                                              "w": self.root.winfo_width(), "h": self.root.winfo_height()}))
        except Exception:
            pass

    def minimizar(self):
        # No Windows minimiza direto pela janela (sem mexer na borda): o ícone continua na barra de tarefas
        try:
            import ctypes
            u32 = ctypes.windll.user32
            u32.ShowWindow(u32.GetParent(self.root.winfo_id()), 6)  # SW_MINIMIZE
            return
        except Exception:
            pass
        self.root.overrideredirect(False)
        self.root.iconify()
        self.root.bind("<Map>", self._ao_restaurar)

    def _ao_restaurar(self, _e=None):
        if self.root.state() == "normal":
            self.root.unbind("<Map>")
            self.root.after(10, lambda: self.root.overrideredirect(True))

    def _mostrar_na_barra(self):
        """Janela sem borda normalmente não aparece na barra de tarefas do Windows; isto força a aparecer."""
        try:
            import ctypes
            self.root.update_idletasks()
            gwl_exstyle, ws_ex_appwindow, ws_ex_toolwindow = -20, 0x00040000, 0x00000080
            u32 = ctypes.windll.user32
            hwnd = u32.GetParent(self.root.winfo_id())
            estilo = u32.GetWindowLongW(hwnd, gwl_exstyle)
            novo = (estilo & ~ws_ex_toolwindow) | ws_ex_appwindow
            if novo != estilo:
                u32.SetWindowLongW(hwnd, gwl_exstyle, novo)
                self.root.withdraw()
                self.root.after(10, self.root.deiconify)
        except Exception:
            pass  # fora do Windows não precisa

    def trazer_para_frente(self):
        if self.root.state() in ("iconic", "withdrawn"):
            self.root.deiconify()
            self.root.after(50, self._mostrar_na_barra)
        self.root.lift()
        self.root.attributes("-topmost", True)
        self.root.after(300, lambda: self.root.attributes("-topmost", False))
        self.root.focus_force()

    def voltar_tablet(self):
        """Encaixa de novo na tela do tablet, ocupando tudo."""
        x, y, w, h = self.tela
        self.root.geometry(f"{w}x{h}+{x}+{y}")
        self.root.after(200, self._salvar_janela)

    def fechar(self):
        """✕: com o ícone na bandeja, só esconde a janela (o celular continua funcionando)."""
        if not self.bandeja.ativa:
            return self.sair()
        self._salvar_janela()
        self.root.withdraw()
        if not self._avisou_bandeja:
            self._avisou_bandeja = True
            self.bandeja.avisar("O painel continua rodando aqui, perto do relógio. "
                                "Clique duas vezes no ícone para abrir.")

    def sair(self):
        """Fecha de vez: encerra a conexão com o Midea, tira o ícone e sai."""
        self._salvar_janela()
        self.casa.fechar()
        self.bandeja.parar()
        self.root.destroy()
        os._exit(0)

    def reiniciar(self):
        """Fecha a conexão com o Midea, abre uma cópia nova do painel e encerra esta."""
        self.bandeja.parar()
        self.casa.fechar()
        if not abrir_nova_copia():
            self.cab.mostrar(self.cab.l_resumo, "Não consegui reiniciar — feche e abra o painel", t.VERM_TXT)
            return
        self.root.destroy()
        os._exit(0)
