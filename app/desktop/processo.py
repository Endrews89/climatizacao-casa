"""O programa do painel no Windows: uma cópia só, reinício automático e atualização ao salvar código."""
import logging
import socket
import subprocess
import sys
import threading
import time

from app.config import INSTALADO, RAIZ

PORTA_TRAVA = 47231            # usada só para saber se o painel já está aberto
VIGIAR_CODIGO_MS = 3000


class Trava:
    """Impede duas cópias do painel ao mesmo tempo (o Midea aceita uma conexão por vez)."""

    def __init__(self):
        self.sock = None

    def pegar(self):
        """True se conseguiu (nenhuma outra cópia aberta)."""
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            s.bind(("127.0.0.1", PORTA_TRAVA))
            s.listen(1)
        except OSError:
            s.close()
            return False
        self.sock = s
        return True

    def esperar(self, segundos=15):
        """Reinício automático: espera a cópia antiga terminar de fechar."""
        fim = time.monotonic() + segundos
        while time.monotonic() < fim:
            if self.pegar():
                return True
            time.sleep(0.5)
        return False

    @staticmethod
    def chamar_aberta():
        """Pede para a cópia que já está aberta vir para a frente."""
        try:
            with socket.create_connection(("127.0.0.1", PORTA_TRAVA), timeout=2) as c:
                c.sendall(b"mostrar")
        except OSError:
            pass

    def ouvir(self, ao_chamar):
        """ao_chamar() roda (em outra thread) quando alguém abre o atalho de novo."""
        def ouvir():
            while True:
                try:
                    con, _ = self.sock.accept()
                    con.close()
                    ao_chamar()
                except OSError:
                    break
        if self.sock:
            threading.Thread(target=ouvir, daemon=True).start()


def abrir_nova_copia():
    """Abre o painel de novo (ele espera esta cópia fechar). Devolve False se falhar."""
    try:
        flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        comando = [sys.executable, "--esperar"] if INSTALADO else [sys.executable, "-m", "app", "--esperar"]
        subprocess.Popen(comando, cwd=str(RAIZ), creationflags=flags, close_fds=True)
        return True
    except Exception:
        logging.exception("Falha ao reiniciar o painel")
        return False


def assinatura_codigo():
    """Data da última alteração no código, na página do celular, nos ícones e na configuração."""
    pastas = [RAIZ / "app", RAIZ / "assets"]
    arquivos = [RAIZ / "config" / "config.json", RAIZ / ".env"]
    for pasta in pastas:
        arquivos += [a for a in pasta.rglob("*") if a.suffix in (".py", ".html", ".js", ".json", ".png",
                                                                  ".webmanifest", ".ico")]
    ultima = 0.0
    for a in arquivos:
        try:
            ultima = max(ultima, a.stat().st_mtime)
        except OSError:
            pass
    return ultima


class VigiaCodigo:
    """Em desenvolvimento: quando um arquivo do projeto muda, chama ao_mudar() uma vez."""

    def __init__(self, agenda, ao_mudar):
        self.agenda, self.ao_mudar = agenda, ao_mudar
        self.assinatura = assinatura_codigo()
        self.agenda.depois(VIGIAR_CODIGO_MS, self._conferir)

    def _conferir(self):
        if assinatura_codigo() != self.assinatura:
            logging.warning("Atualização automática: arquivo do projeto mudou, reiniciando o painel")
            self.ao_mudar()
            return
        self.agenda.depois(VIGIAR_CODIGO_MS, self._conferir)
