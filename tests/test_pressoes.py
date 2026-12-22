from datetime import date

import pytest

from painel.catalogo import carregar
from painel.mensal import chave
from painel.pressoes import fatos, pressoes

HOJE = date(2026, 12, 21)
K1 = chave("2026-12")


def serie(f, meses=48):
    return {f"{k // 12}-{k % 12 + 1:02d}-01": float(f(K1 - k)) for k in range(K1 - meses + 1, K1 + 1)}


def dados(**trocas):
    return lambda id: serie(trocas.get(id, lambda atras: 5.0))


def seta(regiao, id, **trocas):
    return next(p for p in pressoes(regiao, dados(**trocas), carregar(), HOJE) if p["id"] == id)["seta"]


def degrau(meses, antes, depois):
    """Vale `antes` até `meses` atrás e `depois` nos meses mais recentes."""
    return lambda atras: depois if atras < meses else antes


@pytest.mark.parametrize("regiao,id,serie_id,recuo,limiar", [
    ("brasil", "inadimplencia", "inadimplencia", 6, 0.2),
    ("brasil", "divida_br", "dbgg", 12, 1.0),
    ("mundo", "juro_real_eua", "juro_real_eua", 3, 0.3),
    ("mundo", "divida_eua", "divida_eua_pib", 12, 1.0),
])
def test_limiares(regiao, id, serie_id, recuo, limiar):
    assert seta(regiao, id, **{serie_id: degrau(recuo, 5, 5 + limiar)}) == "sobe"  # no limiar já conta
    assert seta(regiao, id, **{serie_id: degrau(recuo, 5, 5 + limiar * 0.9)}) == "estavel"
    assert seta(regiao, id, **{serie_id: degrau(recuo, 5, 5 - limiar)}) == "desce"
    assert seta(regiao, id, **{serie_id: degrau(recuo + 1, 5, 5 + limiar)}) == "estavel"  # já tinha mudado antes


def test_cinco_de_cada_lado():
    for r in ("brasil", "mundo"):
        assert len(pressoes(r, dados(), carregar(), HOJE)) == 5


def test_deficit_externo_maior_e_mais_pressao():
    p = next(p for p in pressoes("brasil", dados(conta_corrente=degrau(12, -2.0, -3.0)), carregar(), HOJE)
             if p["id"] == "deficit_externo")
    assert (p["seta"], p["valor"], p["variacao"]) == ("sobe", 3.0, 1.0)


def test_juro_real_br():
    assert seta("brasil", "juro_real_br", selic_mensal=degrau(3, 10, 11)) == "sobe"
    assert seta("brasil", "juro_real_br", selic_mensal=degrau(3, 10, 10.4)) == "estavel"


def test_nucleos_sao_a_media_dos_quatro():
    zero = {n: (lambda a: 0.0) for n in ("nucleo_ma_s", "nucleo_ma", "nucleo_ex2", "nucleo_dp")}
    um = zero | {"nucleo_ex2": lambda a: 1.0}
    p = next(p for p in pressoes("brasil", dados(**um), carregar(), HOJE) if p["id"] == "inflacao_br")
    assert p["valor"] == pytest.approx((1.01 ** 12 - 1) * 100 / 4, abs=0.01)


@pytest.mark.parametrize("id,serie_id", [("inflacao_eua", "nucleo_eua"), ("inflacao_euro", "precos_euro")])
def test_inflacao_externa_acelera(id, serie_id):
    assert seta("mundo", id, **{serie_id: degrau(3, 100, 101)}) == "sobe"


def test_fed_encolhendo_e_mais_pressao():
    assert seta("mundo", "liquidez_fed", balanco_fed=degrau(3, 100, 95)) == "sobe"
    assert seta("mundo", "liquidez_fed", balanco_fed=degrau(3, 100, 105)) == "desce"


def test_sem_dados_ou_atrasado():
    vazio = next(p for p in pressoes("mundo", lambda id: {}, carregar(), HOJE) if p["id"] == "liquidez_fed")
    assert vazio["valor"] is None and vazio["seta"] is None and vazio["atrasado"] is True


def test_fatos():
    br = {f["nome"]: f for f in fatos("brasil", dados(ibc_br=lambda a: 98.0 if a < 6 else 100.0), carregar(), HOJE)}
    assert br["Atividade em 6 meses"]["valor"] == pytest.approx(-2.0)
    assert br["Inflação em 12 meses"]["valor"] == 5.0 and br["Desemprego"]["data"] == "2026-12"
    assert [f["nome"] for f in fatos("mundo", dados(), carregar(), HOJE)] == [
        "Indústria dos EUA em 6 meses", "Núcleo da inflação dos EUA em 12 meses", "Desemprego dos EUA"]
