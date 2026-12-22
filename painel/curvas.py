"""Curvas de juros e taxas dos bancos centrais."""

from bisect import bisect_right
from datetime import date, timedelta

from painel.mensal import chave, rotulo
from painel.sinais import Dados

CURVAS = [
    ("pre", "Brasil, prefixado", "brasil", {p: f"curva_br__pre_{p}" for p in (3, 5, 10)}),
    ("ipca", "Brasil, IPCA+", "brasil", {p: f"curva_br__ipca_{p}" for p in (3, 5, 10, 15)}),
    ("eua", "EUA, nominal", "mundo", {p: f"juro_eua_{p}" for p in (3, 5, 10, 20)}),
]
PAISES = {
    "BR": "Brasil", "US": "Estados Unidos", "XM": "Zona do euro", "GB": "Reino Unido", "JP": "Japão", "CN": "China",
    "IN": "Índia", "CA": "Canadá", "AU": "Austrália", "CH": "Suíça", "MX": "México", "CL": "Chile",
    "ZA": "África do Sul", "KR": "Coreia do Sul", "TR": "Turquia",
}
FOLGA = timedelta(days=15)


def _mes_antes(d: date, meses: int) -> date:
    k = d.year * 12 + d.month - 1 - meses
    ano, mes = k // 12, k % 12 + 1
    ultimo = (date(ano + mes // 12, mes % 12 + 1, 1) - timedelta(days=1)).day
    return date(ano, mes, min(d.day, ultimo))


def _em(dados: Dados, serie: str, prazo: int, alvo: date) -> dict | None:
    """Última taxa até a data pedida, se não for antiga demais."""
    pontos = dados(serie)
    dias = sorted(pontos)
    i = bisect_right(dias, alvo.isoformat())
    if i == 0 or date.fromisoformat(dias[i - 1]) < alvo - FOLGA:
        return None
    d = dias[i - 1]
    item = {"taxa": pontos[d], "data": d, "tipo": "oficial", "prazo_real": float(prazo)}
    if serie.startswith("curva_br__"):
        item["prazo_real"] = dados(serie.replace("__", "__prazo_real_", 1)).get(d, float(prazo))
        item["tipo"] = "interpolado" if item["prazo_real"] == prazo else "proximo"
    return item


def curvas(dados: Dados, hoje: date) -> list[dict]:
    datas = {"hoje": hoje, "mes": _mes_antes(hoje, 1), "ano": _mes_antes(hoje, 12)}
    return [{"id": id, "nome": nome, "regiao": regiao, "pontos": [
        {"prazo": prazo, "serie": serie} | {q: _em(dados, serie, prazo, d) for q, d in datas.items()}
        for prazo, serie in series.items()
    ]} for id, nome, regiao, series in CURVAS]


def bancos_centrais(dados: Dados) -> list[dict]:
    saida = []
    for codigo, pais in PAISES.items():
        pontos = dados(f"bancos_centrais__{codigo}")
        if not pontos:
            continue
        dias = sorted(pontos)
        taxa = pontos[dias[-1]]
        i = next((i for i in range(len(dias) - 1, -1, -1) if pontos[dias[i]] != taxa), None)
        saida.append({
            "codigo": codigo, "pais": pais, "taxa": taxa, "data": dias[-1][:7],
            "mudanca": None if i is None else round(taxa - pontos[dias[i]], 4),
            "data_mudanca": None if i is None else rotulo(chave(dias[i + 1])),
        })
    return sorted(saida, key=lambda b: -b["taxa"])
