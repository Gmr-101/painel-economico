import csv
import io
from collections import defaultdict
from datetime import date

from painel import rede
from painel.catalogo import Serie
from painel.fontes import INICIO, Pontos, RespostaInvalida, dia, fechar, numero

PAISES = ("BR", "US", "XM", "GB", "JP", "CN", "IN", "CA", "AU", "CH", "MX", "CL", "ZA", "KR", "TR")
URL = "https://stats.bis.org/api/v2/data/dataflow/BIS/{}/1.0/M.{}"


def ler(serie: Serie, hoje: date, buscar=rede.buscar) -> dict[str, Pontos]:
    corpo = buscar(URL.format(serie.codigo["conjunto"], "+".join(PAISES)), None,
                   {"Accept": "application/vnd.sdmx.data+csv"})
    linhas = csv.DictReader(io.StringIO(corpo.decode("utf-8-sig", errors="replace"), newline=""))
    if not {"REF_AREA", "TIME_PERIOD", "OBS_VALUE"} <= set(linhas.fieldnames or ()):
        raise RespostaInvalida("arquivo sem as colunas esperadas")
    saida: dict[str, Pontos] = defaultdict(dict)
    for x in linhas:
        if x["REF_AREA"] not in PAISES or x["OBS_VALUE"] in ("", "NaN", None):
            continue
        d = dia(f"{x['TIME_PERIOD']}-01")
        if INICIO <= d <= hoje:
            saida[x["REF_AREA"]][d.isoformat()] = numero(x["OBS_VALUE"])
    if not saida:
        raise RespostaInvalida("resposta sem dados")
    return {k: fechar(v) for k, v in saida.items()}
