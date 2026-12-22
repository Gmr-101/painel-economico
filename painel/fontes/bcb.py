from datetime import date

from painel import rede
from painel.catalogo import Serie
from painel.fontes import INICIO, Pontos, dia, fechar, json_lista, numero


def ler(serie: Serie, hoje: date, buscar=rede.buscar) -> Pontos:
    url = f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{serie.codigo['sgs']}/dados"
    if serie.frequencia == "diaria":  # o BCB aceita no máximo 10 anos por pedido
        janelas = [(date(ano, 1, 1), min(date(ano + 9, 12, 31), hoje)) for ano in range(INICIO.year, hoje.year + 1, 10)]
    else:  # sem datas, o BCB às vezes devolve um 304 vazio; antes de 2000 a hiperinflação distorce as faixas
        janelas = [(date(2000, 1, 1), hoje)]
    pedidos = [{"formato": "json", "dataInicial": f"{i:%d/%m/%Y}", "dataFinal": f"{f:%d/%m/%Y}"} for i, f in janelas]
    pontos = {}
    for params in pedidos:
        for x in json_lista(buscar(url, params)):
            d = dia(x.get("data"), "br")
            if d <= hoje and x.get("valor") not in (None, ""):
                pontos[d.isoformat()] = numero(x["valor"])
    return fechar(pontos)
