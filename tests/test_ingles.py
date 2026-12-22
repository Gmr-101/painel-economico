"""Todo texto que aparece no site precisa de versão em inglês antes de sair."""

import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

import pytest

from painel.catalogo import carregar
from painel.construir import FONTES, construir
from painel.curvas import PAISES

RAIZ = Path(__file__).parent.parent
EN = json.loads((RAIZ / "site/textos/en.json").read_text(encoding="utf-8"))
PAGINAS = sorted((RAIZ / "site").glob("*.html"))
IGUAIS = {"PT", "EN", "R$", "US$"}  # rótulos dos botões


def faltam(textos):
    return sorted({t for t in textos if t} - EN.keys() - IGUAIS)


def test_catalogo_em_ingles():
    assert faltam(x for s in carregar().values() for x in (s.nome, s.unidade, s.explicacao, s.por_que_importa)) == []


def test_nomes_calculados_em_ingles(tmp_path):
    k = lambda i: f"{2020 + i // 12}-{i % 12 + 1:02d}-01"
    construir(carregar(), lambda id: {k(i): 50.0 + i for i in range(84)}, date(2026, 12, 21), tmp_path)
    ler = lambda n: json.loads((tmp_path / n).read_text(encoding="utf-8"))
    inicio = ler("inicio.json")
    itens = [x for r in inicio["regioes"].values() for g in ("sinais", "fatos", "pressoes") for x in r[g]] + inicio["canais"]
    textos = [x["nome"] for x in itens] + [x.get("unidade") for x in itens] + [c["nome"] for c in ler("curvas.json")]
    textos += [json.loads(a.read_text(encoding="utf-8")).get("usd", {}).get("unidade") for a in (tmp_path / "series").glob("*.json")]
    resumos = ["Predominam melhoras", "Predominam pioras", "Sinais mistos", "Dados insuficientes"]
    assert len(itens) > 30 and faltam(textos + resumos + list(PAISES.values()) + list(FONTES.values())) == []


class Textos(HTMLParser):
    def __init__(self):
        super().__init__()
        self.achados, self.fora = [], 0

    def handle_starttag(self, marca, atributos):
        a = dict(atributos)
        if marca == "p" and "lang" in a:
            self.fora = 1
        self.achados += [a[k] for k in ("aria-label", "title") if a.get(k)]
        if a.get("name") == "description":
            self.achados.append(a["content"])

    def handle_endtag(self, marca):
        if marca == "p":
            self.fora = 0

    def handle_data(self, texto):
        if not self.fora:
            self.achados.append(" ".join(texto.split()))


@pytest.mark.parametrize("pagina", PAGINAS, ids=lambda p: p.name)
def test_pagina_em_ingles(pagina):
    p = Textos()
    p.feed(pagina.read_text(encoding="utf-8"))
    assert len(p.achados) > 10 and faltam(p.achados) == []


def test_textos_dos_scripts_em_ingles():
    codigo = "\n".join(a.read_text(encoding="utf-8") for a in (RAIZ / "site/js").glob("*.js"))
    usados = re.findall(r'\bt\("([^"]+)"', codigo)
    assert len(usados) > 100 and faltam(usados) == []


def test_traducao_guarda_os_mesmos_espacos_para_valores():
    campos = lambda t: sorted(re.findall(r"\{\w+\}", t))
    assert [p for p, e in EN.items() if campos(p) != campos(e) or not e.strip()] == []


def test_toda_pagina_tem_os_mesmos_ajustes():
    blocos = {re.search(r'<div class="ajustes">.*?\n  </div>\n', p.read_text(encoding="utf-8"), re.S)[0] for p in PAGINAS}
    assert len(blocos) == 1
    bloco = blocos.pop()
    assert bloco.count("data-opcao=") == 4 and bloco.count("<svg") == 2 and "Cores" not in bloco
