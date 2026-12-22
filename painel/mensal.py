"""Contas com séries mensais. A chave de cada mês é ano * 12 + mês - 1."""

from collections import defaultdict
from math import prod

from painel.fontes import Pontos

Mensal = dict[int, float]


def chave(ano_mes: str) -> int:
    return int(ano_mes[:4]) * 12 + int(ano_mes[5:7]) - 1


def rotulo(k: int) -> str:
    return f"{k // 12}-{k % 12 + 1:02d}"


def para_mensal(p: Pontos) -> Mensal:
    grupos = defaultdict(list)
    for d, v in p.items():
        grupos[chave(d)].append(v)
    return {k: sum(v) / len(v) for k, v in sorted(grupos.items())}


def _janela(m: Mensal, k: int, n: int) -> list[float] | None:
    meses = range(k - n + 1, k + 1)
    return [m[j] for j in meses] if all(j in m for j in meses) else None


def media3(m: Mensal) -> Mensal:
    return {k: sum(j) / 3 for k in m if (j := _janela(m, k, 3))}


def soma12(m: Mensal) -> Mensal:
    return {k: sum(j) for k in m if (j := _janela(m, k, 12))}


def acumular12(m: Mensal) -> Mensal:
    """Transforma variações mensais (%) em variação de 12 meses (%)."""
    return {k: (prod(1 + v / 100 for v in j) - 1) * 100 for k in m if (j := _janela(m, k, 12))}


def variacao(m: Mensal, meses: int) -> Mensal:
    return {k: (m[k] / m[k - meses] - 1) * 100 for k in m if m.get(k - meses)}


def var12(m: Mensal) -> Mensal:
    return variacao(m, 12)


def deflacionar_var12(m: Mensal, ipca: Mensal) -> Mensal:
    inflacao = acumular12(ipca)
    return {k: ((1 + v / 100) / (1 + inflacao[k] / 100) - 1) * 100 for k, v in var12(m).items() if k in inflacao}


def juro_real(juro: Mensal, inflacao: Mensal) -> Mensal:
    return {k: ((1 + juro[k] / 100) / (1 + inflacao[k] / 100) - 1) * 100 for k in juro if k in inflacao}


def repetir(m: Mensal, meses: int) -> Mensal:
    """Mantém cada valor por mais alguns meses, até chegar o próximo."""
    saida = {}
    for k in sorted(m):
        saida |= {k + i: m[k] for i in range(meses + 1)}
    return dict(sorted(saida.items()))
