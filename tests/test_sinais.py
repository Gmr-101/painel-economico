from datetime import date

import pytest

from painel.catalogo import carregar
from painel.mensal import acumular12, chave, deflacionar_var12, juro_real, media3, para_mensal, repetir, var12
from painel.sinais import SINAIS, atrasado, atual, direcao, historico, montar, resumo

HOJE = date(2026, 12, 21)
SUBINDO = {k: float(k) for k in range(20)}


@pytest.mark.parametrize("mel,pio,est,texto", [
    (6, 3, 0, "Predominam melhoras"), (5, 4, 0, "Sinais mistos"), (4, 5, 0, "Sinais mistos"),
    (3, 6, 0, "Predominam pioras"), (4, 2, 0, "Predominam melhoras"), (5, 0, 0, "Dados insuficientes"),
    (0, 0, 6, "Sinais mistos"), (5, 0, 4, "Sinais mistos"),
])
def test_resumo(mel, pio, est, texto):
    assert resumo([1] * mel + [-1] * pio + [0] * est) == texto


def test_direcao():
    assert direcao(SUBINDO, "sobe", 19) == 1
    assert direcao(SUBINDO, "desce", 19) == -1
    assert direcao({k: 0.1 * 3 for k in range(20)}, "sobe", 19) == 0
    assert direcao(SUBINDO, "sobe", 8) == 1
    assert direcao(SUBINDO, "sobe", 7) is None  # precisa dos meses k-8 a k
    assert direcao({k: 0.1 for k in range(3)}, "positivo", 2) == 1
    assert direcao({k: -0.1 for k in range(3)}, "positivo", 2) == -1


def test_direcao_com_buraco():
    assert direcao({k: v for k, v in SUBINDO.items() if k != 12}, "sobe", 19) is None


def test_para_mensal_usa_media_do_mes():
    assert para_mensal({"2026-12-01": 1.0, "2026-12-05": 3.0, "2026-11-30": 9.0}) == {
        chave("2026-11"): 9.0, chave("2026-12"): 2.0}


def test_media3_e_var12():
    assert media3({1: 1.0, 2: 2.0, 3: 6.0}) == {3: 3.0}
    assert var12({0: 100.0, 12: 110.0}) == {12: pytest.approx(10)}
    assert acumular12({k: 1.0 for k in range(12)}) == {11: pytest.approx((1.01 ** 12 - 1) * 100)}


def test_juro_real():
    assert juro_real({1: 13.75, 2: 1.0}, {1: 5.0}) == {1: pytest.approx(8.3333, abs=1e-3)}


def test_deflacionar():
    ipca = {k: (1.05 ** (1 / 12) - 1) * 100 for k in range(1, 13)}
    assert deflacionar_var12({0: 100.0, 12: 110.0}, ipca) == {12: pytest.approx(4.762, abs=1e-3)}


def test_repetir():
    assert repetir({10: 5.0}, 3) == {10: 5.0, 11: 5.0, 12: 5.0, 13: 5.0}
    assert repetir({10: 5.0, 12: 7.0}, 3)[12] == 7.0


def fonte(meses=60, fim="2026-12", **trocas):
    """Todas as séries constantes, menos as trocadas (id -> função do número do mês, 0 a meses-1)."""
    k1 = chave(fim)

    def dados(id):
        f = trocas.get(id, lambda i: 1.0)
        return {f"{k // 12}-{k % 12 + 1:02d}-01": float(f(k - k1 + meses - 1)) for k in range(k1 - meses + 1, k1 + 1)}
    return dados


def test_nove_sinais_de_cada_lado():
    assert [s.regiao for s in SINAIS].count("brasil") == [s.regiao for s in SINAIS].count("mundo") == 9
    assert set(montar(fonte())) == {s.id for s in SINAIS}
    cat = carregar()
    assert all(i.split("__")[0] in cat for s in SINAIS for i in s.series)


def test_commodities_em_dolar():
    """Índice em reais sobe 10% e o dólar sobe 20%: em dólares, as commodities caíram."""
    m = montar(fonte(commodities_br=lambda i: 110 if i >= 54 else 100, dolar_mensal=lambda i: 6 if i >= 54 else 5))
    assert direcao(m["commodities_usd"], "sobe", chave("2026-12")) == -1


def test_credito_real_usa_soma_de_12_meses():
    m = montar(fonte(concessoes=lambda i: 100 + i, ipca_mensal=lambda i: 0.0))["credito_real"]
    k, k1 = max(m), chave("2026-12")
    novo, velho = sum(100 + i for i in range(48, 60)), sum(100 + i for i in range(36, 48))
    assert k == k1 and m[k] == pytest.approx((novo / velho - 1) * 100)


def test_icei_vale_mais_3_meses():
    def dados(id):
        if id == "icei":
            return {f"{a}-{m:02d}-01": a + m / 12 for a in (2024, 2025, 2026) for m in (1, 4, 7, 10)}
        return fonte()(id)
    m = montar(dados)["icei"]
    assert max(m) == chave("2027-01") and m[chave("2026-12")] == m[chave("2026-10")]
    sinal = next(s for s in SINAIS if s.id == "icei")
    assert atual(sinal, m, HOJE) == (chave("2026-12"), 1)  # nunca aponta um mês que ainda não chegou


def test_mes_parcial_conta():
    def dados(id):
        p = fonte()(id)
        if id == "dolar_global":
            p = {d: 100.0 for d in p} | {f"2026-12-{d:02d}": 200.0 for d in range(1, 6)}
        return p
    sinal = next(s for s in SINAIS if s.id == "dolar_global")
    assert atual(sinal, montar(dados)["dolar_global"], HOJE) == (chave("2026-12"), -1)


def test_sem_dados_nao_tem_direcao():
    assert atual(SINAIS[0], {}, HOJE) is None


def test_sinal_atrasado():
    cat = carregar()
    s = next(s for s in SINAIS if s.id == "commodities_usd")
    assert not atrasado(s, fonte(), cat, HOJE)
    velho = lambda id: {"2026-08-01": 1.0} if id == "dolar_mensal" else fonte()(id)
    assert atrasado(s, velho, cat, HOJE)
    assert atrasado(s, lambda id: {}, cat, HOJE)


def test_historico_aplica_atraso():
    """O salto de outubro nos bens de capital só aparece no histórico em dezembro (atraso de 2 meses)."""
    m = montar(fonte(meses=60, bens_capital=lambda i: 200 if i >= 57 else 100))
    h = {k: (mel, pio, val) for k, mel, pio, val in historico("brasil", m, HOJE)}
    antes, depois = h[chave("2026-11")], h[chave("2026-12")]
    assert depois[0] - antes[0] == 1
    assert depois[2] == 9


def test_historico_pede_6_sinais():
    m = montar(fonte())
    so5 = {id: v for i, (id, v) in enumerate(m.items()) if i < 5}
    assert historico("brasil", so5, HOJE) == []


def test_sinais_trocados_em_dezembro_de_2026():
    """Horas na indústria melhoram ao subir, ao contrário dos pedidos de seguro-desemprego que substituíram."""
    regras = {s.id: (s.regra, s.atraso_meses) for s in SINAIS}
    assert regras["horas_eua"] == ("sobe", 1)
    assert regras["estresse_eua"] == ("desce", 0) and regras["dolar_global"] == ("desce", 0)
