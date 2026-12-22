from datetime import date

from painel import rede
from painel.catalogo import Serie
from painel.fontes import DESDE, Pontos, RespostaInvalida, dia, fechar, numero, tabela

URL = "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/all/all"


def _dia(texto) -> date:
    try:
        m, d, a = texto.split("/")
    except (ValueError, AttributeError):
        raise RespostaInvalida("data em formato inesperado") from None
    return dia(f"{a}-{m}-{d}")


def ler(serie: Serie, hoje: date, buscar=rede.buscar) -> Pontos:
    """Um prazo da curva ou a diferença entre dois."""
    coluna, menos = serie.codigo["coluna"], serie.codigo.get("menos")
    linhas = tabela(buscar(URL, {"type": serie.codigo["tipo"], "_format": "csv"}), "Date", coluna, *([menos] if menos else []))
    pontos: Pontos = {}
    for x in linhas:
        d = _dia(x["Date"])
        if not x[coluna] or (menos and not x[menos]) or not DESDE <= d <= hoje:
            continue
        pontos[d.isoformat()] = round(numero(x[coluna]) - numero(x[menos]), 2) if menos else numero(x[coluna])
    return fechar(pontos)
