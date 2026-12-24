import json
import re
from pathlib import Path

import pytest

from painel.armazem import LEITORES
from painel.catalogo import carregar
from painel.construir import FONTES

IDS = """ibc_br icc icei ipca_mensal ipca_12m ipca_servicos ipca_difusao nucleo_ma_s nucleo_ma nucleo_ex2 nucleo_dp
selic_meta cdi selic_mensal m2_br concessoes credito_total credito_livre credito_direcionado credito_pib inadimplencia
spread primario juros_nominais dbgg dlsp dolar reservas dolar_mensal commodities_br conta_corrente idp
pib_tri industria_br bens_capital varejo servicos desocupacao rendimento focus_ipca12 bolsa_br
licencas_eua encomendas_eua industria_eua pib_euro exportacoes_china antecedente_eua antecedente_china antecedente_alemanha
nucleo_eua precos_euro juro_fed juro_bce juro_real_eua curva_eua juro_eua_3 juro_eua_5 juro_eua_10 juro_eua_20 m2_eua balanco_fed estresse_eua divida_eua_pib
desemprego_eua horas_eua dolar_global petroleo cobre commodities_mundo curva_br bancos_centrais""".split()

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


@pytest.mark.parametrize("id,no_fim_de_2026", [("inadimplencia", 5.1), ("rendimento", 3812), ("cobre", 13109)])
def test_faixa_deixa_subir_mas_pega_erro_de_unidade(id, no_fim_de_2026):
    assert 2 * no_fim_de_2026 <= carregar()[id].maximo < 10 * no_fim_de_2026


def test_cada_tema_tem_os_dois_lados():
    for t in TEMAS:
        assert {s.regiao for s in carregar().values() if s.tema == t} == {"brasil", "mundo"}, t


@pytest.mark.parametrize("campo,valor", [("licenca", "livre"), ("frequencia", "anual"), ("minimo", 1e12), ("id", "../x")])
def test_recusa_entrada_invalida(tmp_path, campo, valor):
    entrada = json.loads(Path("config/catalogo.json").read_text(encoding="utf-8"))[0]
    entrada[campo] = valor
    arq = tmp_path / "c.json"
    arq.write_text(json.dumps([entrada]), encoding="utf-8")
    with pytest.raises(ValueError):
        carregar(arq)


def test_series_da_ocde_citam_o_conjunto_de_dados():
    """Os termos da OCDE pedem o nome do conjunto e o endereço na atribuição."""
    ocde = [s for s in carregar().values() if s.fonte == "ocde"]
    assert len(ocde) == 7
    for s in ocde:
        assert re.fullmatch(r"OCDE, .+, https://data-explorer\.oecd\.org/", s.atribuicao), s.id


def test_nada_vem_do_fred():
    """Os termos do FRED proíbem guardar e redistribuir os dados sem autorização por escrito."""
    raiz = Path(__file__).parents[1]
    arquivos = [p for pasta in ("painel", "config", "site", ".github") for p in (raiz / pasta).rglob("*")
                if p.suffix in (".py", ".json", ".js", ".html", ".yml") and "dados" not in p.relative_to(raiz).parts]
    assert len(arquivos) > 30
    assert [p.name for p in arquivos if "fred" in p.read_text(encoding="utf-8").lower()] == []


def test_cada_fonte_tem_leitor_e_nome():
    usadas = {s.fonte for s in carregar().values()}
    assert usadas == set(LEITORES) == set(FONTES)
