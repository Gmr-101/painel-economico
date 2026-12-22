"""Os 18 sinais: 9 do Brasil e 9 do mundo. Mostram direção; não dizem em que fase a economia está."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from math import isclose

from painel import armazem
from painel.catalogo import Serie
from painel.fontes import Pontos
from painel.mensal import Mensal, chave, deflacionar_var12, juro_real, media3, para_mensal, repetir, soma12

Dados = Callable[[str], Pontos]
MINIMO_DE_SINAIS = 6
INICIO_HISTORICO = chave("2003-01")


@dataclass(frozen=True)
class Sinal:
    id: str
    regiao: str
    nome: str
    regra: str  # sobe, desce ou positivo: o que conta como melhora
    atraso_meses: int  # demora normal de publicação, usada só no histórico
    series: tuple[str, ...]


def _s(id, regiao, nome, regra, atraso, *series):
    return Sinal(id, regiao, nome, regra, atraso, series or (id,))


SINAIS = [
    _s("curva_br", "brasil", "Curva de juros", "sobe", 0, "curva_br__inclinacao"),
    _s("juro_real_br", "brasil", "Juro real", "desce", 0, "selic_mensal", "focus_ipca12"),
    _s("m2_real", "brasil", "M2 real", "sobe", 1, "m2_br", "ipca_mensal"),
    _s("credito_real", "brasil", "Crédito novo real", "sobe", 2, "concessoes", "ipca_mensal"),
    _s("icc", "brasil", "Confiança do consumidor", "sobe", 0),
    _s("icei", "brasil", "Confiança industrial", "sobe", 0),
    _s("bens_capital", "brasil", "Bens de capital", "sobe", 2),
    _s("bolsa_br", "brasil", "Bolsa brasileira", "sobe", 1),
    _s("commodities_usd", "brasil", "Commodities em dólar", "sobe", 1, "commodities_br", "dolar_mensal"),
    _s("curva_eua", "mundo", "Curva de juros dos EUA", "positivo", 0),
    _s("estresse_eua", "mundo", "Estresse financeiro", "desce", 0),
    _s("licencas_eua", "mundo", "Licenças de construção dos EUA", "sobe", 1),
    _s("horas_eua", "mundo", "Horas na indústria dos EUA", "sobe", 1),
    _s("encomendas_eua", "mundo", "Encomendas de bens de capital dos EUA", "sobe", 2),
    _s("dolar_global", "mundo", "Dólar global", "desce", 0),
    _s("cobre", "mundo", "Cobre", "sobe", 1),
    _s("antecedente_china", "mundo", "China: indicador antecedente", "sobe", 1),
    _s("antecedente_alemanha", "mundo", "Alemanha: indicador antecedente", "sobe", 1),
]


def montar(dados: Dados) -> dict[str, Mensal]:
    def m(id):
        return para_mensal(dados(id))

    dolar, ipca, indice = m("dolar_mensal"), m("ipca_mensal"), m("commodities_br")
    especiais = {
        "curva_br": m("curva_br__inclinacao"),
        "juro_real_br": juro_real(m("selic_mensal"), m("focus_ipca12")),
        "m2_real": deflacionar_var12(m("m2_br"), ipca),
        "credito_real": deflacionar_var12(soma12(m("concessoes")), ipca),
        "icei": repetir(m("icei"), 3),
        "commodities_usd": {k: v / dolar[k] for k, v in indice.items() if k in dolar},
    }
    return {s.id: especiais[s.id] if s.id in especiais else m(s.id) for s in SINAIS}


def direcao(m: Mensal, regra: str, k: int) -> int | None:
    """1 melhorando, -1 piorando, 0 estável, None sem dados suficientes."""
    medias = media3({j: m[j] for j in range(k - 8, k + 1) if j in m})
    if k not in medias:
        return None
    if regra == "positivo":
        base = 0.0
    elif k - 6 in medias:
        base = medias[k - 6]
    else:
        return None
    if isclose(medias[k], base, rel_tol=1e-9, abs_tol=1e-12):
        return 0
    subiu = 1 if medias[k] > base else -1
    return -subiu if regra == "desce" else subiu


def atual(sinal: Sinal, m: Mensal, hoje: date) -> tuple[int, int] | None:
    """Mês e direção mais recentes."""
    limite = hoje.year * 12 + hoje.month - 1
    for k in sorted((k for k in m if k <= limite), reverse=True):
        d = direcao(m, sinal.regra, k)
        if d is not None:
            return k, d
    return None


def atrasado(sinal: Sinal, dados: Dados, catalogo: dict[str, Serie], hoje: date) -> bool:
    for id in sinal.series:
        pontos = dados(id)
        if not pontos or armazem.atrasada(max(pontos), catalogo[id.split("__")[0]], hoje):
            return True
    return False


def texto(melhorando: int, piorando: int, validos: int) -> str:
    if validos < MINIMO_DE_SINAIS:
        return "Dados insuficientes"
    if 3 * melhorando >= 2 * validos:
        return "Predominam melhoras"
    if 3 * piorando >= 2 * validos:
        return "Predominam pioras"
    return "Sinais mistos"


def resumo(direcoes: list[int]) -> str:
    return texto(direcoes.count(1), direcoes.count(-1), len(direcoes))


def historico(regiao: str, montados: dict[str, Mensal], hoje: date) -> list[tuple[int, int, int, int]]:
    """(mês, melhorando, piorando, válidos), com o que já estaria publicado em cada mês."""
    saida = []
    sinais = [s for s in SINAIS if s.regiao == regiao and s.id in montados]
    for k in range(INICIO_HISTORICO, hoje.year * 12 + hoje.month):
        d = [x for s in sinais if (x := direcao(montados[s.id], s.regra, k - s.atraso_meses)) is not None]
        if len(d) >= MINIMO_DE_SINAIS:
            saida.append((k, d.count(1), d.count(-1), len(d)))
    return saida
