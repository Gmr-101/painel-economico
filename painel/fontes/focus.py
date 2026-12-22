from datetime import date

from painel import rede
from painel.catalogo import Serie
from painel.fontes import Pontos, dia, fechar, json_lista, numero

URL = "https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoInflacao12Meses"


def ler(serie: Serie, hoje: date, buscar=rede.buscar) -> Pontos:
    indicador = serie.codigo["indicador"]
    corpo = buscar(URL, {
        "$format": "json",
        "$filter": f"Indicador eq '{indicador}' and Suavizada eq 'S' and baseCalculo eq 0",
        "$select": "Indicador,Data,Suavizada,Mediana,baseCalculo",
    })
    return fechar({
        dia(x.get("Data")).isoformat(): numero(x.get("Mediana"))
        for x in json_lista(corpo, "value")
        if (x.get("Indicador"), x.get("Suavizada"), x.get("baseCalculo")) == (indicador, "S", 0)
        and dia(x.get("Data")) <= hoje
    })
