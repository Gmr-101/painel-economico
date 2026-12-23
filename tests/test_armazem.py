import json
from dataclasses import replace
from datetime import date

import pytest

from painel import armazem
from painel.armazem import atrasada, coletar, gravar, ler_serie, paradas
from painel.catalogo import carregar
from painel.rede import FalhaDeRede, Recusado

HOJE = date(2026, 12, 21)
S = replace(carregar()["ipca_mensal"], minimo=-100, maximo=100, atraso_dias=50)
PONTOS = {f"{2010 + i // 12}-{i % 12 + 1:02d}-01": float(i % 7) for i in range(100)}


def test_grava_e_le(tmp_path):
    assert gravar("x", PONTOS, S, HOJE, tmp_path) is None
    assert ler_serie("x", tmp_path) == PONTOS
    assert (tmp_path / "x.csv").read_bytes().startswith(b"data,valor\n2010-01-01,0.0\n")


def test_ler_o_que_nao_existe(tmp_path):
    assert ler_serie("nada", tmp_path) == {}


def test_revisao_aceita(tmp_path):
    gravar("x", PONTOS, S, HOJE, tmp_path)
    novos = PONTOS | {"2010-01-01": 9.0, "2018-05-01": 1.0}
    assert gravar("x", novos, S, HOJE, tmp_path) is None
    assert ler_serie("x", tmp_path) == novos


def test_historico_menor_recusado(tmp_path):
    gravar("x", PONTOS, S, HOJE, tmp_path)
    assert "histórico" in gravar("x", dict(list(PONTOS.items())[20:]), S, HOJE, tmp_path)
    assert ler_serie("x", tmp_path) == PONTOS


def test_fora_da_faixa_recusado(tmp_path):
    gravar("x", PONTOS, S, HOJE, tmp_path)
    assert "2018-05-01" in gravar("x", PONTOS | {"2018-05-01": 101.0}, S, HOJE, tmp_path)
    assert ler_serie("x", tmp_path) == PONTOS


def test_atrasada():
    assert not atrasada("2026-05-01", S, date(2026, 9, 3))
    assert atrasada("2026-05-01", S, date(2026, 9, 4))


def test_atrasada_trimestral_tem_mais_90_dias():
    t = replace(S, frequencia="trimestral", atraso_dias=5)
    assert not atrasada("2026-04-01", t, date(2026, 11, 17))  # 30/06 + 5 + 45 + 90
    assert atrasada("2026-04-01", t, date(2026, 11, 18))


def test_atrasada_diaria():
    d = replace(S, frequencia="diaria", atraso_dias=3)
    assert not atrasada("2026-12-11", d, HOJE)  # 3 + 7 dias
    assert atrasada("2026-12-10", d, HOJE)


def test_paradas_so_depois_de_dois_dias_sem_coleta_boa():
    cat = {"a": S, "b": replace(S, id="b", fonte="bis"), "c": replace(S, id="c", fonte="ocde", licenca="confirmar")}
    estado = {S.id: {"ultima_coleta": "2026-12-20"}, "b": {"ultima_coleta": "2026-12-20"}}
    cat = {S.id: S, "b": cat["b"], "c": cat["c"]}
    assert paradas(cat, estado, HOJE) == []  # falhou só hoje
    assert paradas(cat, estado, date(2026, 12, 22)) == ["bcb", "bis"]
    assert paradas(cat, estado | {"b": {"ultima_coleta": "2026-12-22"}}, date(2026, 12, 22)) == ["bcb"]


def test_paradas_inclui_o_que_nunca_foi_coletado():
    assert paradas({S.id: S}, {}, HOJE) == ["bcb"]
    assert paradas({S.id: S}, {S.id: {"ultima_coleta": None}}, HOJE) == ["bcb"]


@pytest.fixture
def fonte(monkeypatch):
    """Duas séries da fonte bcb, com leitor trocado por um de teste."""
    cat = {"a": replace(S, id="a"), "b": replace(S, id="b", licenca="confirmar"),
           "c": replace(S, id="c", licenca="somente_link"), "d": replace(S, id="d", fonte="bis")}
    pedidos, respostas = [], {}

    def ler(serie, hoje, buscar):
        pedidos.append(serie.id)
        r = respostas.get(serie.id, PONTOS)
        if isinstance(r, Exception):
            raise r
        return r

    monkeypatch.setitem(armazem.LEITORES, "bcb", ler)
    monkeypatch.setattr(armazem, "_esperar", lambda s: None)
    return cat, pedidos, respostas


