"""Medidores de pressão e fatos atuais de cada lado. Não entram na contagem dos sinais."""

from datetime import date

from painel import armazem
from painel.catalogo import Serie
from painel.mensal import Mensal, acumular12, juro_real, media3, para_mensal, rotulo, var12, variacao
from painel.sinais import Dados

NUCLEOS = ("nucleo_ma_s", "nucleo_ma", "nucleo_ex2", "nucleo_dp")


def _nucleos(m) -> Mensal:
    partes = [acumular12(m(n)) for n in NUCLEOS]
    return {k: sum(p[k] for p in partes) / len(partes) for k in partes[0] if all(k in p for p in partes)}


def _menos(s: Mensal) -> Mensal:
    return {k: -v for k, v in s.items()}


# id, nome, unidade, séries, cálculo, meses de recuo, limiar, sentido (+1: subir é mais pressão)
MEDIDORES = {
    "brasil": [
        ("inflacao_br", "Inflação: núcleos em 12 meses", "%", NUCLEOS, _nucleos, 3, 0.2, 1),
        ("juro_real_br", "Juro real esperado", "% ao ano", ("selic_mensal", "focus_ipca12"),
         lambda m: juro_real(m("selic_mensal"), m("focus_ipca12")), 3, 0.5, 1),
        ("inadimplencia", "Inadimplência", "% do crédito", ("inadimplencia",), lambda m: m("inadimplencia"), 6, 0.2, 1),
        ("divida_br", "Dívida bruta", "% do PIB", ("dbgg",), lambda m: m("dbgg"), 12, 1.0, 1),
        ("deficit_externo", "Déficit externo em 12 meses", "% do PIB", ("conta_corrente",),
         lambda m: _menos(m("conta_corrente")), 12, 0.3, 1),
    ],
    "mundo": [
        ("inflacao_eua", "EUA: núcleo da inflação em 12 meses", "%", ("nucleo_eua",),
         lambda m: var12(m("nucleo_eua")), 3, 0.2, 1),
        ("inflacao_euro", "Zona do euro: inflação em 12 meses", "%", ("precos_euro",),
         lambda m: var12(m("precos_euro")), 3, 0.2, 1),
        ("juro_real_eua", "EUA: juro real de 10 anos", "% ao ano", ("juro_real_eua",), lambda m: m("juro_real_eua"), 3, 0.3, 1),
        ("liquidez_fed", "Balanço do Fed, variação em 12 meses", "%", ("balanco_fed",),
         lambda m: var12(m("balanco_fed")), 3, 2.0, -1),
        ("divida_eua", "EUA: dívida pública", "% do PIB", ("divida_eua_pib",), lambda m: m("divida_eua_pib"), 12, 1.0, 1),
    ],
}

FATOS = {
    "brasil": [
        ("Atividade em 6 meses", "%", "ibc_br", lambda s: variacao(media3(s), 6)),
        ("Inflação em 12 meses", "%", "ipca_12m", lambda s: s),
        ("Desemprego", "%", "desocupacao", lambda s: s),
    ],
    "mundo": [
        ("Indústria dos EUA em 6 meses", "%", "industria_eua", lambda s: variacao(media3(s), 6)),
        ("Núcleo da inflação dos EUA em 12 meses", "%", "nucleo_eua", var12),
        ("Desemprego dos EUA", "%", "desemprego_eua", lambda s: s),
    ],
}


def _atrasado(series, dados: Dados, catalogo: dict[str, Serie], hoje: date) -> bool:
    return any(not (p := dados(id)) or armazem.atrasada(max(p), catalogo[id], hoje) for id in series)


def pressoes(regiao: str, dados: Dados, catalogo: dict[str, Serie], hoje: date) -> list[dict]:
    saida = []
    for id, nome, unidade, series, calculo, recuo, limiar, sentido in MEDIDORES[regiao]:
        m = calculo(lambda s: para_mensal(dados(s)))
        k = max(m, default=None)
        mudou = m[k] - m[k - recuo] if k is not None and k - recuo in m else None
        seta = None
        if mudou is not None:
            pressao = mudou * sentido
            seta = "sobe" if pressao >= limiar - 1e-9 else "desce" if pressao <= -limiar + 1e-9 else "estavel"
        saida.append({
            "id": id, "nome": nome, "unidade": unidade, "series": list(series),
            "valor": None if k is None else round(m[k], 2), "data": None if k is None else rotulo(k),
            "variacao": None if mudou is None else round(mudou, 2), "meses": recuo, "seta": seta,
            "atrasado": _atrasado(series, dados, catalogo, hoje),
        })
    return saida


def fatos(regiao: str, dados: Dados, catalogo: dict[str, Serie], hoje: date) -> list[dict]:
    saida = []
    for nome, unidade, id, calculo in FATOS[regiao]:
        m = calculo(para_mensal(dados(id)))
        k = max(m, default=None)
        saida.append({"nome": nome, "unidade": unidade, "serie": id,
                      "valor": None if k is None else round(m[k], 2), "data": None if k is None else rotulo(k),
                      "atrasado": _atrasado((id,), dados, catalogo, hoje)})
    return saida
