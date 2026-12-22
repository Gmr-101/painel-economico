"""Compara o histórico dos sinais do Brasil com as recessões datadas pelo CODACE (FGV). Inclui os erros."""

from painel.mensal import chave, rotulo
from painel.sinais import texto

# Trimestres de recessão do CODACE: 2003 T1-T2, 2008 T4-2009 T1, 2014 T2-2016 T4, 2020 T1-T2
RECESSOES = [("2003-01", "2003-06"), ("2008-10", "2009-03"), ("2014-04", "2016-12"), ("2020-01", "2020-06")]
MESES_ANTES = 12


def comparar(hist: list[tuple[int, int, int, int]], recessoes=RECESSOES) -> dict:
    por_mes = {k: (mel, pio, val) for k, mel, pio, val in hist}
    piora = {k: texto(mel, pio, val) == "Predominam pioras" for k, mel, pio, val in hist}
    periodos = [(chave(a), chave(b)) for a, b in recessoes]
    em_recessao = [k for k in piora if any(a <= k <= b for a, b in periodos)]
    normais = [k for k in piora if k not in set(em_recessao)]
    episodios = []
    for a, b in periodos:
        primeira = next((k for k in range(a - MESES_ANTES, b + 1) if piora.get(k)), None)
        inicio = por_mes.get(a)
        no_inicio = inicio and {"texto": texto(*inicio), "melhorando": inicio[0], "piorando": inicio[1], "validos": inicio[2]}
        episodios.append({
            "meses": b - a + 1, "meses_com_dados": sum(k in piora for k in range(a, b + 1)),
            "meses_com_piora": sum(piora.get(k, False) for k in range(a, b + 1)), "no_inicio": no_inicio,
            "inicio": rotulo(a), "fim": rotulo(b),
            "primeira_piora": None if primeira is None else rotulo(primeira),
            "meses_de_antecedencia": None if primeira is None else a - primeira,
            "dados_antes": all(k in piora for k in range(a - MESES_ANTES, a)),
        })
    return {
        "meses_recessao": len(em_recessao), "pioras_recessao": sum(piora[k] for k in em_recessao),
        "meses_normais": len(normais), "pioras_normais": sum(piora[k] for k in normais),
        "episodios": episodios,
    }
