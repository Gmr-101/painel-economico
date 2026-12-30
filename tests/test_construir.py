import json
from dataclasses import replace
from datetime import date

import pytest

from painel.catalogo import carregar
from painel.construir import construir
from painel.mensal import chave

HOJE = date(2026, 12, 21)


DIARIAS = {s.id for s in carregar().values() if s.frequencia == "diaria"}


def pontos(id):
    """48 meses até dezembro de 2026, subindo devagar. As diárias têm também dados no fim de novembro e em 18 de dezembro."""
    k1 = chave("2026-12")
    meses = {f"{k // 12}-{k % 12 + 1:02d}-01": 100.0 + (k - k1) / 10 for k in range(k1 - 47, k1 + 1)}
    recentes = {"2026-11-30": 99.9, "2026-12-18": 100.0} if id.split("__")[0] in DIARIAS else {}
    return dict(sorted((meses | recentes).items()))


@pytest.fixture
def montar(tmp_path):
    def f(dados=pontos, n=[0], **licencas):
        cat = {i: replace(s, licenca=licencas.get(i, "citar")) for i, s in carregar().items()}
        n[0] += 1
        pasta = tmp_path / str(n[0])
        construir(cat, dados, HOJE, pasta)
        return {str(a.relative_to(pasta)).replace("\\", "/"): a.read_text(encoding="utf-8") for a in pasta.rglob("*.json")}
    return f


def test_arquivos(montar):
    a = montar()
    assert {"inicio.json", "temas.json", "curvas.json", "bancos_centrais.json", "comparacao.json",
            "series/ibc_br.json"} <= set(a)


def test_inicio(montar):
    d = json.loads(montar()["inicio.json"])
    assert d["atualizado"] == "2026-12-21"
    br = d["regioes"]["brasil"]
    assert len(br["sinais"]) == 9 and br["validos"] == 9
    assert br["melhorando"] == sum(s["direcao"] == 1 for s in br["sinais"])
    assert set(br["sinais"][0]) == {"id", "nome", "regra", "direcao", "data", "atrasado", "publicado", "mini", "series"}
    assert len(br["pressoes"]) == 5 and len(br["fatos"]) == 3
    assert {c["id"] for c in d["canais"]} == {"dolar", "diferencial", "commodities_usd", "china"}


def test_licenca_nao_confirmada_nao_publica_valores(montar):
    for licenca in ("somente_link", "confirmar"):
        a = montar(icc=licenca)
        s = json.loads(a["series/icc.json"])
        assert s["datas"] == [] and s["valores"] == [] and s["publicavel"] is False
        sinal = next(x for x in json.loads(a["inicio.json"])["regioes"]["brasil"]["sinais"] if x["id"] == "icc")
        assert sinal["direcao"] is None and sinal["mini"] == [] and sinal["publicado"] is False
        assert json.loads(a["inicio.json"])["regioes"]["brasil"]["validos"] == 8


def test_nenhum_valor_escapa_por_outro_arquivo(montar):
    a = montar(bancos_centrais="confirmar", juro_eua_5="confirmar", dbgg="confirmar", industria_eua="somente_link")
    assert json.loads(a["bancos_centrais.json"]) == []
    eua = next(c for c in json.loads(a["curvas.json"]) if c["id"] == "eua")
    assert next(p for p in eua["pontos"] if p["prazo"] == 5)["hoje"] is None
    r = json.loads(a["inicio.json"])["regioes"]
    assert next(p for p in r["brasil"]["pressoes"] if p["id"] == "divida_br")["valor"] is None
    assert next(f for f in r["mundo"]["fatos"] if f["serie"] == "industria_eua")["valor"] is None


def test_sinal_atrasado_aparece_mas_nao_conta(montar):
    velho = lambda id: {d: v for d, v in pontos(id).items() if d < "2026-06"} if id == "horas_eua" else pontos(id)
    m = json.loads(montar(velho)["inicio.json"])["regioes"]["mundo"]
    s = next(x for x in m["sinais"] if x["id"] == "horas_eua")
    assert s["atrasado"] is True and s["direcao"] is not None and m["validos"] == 8


def test_sinal_diario_parado_ha_semanas_nao_conta(montar):
    parado = lambda id: {d: v for d, v in pontos(id).items() if d < "2026-12"} if id == "estresse_eua" else pontos(id)
    m = json.loads(montar(parado)["inicio.json"])["regioes"]["mundo"]
    assert next(x for x in m["sinais"] if x["id"] == "estresse_eua")["atrasado"] is True and m["validos"] == 8


