from datetime import date

from painel import rede
from painel.catalogo import Serie
from painel.fontes import DESDE, Pontos, dia, fechar, numero, tabela


def ler(serie: Serie, hoje: date, buscar=rede.buscar) -> Pontos:
    coluna = serie.codigo["coluna"]
    linhas = tabela(buscar("https://www.financialresearch.gov/financial-stress-index/data/fsi.csv"), "Date", coluna)
    return fechar({x["Date"]: numero(x[coluna]) for x in linhas if x[coluna] and DESDE <= dia(x["Date"]) <= hoje})
