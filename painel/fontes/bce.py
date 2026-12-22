from datetime import date

from painel import rede
from painel.catalogo import Serie
from painel.fontes import Pontos, sdmx


def ler(serie: Serie, hoje: date, buscar=rede.buscar) -> Pontos:
    corpo = buscar(f"https://data-api.ecb.europa.eu/service/data/{serie.codigo['chave']}",
                   {"startPeriod": "2000-01-01", "detail": "dataonly", "format": "csvdata"})
    return sdmx(corpo, hoje)