def test_parcial(montar):
    assert json.loads(montar()["inicio.json"])["regioes"]["mundo"]["parcial"] is True
    ate_nov = lambda id: {d: v for d, v in pontos(id).items() if d < "2026-12"}
    m = json.loads(montar(ate_nov)["inicio.json"])["regioes"]["mundo"]
    dolar = next(x for x in m["sinais"] if x["id"] == "dolar_global")
    assert dolar["atrasado"] is False and dolar["data"] == "2026-11" and m["parcial"] is False


def test_linha_do_sinal_mostra_so_os_meses_que_a_regra_compara(montar):
    """Três meses recentes contra três meses, seis meses antes: uma linha maior pode subir ao lado de "piorando"."""
    d = json.loads(montar()["inicio.json"])
    assert {len(s["mini"]) for r in d["regioes"].values() for s in r["sinais"]} == {9}
    assert {len(c["mini"]) for c in d["canais"]} == {36}


def test_canal_com_mes_incompleto_e_marcado(montar):
    canais = lambda a: {c["id"]: c["parcial"] for c in json.loads(a["inicio.json"])["canais"]}
    assert canais(montar()) == {"dolar": True, "diferencial": False, "commodities_usd": False, "china": False}
    ate_nov = lambda id: {d: v for d, v in pontos(id).items() if d < "2026-12"}
    assert canais(montar(ate_nov))["dolar"] is False


def test_repetir_da_o_mesmo_resultado(montar):
    assert montar() == montar()


def test_series_e_temas(montar):
    a = montar()
    s = json.loads(a["series/ibc_br.json"])
    assert s["ultima"] == "2026-12-01" and len(s["datas"]) == len(s["valores"]) == 48
    assert s["proxima"] == "2027-03-22"  # período de janeiro termina em 31/01, mais 50 dias
    t = json.loads(a["temas.json"])
    assert "ibc_br" in t["atividade"]["brasil"] and "industria_eua" in t["atividade"]["mundo"]
    assert "curva_br" not in t["juros"]["brasil"] and "bancos_centrais" not in t["juros"]["mundo"]


def test_tema_mostra_primeiro_o_que_entra_nos_sinais(montar):
    t = json.loads(montar()["temas.json"])
    assert t["atividade"]["mundo"] == ["licencas_eua", "encomendas_eua", "antecedente_china", "antecedente_alemanha",
                                       "industria_eua", "pib_euro", "exportacoes_china", "antecedente_eua"]
    assert t["juros"]["brasil"] == ["selic_mensal", "selic_meta", "cdi"]
    assert t["fiscal"]["brasil"] == ["primario", "juros_nominais", "dbgg", "dlsp"]  # nenhum sinal: ordem do catálogo


def test_arquivo_antigo_some(tmp_path):
    (tmp_path / "series").mkdir()
    (tmp_path / "series" / "extinta.json").write_text("{}")
    construir(carregar(), pontos, HOJE, tmp_path)
    assert not (tmp_path / "series" / "extinta.json").exists()


def test_nao_apaga_a_pasta(tmp_path, monkeypatch):
    """O OneDrive bloqueia a remoção da pasta; só os arquivos sobrando podem ser apagados."""
    def bloqueado(*a, **k):
        raise PermissionError
    construir(carregar(), pontos, HOJE, tmp_path)
    monkeypatch.setattr("os.rmdir", bloqueado)
    construir(carregar(), pontos, HOJE, tmp_path)


def test_serie_sem_licenca_fica_fora_da_lista_de_temas(montar):
    """Sem valores para mostrar, ela só aparece em Método; volta sozinha quando a licença for confirmada."""
    brasil = lambda **licenca: json.loads(montar(**licenca)["temas.json"])["atividade"]["brasil"]
    assert "icc" in brasil()
    assert "icc" not in brasil(icc="confirmar") and "ibc_br" in brasil(icc="confirmar")


def test_fontes_lista_todas_as_series(montar):
    f = json.loads(montar(icc="confirmar")["fontes.json"])
    assert len(f) == len(carregar())
    icc = next(x for x in f if x["id"] == "icc")
    assert set(icc) == {"id", "nome", "regiao", "tema", "atribuicao", "link", "publicavel"} and icc["publicavel"] is False


