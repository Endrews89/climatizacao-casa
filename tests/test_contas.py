import json

import pytest

from app.dominio.contas import BLOQUEIO_S, Contas, ErroConta, validar_cadastro


class Relogio:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


@pytest.fixture
def contas(tmp_path):
    return Contas(tmp_path / "usuarios.json", relogio=Relogio())


def aprovada(contas, nome="Endrews", senha="segredo123"):
    contas.cadastrar(nome, senha)
    contas.aprovar(nome)
    return contas


def test_sem_contas_o_acesso_continua_livre(contas):
    assert not contas.login_obrigatorio()
    contas.cadastrar("Carla", "segredo123")
    assert not contas.login_obrigatorio()   # cadastro pendente ainda não liga o login


def test_cadastro_precisa_de_aprovacao(contas):
    contas.cadastrar("Carla", "segredo123")
    assert contas.pendentes() == ["Carla"]
    with pytest.raises(ErroConta, match="aguardando aprovação"):
        contas.entrar("Carla", "segredo123")
    contas.aprovar("carla")
    assert contas.login_obrigatorio()
    assert contas.sessao(contas.entrar("Carla", "segredo123")) == "Carla"


def test_senha_nunca_fica_gravada(contas):
    aprovada(contas, senha="minhasenha")
    texto = contas.arquivo.read_text(encoding="utf-8")
    assert "minhasenha" not in texto
    u = json.loads(texto)["usuarios"]["endrews"]
    assert len(u["hash"]) == 64 and len(u["sal"]) == 32


def test_chave_de_sessao_nao_fica_gravada(contas):
    token = aprovada(contas).entrar("Endrews", "segredo123")
    assert token not in contas.arquivo.read_text(encoding="utf-8")


def test_senha_errada_e_nome_inexistente_dao_a_mesma_mensagem(contas):
    aprovada(contas)
    for nome, senha in (("Endrews", "errada!!"), ("Ninguem", "segredo123")):
        with pytest.raises(ErroConta, match="Nome ou senha incorretos"):
            contas.entrar(nome, senha)


def test_nome_ignora_maiusculas_acentos_e_espacos(contas):
    aprovada(contas, "Cárla Souza")
    assert contas.sessao(contas.entrar("  carla   souza ", "segredo123")) == "Cárla Souza"
    with pytest.raises(ErroConta, match="Já existe"):
        contas.cadastrar("CARLA SOUZA", "outrasenha")


def test_bloqueio_depois_de_5_erros(contas):
    aprovada(contas)
    for _ in range(5):
        with pytest.raises(ErroConta, match="incorretos"):
            contas.entrar("Endrews", "errada!!")
    with pytest.raises(ErroConta, match="Muitas tentativas"):
        contas.entrar("Endrews", "segredo123")   # nem a senha certa passa durante o bloqueio
    contas.relogio.t += BLOQUEIO_S + 1
    assert contas.entrar("Endrews", "segredo123")


def test_bloqueio_por_aparelho_mesmo_trocando_o_nome(contas):
    aprovada(contas)
    for i in range(5):
        with pytest.raises(ErroConta):
            contas.entrar(f"Nome{i}", "qualquer1", origem="192.168.1.50")
    with pytest.raises(ErroConta, match="Muitas tentativas"):
        contas.entrar("Endrews", "segredo123", origem="192.168.1.50")
    assert contas.entrar("Endrews", "segredo123", origem="192.168.1.60")


def test_sair_e_remover_conta_desconectam(contas):
    aprovada(contas)
    t1, t2 = contas.entrar("Endrews", "segredo123"), contas.entrar("Endrews", "segredo123")
    contas.sair(t1)
    assert contas.sessao(t1) is None and contas.sessao(t2) == "Endrews"
    contas.remover("Endrews")
    assert contas.sessao(t2) is None
    assert not contas.login_obrigatorio()


def test_chave_inventada_nao_vale(contas):
    aprovada(contas)
    assert contas.sessao("chave-inventada") is None
    assert contas.sessao(None) is None


def test_limite_de_cadastros_pendentes(contas):
    for i in range(5):
        contas.cadastrar(f"Pessoa {chr(65 + i)}", "segredo123")
    with pytest.raises(ErroConta, match="Muitos cadastros"):
        contas.cadastrar("Pessoa Z", "segredo123")


@pytest.mark.parametrize("nome, senha, problema", [
    ("E", "segredo123", "nome precisa"),
    ("Endrews123", "segredo123", "só letras"),
    ("<script>", "segredo123", "só letras"),
    ("Endrews", "12345", "senha precisa"),
    ("Endrews", "x" * 65, "senha precisa"),
])
def test_validacao_do_cadastro(nome, senha, problema):
    assert problema in validar_cadastro(nome, senha)[0]


def test_arquivo_corrompido_nao_derruba(contas):
    contas.arquivo.write_text("{lixo", encoding="utf-8")
    assert not contas.login_obrigatorio()
