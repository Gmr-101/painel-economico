import json
import re

import pytest

from painel.catalogo import carregar

IDS = """ibc_br icc icei ipca_mensal ipca_12m ipca_servicos ipca_difusao nucleo_ma_s nucleo_ma nucleo_ex2 nucleo_dp
selic_meta cdi selic_mensal m2_br concessoes credito_total credito_livre credito_direcionado credito_pib inadimplencia
spread primario juros_nominais dbgg dlsp dolar reservas dolar_mensal commodities_br conta_corrente idp
pib_tri industria_br bens_capital varejo servicos desocupacao rendimento focus_ipca12 bolsa_br
permit neworder indpro clvmeurscab1gqea19 xtexva01cnm667s usalolitoaastsam chnlolitoaastsam deulolitoaastsam
cpilfesl cp0000ez19m086nest fedfunds ecbdfr dfii10 t10y2y dgs3 dgs5 dgs10 dgs20 m2sl walcl nfci gfdegdq188s
unrate icsa dtwexbgs dcoilbrenteu pcoppusdm pallfnfindexm curva_br bancos_centrais""".split()

TEMAS = {"atividade", "inflacao", "juros", "credito", "fiscal", "trabalho", "cambio"}


def test_tem_todas_as_series():
    assert sorted(carregar()) == sorted(IDS)


def test_campos_coerentes():
    for s in carregar().values():
        assert re.fullmatch(r"[a-z0-9_]+", s.id)
        assert s.minimo < s.maximo, s.id
        assert s.regiao in ("brasil", "mundo") and s.tema in TEMAS, s.id
        assert s.explicacao and s.por_que_importa and s.nome and s.unidade and s.link.startswith("https://"), s.id
        assert s.atribuicao, s.id


def test_cada_tema_tem_os_dois_lados():
    for t in TEMAS:
        assert {s.regiao for s in carregar().values() if s.tema == t} == {"brasil", "mundo"}, t


@pytest.mark.parametrize("campo,valor", [("licenca", "livre"), ("frequencia", "anual"), ("minimo", 1e12), ("id", "../x")])
def test_recusa_entrada_invalida(tmp_path, campo, valor):
    entrada = json.loads((__import__("pathlib").Path("config/catalogo.json")).read_text(encoding="utf-8"))[0]
    entrada[campo] = valor
    arq = tmp_path / "c.json"
    arq.write_text(json.dumps([entrada]), encoding="utf-8")
    with pytest.raises(ValueError):
        carregar(arq)


def test_series_da_ocde_citam_o_conjunto_de_dados():
    """Os termos da OCDE pedem o nome do conjunto e o endereço na atribuição."""
    ocde = [s for s in carregar().values() if "OCDE" in s.atribuicao]
    assert len(ocde) == 5
    for s in ocde:
        assert "Main Economic Indicators: " in s.atribuicao and "https://data-explorer.oecd.org/" in s.atribuicao
        assert s.codigo["fred"] in s.atribuicao
