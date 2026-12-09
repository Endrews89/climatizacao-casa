"""Atualização da versão instalada (.exe): procura no GitHub, baixa e instala por cima."""
import logging
import subprocess
import threading

from app.servicos import atualizador

CONFERIR_A_CADA_MS = 3 * 60 * 60 * 1000   # 3 horas
PRIMEIRA_CONFERENCIA_MS = 20_000


class AtualizacaoPainel:
    def __init__(self, agenda, repositorio, avisar, ao_encontrar, sair):
        """avisar(texto): balão da bandeja. ao_encontrar(): versão nova achada. sair(): fecha o painel."""
        self.agenda, self.repositorio = agenda, repositorio
        self.avisar, self.ao_encontrar, self.sair = avisar, ao_encontrar, sair
        self.versao_nova = None

    def iniciar(self):
        self.agenda.depois(PRIMEIRA_CONFERENCIA_MS, self._ciclo)

    def _ciclo(self):
        self.procurar()
        self.agenda.depois(CONFERIR_A_CADA_MS, self._ciclo)

    def procurar(self, avisar_se_nada=False):
        def conferir():
            try:
                nova = atualizador.versao_nova(self.repositorio)
            except Exception as e:
                logging.warning("Atualização: %s", e)
                if avisar_se_nada:
                    self.agenda.na_tela(lambda: self.avisar("Não consegui procurar atualização agora."))
                return
            if nova:
                self.agenda.na_tela(lambda: self._encontrou(nova))
            elif avisar_se_nada:
                atual = atualizador.versao_instalada()
                self.agenda.na_tela(lambda: self.avisar(f"Você já está na versão mais nova ({atual})."))
        threading.Thread(target=conferir, daemon=True).start()

    def _encontrou(self, nova):
        self.versao_nova = nova
        self.avisar(f"Atualização disponível: versão {nova}. Clique com o botão direito no ❄ e escolha Atualizar.")
        self.ao_encontrar()

    def instalar(self):
        """Baixa o instalador novo e roda em modo silencioso (ele reabre o painel no fim)."""
        self.avisar("Baixando a atualização… o painel vai fechar e abrir de novo sozinho.")

        def baixar():
            try:
                instalador = atualizador.baixar_instalador(self.repositorio)
            except Exception as e:
                logging.warning("Atualização: %s", e)
                self.agenda.na_tela(lambda: self.avisar("Não consegui baixar a atualização. Tente mais tarde."))
                return
            self.agenda.na_tela(lambda: self._rodar_instalador(instalador))
        threading.Thread(target=baixar, daemon=True).start()

    def _rodar_instalador(self, instalador):
        try:
            subprocess.Popen([str(instalador), "/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART"],
                             creationflags=getattr(subprocess, "DETACHED_PROCESS", 0))
        except Exception:
            logging.exception("Falha ao abrir o instalador")
            self.avisar("Não consegui abrir o instalador.")
            return
        self.sair()
