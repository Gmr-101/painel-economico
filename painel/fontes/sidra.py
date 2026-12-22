import re
from datetime import date

from painel import rede
from painel.catalogo import Serie
from painel.fontes import Pontos, RespostaInvalida, fechar, json_lista, numero

FALTANTES = {"-", "..", "...", "X"}


def ler(serie: Serie, hoje: date, buscar=rede.buscar) -> Pontos:
    c = serie.codigo
    url = f"https://apisidra.ibge.gov.br/values/t/{c['tabela']}/n1/all/v/{c['variavel']}/p/all"
    if "classificacao" in c:
        url += f"/c{c['classificacao']}/{c['categoria']}"
    linhas = json_lista(buscar(url))
    cabecalho = linhas[0] if linhas else {}
    coluna = next((k for k, v in cabecalho.items() if re.match(r"(Mês|Trimestre).*\(Código\)$", str(v))), None)
    if coluna is None:
        raise RespostaInvalida("tabela sem coluna de período")
    trimestral = cabecalho[coluna].startswith("Trimestre (")
    pontos = {}
    for x in linhas[1:]:
        periodo, valor = str(x.get(coluna)), x.get("V")
        if not re.fullmatch(r"\d{6}", periodo):
            raise RespostaInvalida("período em formato inesperado")
        if valor in FALTANTES:
            continue
        ano, parte = int(periodo[:4]), int(periodo[4:])
        mes = parte * 3 - 2 if trimestral else parte
        if not 1 <= mes <= 12:
            raise RespostaInvalida("período em formato inesperado")
        pontos[f"{ano}-{mes:02d}-01"] = numero(valor)
    return fechar(pontos)
