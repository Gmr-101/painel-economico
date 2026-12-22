import csv
from collections import defaultdict
from datetime import date

from painel import rede
from painel.catalogo import Serie
from painel.fontes import INICIO, Pontos, RespostaInvalida, dia, fechar, numero

URL = "https://www.tesourotransparente.gov.br/ckan/dataset/df56aa42-484a-4a59-8184-7676580c81e3/resource/{}/download/precotaxatesourodireto.csv"
GRUPOS = {
    "Tesouro Prefixado": "pre", "Tesouro Prefixado com Juros Semestrais": "pre",
    "Tesouro IPCA+": "ipca", "Tesouro IPCA+ com Juros Semestrais": "ipca",
}
PRAZOS = {"pre": (3, 5, 10), "ipca": (3, 5, 10, 15)}
PRAZO_MINIMO = 0.25
DISTANCIA_MAXIMA = 1.0  # além do último título, aceita o mais próximo até 1 ano de diferença

Curva = list[tuple[float, float]]  # (prazo em anos, taxa), em ordem de prazo


def taxa_no_prazo(curva: Curva, prazo: float) -> tuple[float, float] | None:
    """Taxa no prazo pedido e o prazo realmente usado."""
    if not curva:
        return None
    if curva[0][0] <= prazo <= curva[-1][0]:
        for (p0, t0), (p1, t1) in zip(curva, curva[1:]):
            if p0 <= prazo <= p1:
                return t0 + (t1 - t0) * (prazo - p0) / (p1 - p0), prazo
        return curva[0][1], prazo
    perto = min(curva, key=lambda x: abs(x[0] - prazo))
    return (perto[1], perto[0]) if abs(perto[0] - prazo) <= DISTANCIA_MAXIMA else None


def inclinacao(curva: Curva) -> float | None:
    """Taxa do título mais longo menos a do mais próximo de 1 ano."""
    if not curva:
        return None
    curto, longo = min(curva, key=lambda x: abs(x[0] - 1)), curva[-1]
    return longo[1] - curto[1] if longo[0] - curto[0] >= 2 else None


def ler(serie: Serie, hoje: date, buscar=rede.buscar) -> dict[str, Pontos]:
    texto = buscar(URL.format(serie.codigo["recurso"])).decode("latin-1")
    linhas = csv.DictReader(texto.splitlines(), delimiter=";")
    if not {"Tipo Titulo", "Data Vencimento", "Data Base", "Taxa Compra Manha"} <= set(linhas.fieldnames or ()):
        raise RespostaInvalida("arquivo sem as colunas esperadas")
    taxas = defaultdict(lambda: defaultdict(list))  # (dia, grupo) -> prazo -> taxas
    dias: dict[str, date] = {}

    def quando(t):
        if t not in dias:
            dias[t] = dia(t, "br")
        return dias[t]

    for x in linhas:
        grupo = GRUPOS.get(x["Tipo Titulo"])
        if grupo is None or not x["Taxa Compra Manha"]:
            continue
        base = quando(x["Data Base"])
        prazo = (quando(x["Data Vencimento"]) - base).days / 365.25
        taxa = numero(x["Taxa Compra Manha"].replace(",", "."))
        if INICIO <= base <= hoje and prazo >= PRAZO_MINIMO and taxa > 0:
            taxas[base.isoformat(), grupo][prazo].append(taxa)

    saida: dict[str, Pontos] = defaultdict(dict)
    for (quando_iso, grupo), por_prazo in taxas.items():
        curva = sorted((p, sum(t) / len(t)) for p, t in por_prazo.items())
        for prazo in PRAZOS[grupo]:
            achado = taxa_no_prazo(curva, prazo)
            if achado:
                saida[f"{grupo}_{prazo}"][quando_iso] = round(achado[0], 4)
                saida[f"prazo_real_{grupo}_{prazo}"][quando_iso] = round(achado[1], 2)
        if grupo == "pre" and (i := inclinacao(curva)) is not None:
            saida["inclinacao"][quando_iso] = round(i, 4)
    if not saida:
        raise RespostaInvalida("resposta sem dados")
    return {k: fechar(v) for k, v in saida.items()}
