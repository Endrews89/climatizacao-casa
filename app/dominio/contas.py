"""Contas de quem usa o ArCasa pelo celular: cadastro, aprovação no PC, login e sessões.

Segurança:
- A senha nunca é guardada: guardamos só um "hash" (embaralhamento de mão única, PBKDF2-SHA256 com sal).
  Nem o PC consegue ler a senha de volta; ele só confere se a digitada bate.
- Cada celular recebe uma chave de sessão aleatória. No arquivo fica só o hash dela.
- Cadastro novo só vale depois de aprovado no painel do PC.
- 5 senhas erradas seguidas bloqueiam novas tentativas por 5 minutos.
- Sem login, o celular não vê nem controla nada (a primeira tela é a de cadastro/login).
- A primeira conta aprovada vira Admin: só o Admin aprova, recusa e remove contas pelo celular.
  Nunca fica sem Admin: o último não pode ser removido nem perder o cargo.

Arquivo: dados/usuarios.json (fora do Git).
"""
import datetime as dt
import hashlib
import hmac
import json
import secrets
import threading
import time
import unicodedata

ITERACOES = 200_000
TENTATIVAS_MAX = 5
BLOQUEIO_S = 5 * 60
SENHA_MIN, SENHA_MAX = 6, 64
NOME_MIN, NOME_MAX = 2, 30
PENDENTES_MAX = 5   # evita alguém lotar o painel de pedidos falsos


class ErroConta(Exception):
    """Mensagem pronta para mostrar ao usuário."""


def _agora():
    return dt.datetime.now().isoformat(timespec="seconds")


def _chave_nome(nome):
    """'Carla', ' carla ' e 'CÁRLA' são a mesma conta."""
    sem_acento = unicodedata.normalize("NFKD", nome.strip()).encode("ascii", "ignore").decode()
    return " ".join(sem_acento.lower().split())


def hash_senha(senha, sal=None):
    sal = sal or secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"), bytes.fromhex(sal), ITERACOES).hex()
    return sal, h


