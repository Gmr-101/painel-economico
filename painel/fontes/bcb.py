from datetime import date, timedelta

from painel import rede
from painel.catalogo import Serie
from painel.fontes import INICIO, Pontos, dia, fechar, json_lista, numero


def _janela(url: str, inicio: date, fim: date, buscar) -> bytes:
    return buscar(url, {"formato": "json", "dataInicial": f"{inicio:%d/%m/%Y}", "dataFinal": f"{fim:%d/%m/%Y}"})


def ler(serie: Serie, hoje: date, buscar=rede.buscar) -> Pontos:
    url = f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{serie.codigo['sgs']}/dados"
    if serie.frequencia == "diaria":  # o BCB aceita no máximo 10 anos por pedido
        janelas = [(date(ano, 1, 1), min(date(ano + 9, 12, 31), hoje)) for ano in range(INICIO.year, hoje.year + 1, 10)]
    else:  # antes de 2000 a hiperinflação distorce as faixas
        janelas = [(date(2000, 1, 1), hoje)]
    pontos = {}
    for inicio, fim in janelas:
        try:
            corpo = _janela(url, inicio, fim, buscar)
        except rede.SemConteudo:  # o BCB guarda o vazio por 15 minutos para estas datas; com outras, responde
            corpo = _janela(url, inicio - timedelta(days=1), fim, buscar)
        for x in json_lista(corpo):
            d = dia(x.get("data"), "br")
            if inicio <= d <= hoje and x.get("valor") not in (None, ""):
                pontos[d.isoformat()] = numero(x["valor"])
    return fechar(pontos)
