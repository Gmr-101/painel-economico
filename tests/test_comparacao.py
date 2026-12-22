from painel.comparacao import RECESSOES, comparar
from painel.mensal import chave

PIO, MIS = (2, 7, 9), (5, 4, 9)


def hist(inicio, fim, piores):
    return [(k, *(PIO if any(chave(a) <= k <= chave(b) for a, b in piores) else MIS))
            for k in range(chave(inicio), chave(fim) + 1)]


def test_datas_oficiais():
    assert RECESSOES == [("2003-01", "2003-06"), ("2008-10", "2009-03"), ("2014-04", "2016-12"), ("2020-01", "2020-06")]


def test_antecedencia_atraso_e_ausencia():
    rec = [("2005-05", "2005-10"), ("2008-01", "2008-06"), ("2012-01", "2012-03")]
    r = comparar(hist("2004-01", "2013-12", [("2005-01", "2005-02"), ("2008-04", "2008-06")]), rec)
    assert [(e["primeira_piora"], e["meses_de_antecedencia"]) for e in r["episodios"]] == [
        ("2005-01", 4), ("2008-04", -3), (None, None)]
    assert (r["meses_recessao"], r["pioras_recessao"]) == (15, 3)
    assert (r["meses_normais"], r["pioras_normais"]) == (105, 2)


def test_meses_sem_dados_nao_contam():
    r = comparar(hist("2008-03", "2008-12", []), [("2008-01", "2008-06")])
    assert (r["meses_recessao"], r["meses_normais"]) == (4, 6)
    assert r["episodios"][0]["dados_antes"] is False


def test_piora_antiga_demais_nao_conta():
    r = comparar(hist("2004-01", "2008-12", [("2006-01", "2006-03")]), [("2008-01", "2008-06")])
    assert r["episodios"][0]["primeira_piora"] is None and r["episodios"][0]["dados_antes"] is True