def test_ultimo_ponto_do_historico_e_a_contagem_do_topo(montar):
    """Um sinal com demora de um mês ainda não teria dezembro; o ponto do mês atual usa o que já saiu."""
    ate_out = lambda id: {d: v for d, v in pontos(id).items() if d < "2026-11"} if id == "m2_br" else pontos(id)
    br = json.loads(montar(ate_out)["inicio.json"])["regioes"]["brasil"]
    assert br["historico"][-1] == ["2026-12", br["melhorando"], br["piorando"], br["validos"]]
    assert br["historico"][-2][0] == "2026-11"


def test_falha_de_coleta_aparece(tmp_path):
    cat = carregar()
    estado = {i: {"ultima_coleta": "2026-12-21", "ultima_data": "2026-12-01", "erro": None} for i in cat}
    estado["dolar"] = {"ultima_coleta": "2026-12-10", "ultima_data": "2026-12-09", "erro": "texto de fora"}
    del estado["industria_eua"]
    construir(cat, pontos, HOJE, tmp_path, estado)
    falhas = json.loads((tmp_path / "inicio.json").read_text(encoding="utf-8"))["falhas"]
    assert falhas == [{"fonte": "Banco Central do Brasil", "series": 1, "desde": "2026-12-10"},
                      {"fonte": "OCDE", "series": 1, "desde": None}]
    dolar = json.loads((tmp_path / "series" / "dolar.json").read_text(encoding="utf-8"))
    assert (dolar["coletado"], dolar["falhou"]) == ("2026-12-10", True)
    assert not any("texto de fora" in a.read_text(encoding="utf-8") for a in tmp_path.rglob("*.json"))


def test_sem_falhas(tmp_path):
    cat = carregar()
    construir(cat, pontos, HOJE, tmp_path, {i: {"ultima_coleta": "2026-12-21", "erro": None} for i in cat})
    assert json.loads((tmp_path / "inicio.json").read_text(encoding="utf-8"))["falhas"] == []


def test_dia_sem_coleta_nao_e_falha(tmp_path):
    """Montar o site no dia seguinte não quer dizer que as fontes falharam; a data mostrada é a da coleta."""
    cat = carregar()
    construir(cat, pontos, HOJE, tmp_path, {i: {"ultima_coleta": "2026-12-20", "erro": None} for i in cat})
    d = json.loads((tmp_path / "inicio.json").read_text(encoding="utf-8"))
    assert d["falhas"] == [] and d["atualizado"] == "2026-12-20"


def test_todas_as_fontes_com_erro_aparecem(tmp_path):
    cat = carregar()
    construir(cat, pontos, HOJE, tmp_path, {i: {"ultima_coleta": "2026-12-20", "erro": "x"} for i in cat})
    d = json.loads((tmp_path / "inicio.json").read_text(encoding="utf-8"))
    assert len(d["falhas"]) == 13 and d["atualizado"] == "2026-12-20"


CONVERTIDAS = {"bolsa_br": "índice em US$", "commodities_br": "índice em US$", "m2_br": "US$ mil",
               **dict.fromkeys(("concessoes", "credito_total", "credito_livre", "credito_direcionado"), "US$ milhões")}


def test_dolar_usa_a_media_de_cada_mes(montar):
    cambio = {"2026-09-01": 5.0, "2026-10-01": 4.0}
    reais = {"2026-08-01": 100.0, "2026-09-01": 100.0, "2026-10-01": 100.0, "2026-11-01": 100.0}
    a = montar(lambda id: cambio if id == "dolar_mensal" else reais if id in CONVERTIDAS else pontos(id))
    for id, unidade in CONVERTIDAS.items():
        s = json.loads(a[f"series/{id}.json"])
        assert s["usd"] == {"unidade": unidade, "datas": ["2026-09-01", "2026-10-01"], "valores": [20.0, 25.0], "ultima": "2026-10-01"}
        assert len(s["valores"]) == 4 and s["ultima"] == "2026-11-01"


def test_so_as_sete_series_em_reais_tem_dolar(montar):
    a = montar()
    com = {json.loads(t)["id"] for n, t in a.items() if n.startswith("series/") and "usd" in json.loads(t)}
    assert com == set(CONVERTIDAS)


def test_sem_licenca_ou_sem_cambio_nao_ha_dolar(montar):
    assert "usd" not in json.loads(montar(m2_br="confirmar")["series/m2_br.json"])
    assert "usd" not in json.loads(montar(dolar_mensal="confirmar")["series/m2_br.json"])


def test_cartas_ficam_fora_dos_sinais(montar):
    a = montar()
    assert json.loads(a["cartas.json"])[-1]["gestora"] and "Kinea" not in a["inicio.json"]
