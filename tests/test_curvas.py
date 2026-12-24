from datetime import date

from painel.curvas import bancos_centrais, curvas

HOJE = date(2026, 12, 21)


def dados(**s):
    return lambda id: s.get(id, {})


def ponto(r, curva, prazo):
    c = next(c for c in r if c["id"] == curva)
    return next(p for p in c["pontos"] if p["prazo"] == prazo)


def test_prazos_de_cada_curva():
    r = {c["id"]: [p["prazo"] for p in c["pontos"]] for c in curvas(dados(), HOJE)}
    assert r == {"pre": [3, 5, 10], "ipca": [3, 5, 10, 15], "eua": [3, 5, 10, 20]}


def test_hoje_um_mes_e_um_ano_antes():
    s = {"2025-12-19": 4.0, "2025-12-22": 9.0, "2026-11-20": 4.5, "2026-11-23": 9.0, "2026-12-18": 4.8}
    p = ponto(curvas(dados(juro_eua_5=s), HOJE), "eua", 5)
    assert (p["hoje"]["taxa"], p["hoje"]["data"]) == (4.8, "2026-12-18")
    assert p["mes"]["taxa"] == 4.5 and p["ano"]["taxa"] == 4.0
    assert p["hoje"]["tipo"] == "oficial"


def test_tipo_do_ponto():
    d = dados(curva_br__pre_3={"2026-12-18": 13.8}, curva_br__prazo_real_pre_3={"2026-12-18": 3.0},
              curva_br__pre_10={"2026-12-18": 14.1}, curva_br__prazo_real_pre_10={"2026-12-18": 9.4})
    r = curvas(d, HOJE)
    assert ponto(r, "pre", 3)["hoje"] == {"taxa": 13.8, "data": "2026-12-18", "tipo": "interpolado", "prazo_real": 3.0}
    assert ponto(r, "pre", 10)["hoje"]["tipo"] == "proximo"
    assert ponto(r, "pre", 10)["hoje"]["prazo_real"] == 9.4


def test_ponto_ausente_ou_antigo_e_vazio():
    r = curvas(dados(juro_eua_3={"2026-10-01": 4.0}), HOJE)
    assert ponto(r, "eua", 3)["hoje"] is None  # mais de 15 dias antes da data pedida
    assert ponto(r, "pre", 5) == {"prazo": 5, "serie": "curva_br__pre_5", "hoje": None, "mes": None, "ano": None}


def test_bancos_centrais():
    r = bancos_centrais(dados(
        bancos_centrais__BR={"2026-08-01": 14.0, "2026-09-01": 14.0, "2026-10-01": 13.75, "2026-11-01": 13.75},
        bancos_centrais__US={"2026-10-01": 3.875, "2026-11-01": 3.875},
        bancos_centrais__TR={"2026-11-01": 36.0}))
    assert [b["pais"] for b in r] == ["Turquia", "Brasil", "Estados Unidos"]
    br, us = r[1], r[2]
    assert (br["pais"], br["taxa"], br["mudanca"], br["data_mudanca"], br["data"]) == (
        "Brasil", 13.75, -0.25, "2026-10", "2026-11")
    assert us["mudanca"] is None and us["data_mudanca"] is None
