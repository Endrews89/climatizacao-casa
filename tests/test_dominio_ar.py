from app.dominio.ar import Aviso, EstadoAr, limitar_temp, nome_icone_comodo


def test_limitar_temp_fica_entre_16_e_30():
    assert limitar_temp(10) == 16.0
    assert limitar_temp(35) == 30.0
    assert limitar_temp(22.5) == 22.5


def test_linha_do_mostrador_conforme_modo():
    assert EstadoAr(ligado=False, modo="frio").linha == "Desligado"
    assert EstadoAr(ligado=True, modo="frio").linha == "Refrigerando até"
    assert EstadoAr(ligado=True, modo=None).linha == "Ligado"


def test_extra_so_conta_com_o_ar_ligado():
    assert EstadoAr(ligado=True, extras={"swing": True}).extra_ativo("swing")
    assert not EstadoAr(ligado=False, extras={"swing": True}).extra_ativo("swing")


def test_estados_iguais_sao_iguais():
    assert EstadoAr(ligado=True, alvo=23.0) == EstadoAr(ligado=True, alvo=23.0)


def test_aviso_de_erro_corta_texto_longo():
    assert Aviso.erro("x" * 100).texto == "⚠ " + "x" * 40
    assert Aviso.erro("falhou").nivel == "erro"


def test_icone_do_comodo():
    assert nome_icone_comodo("Sala") == "sofa"
    assert nome_icone_comodo("Escritório") == "monitor"
