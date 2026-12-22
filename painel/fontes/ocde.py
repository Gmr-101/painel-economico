from datetime import date

from painel import rede
from painel.catalogo import Serie
from painel.fontes import Pontos, sdmx


def ler(serie: Serie, hoje: date, buscar=rede.buscar) -> Pontos:
    c = serie.codigo
    corpo = buscar(f"https://sdmx.oecd.org/public/rest/data/{c['conjunto']},/{c['chave']}",
                   {"startPeriod": "2000-01", "format": "csvfile"})
    return sdmx(corpo, hoje, c.get("divisor", 1))
