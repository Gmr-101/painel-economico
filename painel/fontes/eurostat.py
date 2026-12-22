import json
from datetime import date

from painel import rede
from painel.catalogo import Serie
from painel.fontes import DESDE, Pontos, RespostaInvalida, fechar, numero, periodo


def ler(serie: Serie, hoje: date, buscar=rede.buscar) -> Pontos:
    corpo = buscar("https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/" + serie.codigo["conjunto"],
                   serie.codigo["filtros"] | {"sinceTimePeriod": "2000"})
    try:
        r = json.loads(corpo)
        posicoes = r["dimension"]["time"]["category"]["index"]
        tamanhos = dict(zip(r["id"], r["size"], strict=True))
        if any(n != 1 for nome, n in tamanhos.items() if nome != "time") or tamanhos["time"] != len(posicoes):
            raise RespostaInvalida("mais de uma série na resposta")
        valores = {t: r["value"].get(str(i)) for t, i in posicoes.items()}
    except (ValueError, KeyError, TypeError, AttributeError):
        raise RespostaInvalida("JSON em formato inesperado") from None
    return fechar({d.isoformat(): numero(v) for t, v in valores.items()
                   if v is not None and DESDE <= (d := periodo(t)) <= hoje})
