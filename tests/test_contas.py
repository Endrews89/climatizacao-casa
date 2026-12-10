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


def aprovada(contas, nome="Endrews", senha="Segredo@123"):
    contas.cadastrar(nome, senha)
    contas.aprovar(nome)
    return contas


def test_primeira_vez_sem_conta_aprovada(contas):
    assert not contas.tem_conta_aprovada()
    contas.cadastrar("Carla", "Segredo@123")
    assert not contas.tem_conta_aprovada()   # pendente não conta


def test_cadastro_precisa_de_aprovacao(contas):
    contas.cadastrar("Carla", "Segredo@123")
    assert contas.pendentes() == ["Carla"]
    with pytest.raises(ErroConta, match="aguardando aprovação"):
        contas.entrar("Carla", "Segredo@123")
    contas.aprovar("carla")
    assert contas.tem_conta_aprovada()
    assert contas.sessao(contas.entrar("Carla", "Segredo@123")) == "Carla"


def test_senha_nunca_fica_gravada(contas):
    aprovada(contas, senha="Minha@senha1")
    texto = contas.arquivo.read_text(encoding="utf-8")
    assert "Minha@senha1" not in texto
    u = json.loads(texto)["usuarios"]["endrews"]
    assert len(u["hash"]) == 64 and len(u["sal"]) == 32


def test_chave_de_sessao_nao_fica_gravada(contas):
    token = aprovada(contas).entrar("Endrews", "Segredo@123")
    assert token not in contas.arquivo.read_text(encoding="utf-8")


def test_senha_errada_e_nome_inexistente_dao_a_mesma_mensagem(contas):
    aprovada(contas)
    for nome, senha in (("Endrews", "errada!!"), ("Ninguem", "Segredo@123")):
        with pytest.raises(ErroConta, match="Nome ou senha incorretos"):
            contas.entrar(nome, senha)


def test_nome_ignora_maiusculas_acentos_e_espacos(contas):
    aprovada(contas, "Cárla Souza")
    assert contas.sessao(contas.entrar("  carla   souza ", "Segredo@123")) == "Cárla Souza"
    with pytest.raises(ErroConta, match="Já existe"):
        contas.cadastrar("CARLA SOUZA", "Outra@senha1")


def test_bloqueio_depois_de_5_erros(contas):
    aprovada(contas)
    for _ in range(5):
        with pytest.raises(ErroConta, match="incorretos"):
            contas.entrar("Endrews", "errada!!")
    with pytest.raises(ErroConta, match="Muitas tentativas"):
        contas.entrar("Endrews", "Segredo@123")   # nem a senha certa passa durante o bloqueio
    contas.relogio.t += BLOQUEIO_S + 1
    assert contas.entrar("Endrews", "Segredo@123")


def test_bloqueio_por_aparelho_mesmo_trocando_o_nome(contas):
    aprovada(contas)
    for i in range(5):
        with pytest.raises(ErroConta):
            contas.entrar(f"Nome{i}", "qualquer1", origem="192.168.1.50")
    with pytest.raises(ErroConta, match="Muitas tentativas"):
        contas.entrar("Endrews", "Segredo@123", origem="192.168.1.50")
    assert contas.entrar("Endrews", "Segredo@123", origem="192.168.1.60")


def test_sair_e_remover_conta_desconectam(contas):
    aprovada(contas, "Endrews")    # Admin
    aprovada(contas, "Carla")
    t1, t2 = contas.entrar("Carla", "Segredo@123"), contas.entrar("Carla", "Segredo@123")
    contas.sair(t1)
    assert contas.sessao(t1) is None and contas.sessao(t2) == "Carla"
    contas.remover("Carla")
    assert contas.sessao(t2) is None


def test_chave_inventada_nao_vale(contas):
    aprovada(contas)
    assert contas.sessao("chave-inventada") is None
    assert contas.sessao(None) is None


