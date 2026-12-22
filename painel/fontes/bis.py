from collections import defaultdict
from datetime import date

from painel import rede
from painel.catalogo import Serie
from painel.fontes import INICIO, Pontos, RespostaInvalida, dia, fechar, numero, sdmx, tabela

PAISES = ("BR", "US", "XM", "GB", "JP", "CN", "IN", "CA", "AU", "CH", "MX", "CL", "ZA", "KR", "TR")
URL = "https://stats.bis.org/api/v2/data/dataflow/BIS/{}/{}/{}"
CSV = {"Accept": "application/vnd.sdmx.data+csv"}


def ler(serie: Serie, hoje: date, buscar=rede.buscar) -> Pontos | dict[str, Pontos]:
    """Uma série, quando o catálogo traz a chave; senão, os juros de cada país."""
    c = serie.codigo
    if "chave" in c:
        return sdmx(buscar(URL.format(c["conjunto"], c["versao"], c["chave"]), None, CSV), hoje, c.get("divisor", 1))
    linhas = tabela(buscar(URL.format(c["conjunto"], "1.0", "M." + "+".join(PAISES)), None, CSV),
                    "REF_AREA", "TIME_PERIOD", "OBS_VALUE")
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
