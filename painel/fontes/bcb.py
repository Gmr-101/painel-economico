from datetime import date

from painel import rede
from painel.catalogo import Serie
from painel.fontes import INICIO, Pontos, dia, fechar, json_lista, numero


def ler(serie: Serie, hoje: date, buscar=rede.buscar) -> Pontos:
    url = f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{serie.codigo['sgs']}/dados"
    pedidos = [{"formato": "json"}]
    if serie.frequencia == "diaria":  # o BCB aceita no máximo 10 anos por pedido
        pedidos = []
        for ano in range(INICIO.year, hoje.year + 1, 10):
            fim = min(date(ano + 9, 12, 31), hoje)
            pedidos.append({"formato": "json", "dataInicial": f"01/01/{ano}", "dataFinal": f"{fim:%d/%m/%Y}"})
    pontos = {}
    for params in pedidos:
        for x in json_lista(buscar(url, params)):
            d = dia(x.get("data"), "br")
            if d <= hoje and x.get("valor") not in (None, ""):
                pontos[d.isoformat()] = numero(x["valor"])
    return fechar(pontos)