def _hash_token(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


REGRAS_SENHA = (
    # (texto mostrado ao usuário, teste)
    (f"Mínimo de {SENHA_MIN} caracteres", lambda s: len(s) >= SENHA_MIN),
    ("Uma letra maiúscula", lambda s: any(c.isupper() for c in s)),
    ("Um número", lambda s: any(c.isdigit() for c in s)),
    ("Um caractere especial (! @ # $ % …)", lambda s: any(not c.isalnum() and not c.isspace() for c in s)),
)


def problemas_senha(senha):
    """Regras que a senha ainda não cumpre (vazia = senha forte)."""
    senha = senha or ""
    faltam = [texto for texto, ok in REGRAS_SENHA if not ok(senha)]
    if len(senha) > SENHA_MAX:
        faltam.append(f"Máximo de {SENHA_MAX} caracteres")
    return faltam


def validar_cadastro(nome, senha):
    """Devolve a lista de problemas (vazia = ok)."""
    erros = []
    nome = (nome or "").strip()
    if not NOME_MIN <= len(nome) <= NOME_MAX:
        erros.append(f"O nome precisa ter de {NOME_MIN} a {NOME_MAX} letras")
    elif not all(c.isalpha() or c in " '-" for c in nome):
        erros.append("Use só letras no nome")
    faltam = problemas_senha(senha)
    if faltam:
        erros.append("A senha precisa ter: " + ", ".join(f.lower() for f in faltam))
    return erros


class Contas:
    def __init__(self, arquivo, relogio=time.monotonic):
        self.arquivo = arquivo
        self.relogio = relogio
        self._trava = threading.Lock()   # o servidor do celular e a tela do PC mexem aqui ao mesmo tempo
        self._falhas = {}                # chave (nome ou ip) -> (quantas, desde)

    # ---------- arquivo ----------
    def _ler(self):
        dados = {"usuarios": {}, "sessoes": {}}
        if self.arquivo.exists():
            try:
                dados = json.loads(self.arquivo.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                pass
        self._garantir_admin(dados["usuarios"])
        return dados

    @staticmethod
    def _garantir_admin(usuarios):
        """Sempre existe um Admin quando há conta aprovada: o cadastro aprovado mais antigo assume."""
        aprovados = [u for u in usuarios.values() if u.get("aprovado")]
        if aprovados and not any(u.get("admin") for u in aprovados):
            min(aprovados, key=lambda u: u.get("criado_em", ""))["admin"] = True

    def _salvar(self, dados):
        self.arquivo.parent.mkdir(parents=True, exist_ok=True)
        temporario = self.arquivo.with_suffix(".tmp")
        temporario.write_text(json.dumps(dados, indent=2, ensure_ascii=False), encoding="utf-8")
        temporario.replace(self.arquivo)   # troca de uma vez: nunca fica um arquivo pela metade

    # ---------- situação ----------
    def tem_conta_aprovada(self):
        """Ainda não tem ninguém aprovado? O celular abre direto no cadastro."""
        with self._trava:
            return any(u["aprovado"] for u in self._ler()["usuarios"].values())

    def usuarios(self):
        """Lista para as telas de contas (PC e celular): pendentes primeiro, depois por nome."""
        with self._trava:
            d = self._ler()
            sessoes = {}
            for s in d["sessoes"].values():
                sessoes[s["usuario"]] = sessoes.get(s["usuario"], 0) + 1
            lista = [{"nome": u["nome"], "aprovado": bool(u["aprovado"]), "admin": bool(u.get("admin")),
                      "criado_em": u["criado_em"], "sessoes": sessoes.get(chave, 0)}
                     for chave, u in d["usuarios"].items()]
            return sorted(lista, key=lambda u: (u["aprovado"], _chave_nome(u["nome"])))

    def pendentes(self):
        return [u["nome"] for u in self.usuarios() if not u["aprovado"]]

    def e_admin(self, nome):
        with self._trava:
            u = self._ler()["usuarios"].get(_chave_nome(nome or ""))
            return bool(u and u["aprovado"] and u.get("admin"))

    # ---------- cadastro e aprovação ----------
    def cadastrar(self, nome, senha):
        """Cria a conta aguardando aprovação no PC. Lança ErroConta com a mensagem."""
        erros = validar_cadastro(nome, senha)
        if erros:
            raise ErroConta(erros[0])
        chave = _chave_nome(nome)
        with self._trava:
            d = self._ler()
            if chave in d["usuarios"]:
                raise ErroConta("Já existe uma conta com esse nome")
            if sum(1 for u in d["usuarios"].values() if not u["aprovado"]) >= PENDENTES_MAX:
                raise ErroConta("Muitos cadastros esperando aprovação no PC")
            sal, h = hash_senha(senha)
            d["usuarios"][chave] = {"nome": " ".join(nome.split()), "sal": sal, "hash": h,
                                    "aprovado": False, "criado_em": _agora()}
            self._salvar(d)

    def aprovar(self, nome):
        with self._trava:
            d = self._ler()
            u = d["usuarios"].get(_chave_nome(nome))
            if u:
                u["aprovado"] = True
                self._garantir_admin(d["usuarios"])   # o primeiro aprovado vira Admin
                self._salvar(d)

    @staticmethod
    def _ultimo_admin(usuarios, chave):
        u = usuarios.get(chave)
        return bool(u and u.get("admin")) and sum(1 for v in usuarios.values() if v.get("admin")) == 1

    def remover(self, nome):
        """Recusa um cadastro ou apaga uma conta (e desconecta os celulares dela)."""
        chave = _chave_nome(nome)
        with self._trava:
            d = self._ler()
            if self._ultimo_admin(d["usuarios"], chave):
                raise ErroConta("Não dá para remover o único Admin. Torne outra conta Admin antes.")
            d["usuarios"].pop(chave, None)
            d["sessoes"] = {k: s for k, s in d["sessoes"].items() if s["usuario"] != chave}
            self._salvar(d)

    def definir_admin(self, nome, admin):
        """Dá ou tira o cargo de Admin (só de contas aprovadas)."""
        chave = _chave_nome(nome)
        with self._trava:
            d = self._ler()
            u = d["usuarios"].get(chave)
            if not u or not u["aprovado"]:
                raise ErroConta("Só contas aprovadas podem ser Admin")
            if not admin and self._ultimo_admin(d["usuarios"], chave):
                raise ErroConta("Precisa ter pelo menos um Admin")
            u["admin"] = bool(admin)
            self._salvar(d)

    # ---------- login ----------
    def _bloqueado(self, chave):
        quantas, desde = self._falhas.get(chave, (0, 0))
        if quantas >= TENTATIVAS_MAX and self.relogio() - desde < BLOQUEIO_S:
            return True
        if quantas >= TENTATIVAS_MAX:
            self._falhas.pop(chave, None)   # o bloqueio venceu
        return False

    def _falhou(self, chave):
        quantas, desde = self._falhas.get(chave, (0, self.relogio()))
        self._falhas[chave] = (quantas + 1, self.relogio() if quantas == 0 else desde)

    def entrar(self, nome, senha, origem=""):
        """Confere nome e senha. Devolve a chave de sessão do celular. Lança ErroConta."""
        chave = _chave_nome(nome or "")
        with self._trava:
            if self._bloqueado(chave) or (origem and self._bloqueado(origem)):
                raise ErroConta("Muitas tentativas. Espere 5 minutos e tente de novo")
            d = self._ler()
            u = d["usuarios"].get(chave)
            # confere a senha mesmo quando o nome não existe, para não revelar quais nomes existem
            sal, esperado = (u["sal"], u["hash"]) if u else (secrets.token_hex(16), "")
            _, h = hash_senha(senha or "", sal)
            if not u or not hmac.compare_digest(h, esperado):
                self._falhou(chave)
                if origem:
                    self._falhou(origem)
                raise ErroConta("Nome ou senha incorretos")
            if not u["aprovado"]:
                raise ErroConta("Cadastro aguardando aprovação no painel do PC")
            self._falhas.pop(chave, None)
            token = secrets.token_urlsafe(32)
            d["sessoes"][_hash_token(token)] = {"usuario": chave, "criada_em": _agora()}
            self._salvar(d)
            return token

    def sessao(self, token):
        """Nome de quem está usando esta chave, ou None se ela não vale mais."""
        if not token:
            return None
        with self._trava:
            d = self._ler()
            s = d["sessoes"].get(_hash_token(token))
            u = d["usuarios"].get(s["usuario"]) if s else None
            return u["nome"] if u and u["aprovado"] else None

    def sair(self, token):
        if not token:
            return
        with self._trava:
            d = self._ler()
            if d["sessoes"].pop(_hash_token(token), None):
                self._salvar(d)
