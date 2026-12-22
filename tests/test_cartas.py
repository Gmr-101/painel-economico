import copy
import json

import pytest

from painel.cartas import PASTA, carregar

MODELO = json.loads((PASTA / "2026-10-kinea-sigma.json").read_text(encoding="utf-8"))


def gravar(pasta, nome="2026-10-kinea-sigma.json", **mudancas):
    c = copy.deepcopy(MODELO) | mudancas
    (pasta / nome).write_text(json.dumps(c, ensure_ascii=False), encoding="utf-8")


def test_cartas_do_projeto_sao_validas():
    assert [c for c in carregar() if c["gestora"] == "Kinea"]


def test_mais_recente_primeiro_e_mudanca_por_fundo(tmp_path):
    gravar(tmp_path)
    gravar(tmp_path, "2026-11-kinea-sigma.json", mes="2026-11", brasil="neutro")
    gravar(tmp_path, "2026-11-outra-casa-fundo-x.json", mes="2026-11", gestora="Outra Casa", fundo="Fundo X")
    nova, outra, velha = carregar(tmp_path)
    assert nova["antes"] == {"mes": "2026-10", "brasil": "negativo", "mundo": "cauteloso"}
    assert outra["antes"] is None and velha["antes"] is None


@pytest.mark.parametrize("mudanca", [
    {"link": "http://kinea.com.br/x.pdf"}, {"link": "javascript:alert(1)"}, {"brasil": "ótimo"}, {"mes": "2026-13"}, {"mes": "2026-09"},
    {"resumo": {"pt": "só português"}}, {"resumo": {"pt": "", "en": "x"}}, {"resumo": {"pt": "x" * 701, "en": "x"}},
    {"leitura": {"pt": "Disse “isto”.", "en": "x"}}, {"temas": []}, {"extra": 1}, {"lida_em": "ontem"},
    {"temas": [{"tema": {"pt": "a", "en": "a"}, "sentimento": "negativo", "posicao": {"pt": "a", "en": "a"}, "pagina": 0}]},
])
def test_ficha_errada_nao_sai(tmp_path, mudanca):
    gravar(tmp_path, **mudanca)
    with pytest.raises(ValueError, match="2026-10-kinea-sigma"):
        carregar(tmp_path)


def test_sem_cartas(tmp_path):
    assert carregar(tmp_path) == []


def test_carta_da_casa_toda_que_so_fala_de_um_lado_e_nao_tem_paginas(tmp_path):
    temas = [t | {"pagina": None} for t in MODELO["temas"]]
    gravar(tmp_path, fundo="", brasil="sem_opiniao", temas=temas)
    assert carregar(tmp_path)[0]["brasil"] == "sem_opiniao"


@pytest.mark.parametrize("mudanca", [
    {"brasil": "sem_opiniao", "mundo": "sem_opiniao"}, {"gestora": ""},
    {"temas": [MODELO["temas"][0] | {"sentimento": "sem_opiniao"}]},
    {"temas": [MODELO["temas"][0], MODELO["temas"][1] | {"pagina": None}]},
])
def test_excecoes_tem_limite(tmp_path, mudanca):
    gravar(tmp_path, **mudanca)
    with pytest.raises(ValueError, match="2026-10-kinea-sigma"):
        carregar(tmp_path)
