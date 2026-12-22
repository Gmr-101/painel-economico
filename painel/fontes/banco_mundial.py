import re
from xml.etree import ElementTree
from datetime import date

from painel import rede
from painel.catalogo import Serie
from painel.fontes import DESDE, Pontos, RespostaInvalida, abrir_zip, fechar, numero, periodo

PAGINA = "https://www.worldbank.org/en/research/commodity-markets"
ARQUIVO = re.compile(r"https://thedocs\.worldbank\.org/en/doc/[\w-]+/related/CMO-Historical-Data-Monthly\.xlsx", re.ASCII)
P = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


def _xml(corpo: bytes):
    if b"<!DOCTYPE" in corpo or b"<!ENTITY" in corpo:
        raise RespostaInvalida("planilha com conteúdo não permitido")
    return ElementTree.fromstring(corpo)


def _linhas(corpo: bytes, aba: str) -> list[dict[str, str]]:
    """Linhas da aba, cada uma como {letra da coluna: texto}."""
    z = abrir_zip(corpo)
    [rid] = [s.get(R) for s in _xml(z["xl/workbook.xml"]).iter(P + "sheet") if s.get("name") == aba]
    [alvo] = [r.get("Target") for r in _xml(z["xl/_rels/workbook.xml.rels"]) if r.get("Id") == rid]
    textos = ["".join(t.text or "" for t in si.iter(P + "t")) for si in _xml(z["xl/sharedStrings.xml"]).iter(P + "si")]
    saida = []
    for linha in _xml(z["xl/" + alvo]).iter(P + "row"):
        celulas = {}
        for c in linha.iter(P + "c"):
            v = c.findtext(P + "v")
            if v is not None:
                celulas[re.sub(r"\d", "", c.get("r"))] = textos[int(v)] if c.get("t") == "s" else v
        saida.append(celulas)
    return saida


def ler(serie: Serie, hoje: date, buscar=rede.buscar) -> Pontos:
    """O endereço da planilha muda, por isso é lido na página; só vale se estiver na lista aprovada."""
    achado = ARQUIVO.search(buscar(PAGINA).decode("utf-8", errors="replace"))
    if not achado:
        raise RespostaInvalida("a página não traz a planilha esperada")
    corpo = buscar(achado[0])
    try:
        linhas = _linhas(corpo, serie.codigo["aba"])
        [coluna] = [k for x in linhas for k, v in x.items() if v.strip() == serie.codigo["coluna"]]
    except (KeyError, ValueError, IndexError, TypeError, ElementTree.ParseError):
        raise RespostaInvalida("planilha em formato inesperado") from None
    pontos: Pontos = {}
    for x in linhas:
        m = re.fullmatch(r"(\d{4})M(\d\d)", x.get("A", ""), re.ASCII)
        if m and x.get(coluna, "…") not in ("…", "..", "") and DESDE <= (d := periodo(f"{m[1]}-{m[2]}")) <= hoje:
            pontos[d.isoformat()] = numero(x[coluna])
    return fechar(pontos)
