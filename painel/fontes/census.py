import csv
import re
from datetime import date

from painel import rede
from painel.catalogo import Serie
from painel.fontes import DESDE, Pontos, RespostaInvalida, abrir_zip, dia, fechar, numero

MESES = {m: i for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}


def _blocos(texto: str) -> dict[str, list[dict]]:
    """O arquivo traz várias tabelas, cada uma com um título, separadas por linhas vazias."""
    saida = {}
    for bloco in re.split(r"\n\s*\n", texto.replace("\r", "")):
        titulo, _, resto = bloco.strip().partition("\n")
        saida[titulo.strip()] = list(csv.DictReader(resto.split("\n")))
    return saida


def _mes(texto: str) -> str:
    m, a = texto.split("-")
    return dia(f"{a}-{MESES[m]:02d}-01").isoformat()


def ler(serie: Serie, hoje: date, buscar=rede.buscar) -> Pontos:
    """Total do país, com ajuste sazonal."""
    c = serie.codigo
    corpo = buscar("https://www.census.gov/econ_getzippedfile/", {"programCode": c["programa"]})
    textos = [v for n, v in abrir_zip(corpo).items() if n.endswith(".csv")]
    try:
        b = _blocos(textos[0].decode("latin-1"))
        [categoria] = [x["cat_idx"] for x in b["CATEGORIES"] if x["cat_code"] == c["categoria"]]
        [tipo] = [x["dt_idx"] for x in b["DATA TYPES"] if x["dt_code"] == c["tipo"]]
        [pais] = [x["geo_idx"] for x in b["GEO LEVELS"] if x["geo_code"] == "US"]
        meses = {x["per_idx"]: _mes(x["per_name"]) for x in b["TIME PERIODS"]}
        lidos = [(meses[x["per_idx"]], x["val"]) for x in b["DATA"]
                 if (x["cat_idx"], x["dt_idx"], x["geo_idx"], x["is_adj"]) == (categoria, tipo, pais, "1")]
    except (IndexError, KeyError, ValueError, TypeError, AttributeError, csv.Error):
        raise RespostaInvalida("arquivo do Census em formato inesperado") from None
    return fechar({d: numero(v) for d, v in lidos
                   if DESDE.isoformat() <= d <= hoje.isoformat() and not re.fullmatch(r"\([A-Z]+\)", v or "")})