def test_limite_de_cadastros_pendentes(contas):
    for i in range(5):
        contas.cadastrar(f"Pessoa {chr(65 + i)}", "Segredo@123")
    with pytest.raises(ErroConta, match="Muitos cadastros"):
        contas.cadastrar("Pessoa Z", "Segredo@123")


@pytest.mark.parametrize("nome, senha, problema", [
    ("E", "Segredo@123", "nome precisa"),
    ("Endrews123", "Segredo@123", "só letras"),
    ("<script>", "Segredo@123", "só letras"),
    ("Endrews", "12345", "senha precisa"),
    ("Endrews", "Ab1!" + "x" * 61, "máximo"),
])
def test_validacao_do_cadastro(nome, senha, problema):
    assert problema in validar_cadastro(nome, senha)[0]


def test_arquivo_corrompido_nao_derruba(contas):
    contas.arquivo.write_text("{lixo", encoding="utf-8")
    assert not contas.tem_conta_aprovada()


# ---------- Admin ----------
def test_primeira_conta_aprovada_vira_admin(contas):
    aprovada(contas, "Endrews")
    aprovada(contas, "Carla")
    assert contas.e_admin("Endrews") and not contas.e_admin("Carla")
    assert [u["nome"] for u in contas.usuarios() if u["admin"]] == ["Endrews"]


def test_nunca_fica_sem_admin(contas):
    aprovada(contas, "Endrews")
    aprovada(contas, "Carla")
    with pytest.raises(ErroConta, match="único Admin"):
        contas.remover("Endrews")
    with pytest.raises(ErroConta, match="pelo menos um Admin"):
        contas.definir_admin("Endrews", False)
    contas.definir_admin("Carla", True)
    contas.remover("Endrews")
    assert contas.e_admin("Carla")


def test_pendente_nao_pode_ser_admin(contas):
    aprovada(contas)
    contas.cadastrar("Carla", "Segredo@123")
    with pytest.raises(ErroConta, match="aprovadas"):
        contas.definir_admin("Carla", True)
    assert not contas.e_admin("Carla")


def test_arquivo_antigo_sem_admin_ganha_admin(contas):
    """Contas criadas antes do Admin existir: a aprovada mais antiga assume."""
    contas.arquivo.write_text(json.dumps({"usuarios": {
        "carla": {"nome": "Carla", "sal": "00", "hash": "x", "aprovado": True, "criado_em": "2026-12-09T08:00:00"},
        "endrews": {"nome": "Endrews", "sal": "00", "hash": "x", "aprovado": True, "criado_em": "2026-12-08T22:00:00"},
    }, "sessoes": {}}), encoding="utf-8")
    assert contas.e_admin("Endrews") and not contas.e_admin("Carla")


def test_lista_mostra_pendentes_primeiro(contas):
    aprovada(contas, "Endrews")
    contas.cadastrar("Ana", "Segredo@123")
    lista = contas.usuarios()
    assert [u["nome"] for u in lista] == ["Ana", "Endrews"]
    assert set(lista[0]) == {"nome", "aprovado", "admin", "criado_em", "sessoes"}


@pytest.mark.parametrize("senha, faltam", [
    ("Segredo@123", []),
    ("A1!abc", []),
    ("segredo@123", ["Uma letra maiúscula"]),
    ("Segredo@abc", ["Um número"]),
    ("Segredo123", ["Um caractere especial (! @ # $ % …)"]),
    ("A1!", ["Mínimo de 6 caracteres"]),
    ("", ["Mínimo de 6 caracteres", "Uma letra maiúscula", "Um número", "Um caractere especial (! @ # $ % …)"]),
])
def test_senha_no_padrao(senha, faltam):
    from app.dominio.contas import problemas_senha
    assert problemas_senha(senha) == faltam


def test_cadastro_recusa_senha_fraca(contas):
    with pytest.raises(ErroConta, match="maiúscula"):
        contas.cadastrar("Carla", "segredo@123")
