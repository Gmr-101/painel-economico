import os
from datetime import date

from painel import rede
from painel.catalogo import Serie
from painel.fontes import Pontos, dia, fechar, json_lista, numero


def ler(serie: Serie, hoje: date, buscar=rede.buscar) -> Pontos:
    corpo = buscar("https://api.stlouisfed.org/fred/series/observations", {
        "series_id": serie.codigo["fred"],
        "api_key": os.environ["FRED_API_KEY"],
        "file_type": "json",
        "observation_start": "2000-01-01",
    })
    return fechar({
        dia(x.get("date")).isoformat(): numero(x.get("value"))
        for x in json_lista(corpo, "observations")
        if x.get("value") != "." and dia(x.get("date")) <= hoje
    })
