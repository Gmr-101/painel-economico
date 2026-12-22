import json
from datetime import date

from painel import rede
from painel.catalogo import Serie
from painel.fontes import Pontos, RespostaInvalida, dia, fechar, numero


def ler(serie: Serie, hoje: date, buscar=rede.buscar) -> Pontos:
    """Sem cadastro, o BLS entrega 10 anos por pedido e aceita 25 pedidos por dia."""
    codigo = serie.codigo["bls"]
    pontos: Pontos = {}
    for ano in range(2000, hoje.year + 1, 10):
        corpo = buscar(f"https://api.bls.gov/publicAPI/v2/timeseries/data/{codigo}",
                       {"startyear": str(ano), "endyear": str(min(ano + 9, hoje.year))})
        try:
            r = json.loads(corpo)
            if r["status"] != "REQUEST_SUCCEEDED":
                cheio = "daily threshold" in str(r.get("message"))
                raise RespostaInvalida("limite diário de pedidos do BLS atingido" if cheio else "o BLS não atendeu o pedido")
            [unica] = r["Results"]["series"]
            if unica["seriesID"] != codigo:
                raise RespostaInvalida("série diferente da pedida")
            lidos = [(f"{x['year']}-{x['period'][1:]}-01", x["value"]) for x in unica["data"]
                     if x["period"] != "M13" and x["value"] != "-"]
        except (ValueError, KeyError, TypeError):
            raise RespostaInvalida("JSON em formato inesperado") from None
        janela = {d: numero(v) for d, v in lidos if dia(d) <= hoje}
        # em janeiro de um ano que abre uma década ainda não há dados
        if janela or ano < hoje.year:
            pontos |= fechar(janela)
    return fechar(pontos)