def test_falha_nao_derruba_as_outras(fonte, tmp_path):
    cat, _, respostas = fonte
    respostas["a"] = FalhaDeRede("api: HTTP 503")
    assert coletar("bcb", cat, HOJE, tmp_path) == 1  # avisa, mas guarda o que deu certo
    assert ler_serie("b", tmp_path) == PONTOS
    estado = json.loads((tmp_path / "estado_bcb.json").read_text(encoding="utf-8"))
    assert estado["a"]["erro"] == "api: HTTP 503" and estado["b"]["erro"] is None
    assert estado["b"]["ultima_data"] == "2018-04-01" and estado["b"]["ultima_coleta"] == "2026-12-21"


def test_tudo_certo(fonte, tmp_path):
    assert coletar("bcb", fonte[0], HOJE, tmp_path) == 0


def test_tudo_falhou(fonte, tmp_path):
    cat, _, respostas = fonte
    respostas |= {"a": FalhaDeRede("x"), "b": KeyError("inesperado")}
    assert coletar("bcb", cat, HOJE, tmp_path) == 1


def test_erro_depois_de_sucesso_mantem_ultima_data(fonte, tmp_path):
    cat, _, respostas = fonte
    coletar("bcb", cat, HOJE, tmp_path)
    respostas["a"] = FalhaDeRede("x")
    coletar("bcb", cat, date(2026, 12, 22), tmp_path)
    a = json.loads((tmp_path / "estado_bcb.json").read_text(encoding="utf-8"))["a"]
    assert (a["ultima_data"], a["ultima_coleta"], a["erro"]) == ("2018-04-01", "2026-12-21", "x")


def test_somente_link_nao_coleta(fonte, tmp_path):
    cat, pedidos, _ = fonte
    coletar("bcb", cat, HOJE, tmp_path)
    assert sorted(pedidos) == ["a", "b"]


def test_publicar_pula_confirmar(fonte, tmp_path):
    cat, pedidos, _ = fonte
    coletar("bcb", cat, HOJE, tmp_path, publicar=True)
    assert pedidos == ["a"]


def test_varias_colunas(fonte, tmp_path):
    cat, _, respostas = fonte
    respostas["a"] = {"US": PONTOS, "BR": {"2026-11-01": 13.75}}
    coletar("bcb", cat, HOJE, tmp_path)
    assert ler_serie("a__BR", tmp_path) == {"2026-11-01": 13.75}
    estado = json.loads((tmp_path / "estado_bcb.json").read_text(encoding="utf-8"))
    assert estado["a"]["ultima_data"] == "2026-11-01"


def test_um_ponto_retirado_nao_congela_a_serie(tmp_path):
    gravar("x", PONTOS, S, HOJE, tmp_path)
    novos = {d: v for d, v in PONTOS.items() if d != "2014-03-01"} | {"2018-05-01": 1.0}
    assert gravar("x", novos, S, HOJE, tmp_path) is None
    assert ler_serie("x", tmp_path) == novos
    menos = {d: v for d, v in novos.items() if d not in ("2014-04-01", "2014-05-01")}
    assert "histórico" in gravar("x", menos, S, HOJE, tmp_path)


def test_janela_que_anda_e_recusada(tmp_path):
    """Perder o começo, mesmo um ponto por dia, apagaria o histórico aos poucos."""
    gravar("x", PONTOS, S, HOJE, tmp_path)
    assert "histórico" in gravar("x", dict(list(PONTOS.items())[1:]), S, HOJE, tmp_path)


def test_falha_passageira_se_recupera_na_segunda_rodada(fonte, monkeypatch, tmp_path):
    """O IBGE às vezes recusa um pedido e o aceita logo depois. Só a série que falhou é pedida de novo."""
    cat, pedidos, respostas = fonte
    respostas["a"] = FalhaDeRede("api: HTTP 403")
    esperas, buscas, original = [], [], armazem.LEITORES["bcb"]

    def ler(serie, hoje, buscar):
        buscas.append(buscar)
        return original(serie, hoje, buscar)

    def esperar(segundos):
        esperas.append(segundos)
        respostas["a"] = PONTOS

    monkeypatch.setitem(armazem.LEITORES, "bcb", ler)
    monkeypatch.setattr(armazem, "_esperar", esperar)
    assert coletar("bcb", cat, HOJE, tmp_path) == 0
    assert sorted(pedidos) == ["a", "a", "b"] and esperas == [armazem.PAUSA]
    assert buscas[-1] is not buscas[0]  # memória nova: a resposta ruim não é reaproveitada
    estado = json.loads((tmp_path / "estado_bcb.json").read_text(encoding="utf-8"))
    assert estado["a"]["erro"] is None and ler_serie("a", tmp_path) == PONTOS


def test_endereco_recusado_nao_e_tentado_de_novo(fonte, tmp_path):
    cat, pedidos, respostas = fonte
    respostas["a"] = Recusado("endereço não aprovado")
    assert coletar("bcb", cat, HOJE, tmp_path) == 1
    assert sorted(pedidos) == ["a", "b"]
