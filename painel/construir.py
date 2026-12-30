"""Calcula tudo e escreve os arquivos que o site lê. Séries sem licença confirmada nunca chegam aqui com valores."""

import json
from datetime import date, timedelta
from functools import cache
from pathlib import Path

from painel import armazem, cartas
from painel.catalogo import Serie
from painel.comparacao import RECESSOES, comparar
from painel.curvas import bancos_centrais, curvas
from painel.mensal import para_mensal, rotulo
from painel.pressoes import fatos, pressoes
from painel.sinais import MINIMO_DE_SINAIS, SINAIS, Dados, atrasado, atual, historico, montar, resumo

MINI = 36  # meses nas linhas de "Como o mundo chega ao Brasil"
MINI_DO_SINAL = 9  # os meses que a regra compara; mais que isso, a linha pode contradizer o sinal
VARIAS_COLUNAS = {"curva_br", "bancos_centrais"}
CASAS = 6
# Séries em reais que também saem em dólar. O rendimento fica fora: já vem sem a inflação.
EM_DOLAR = {"bolsa_br": "índice em US$", "commodities_br": "índice em US$", "m2_br": "US$ mil",
            "concessoes": "US$ milhões", "credito_total": "US$ milhões", "credito_livre": "US$ milhões",
            "credito_direcionado": "US$ milhões"}
FONTES = {"bcb": "Banco Central do Brasil", "focus": "Boletim Focus", "sidra": "IBGE",
          "tesouro": "Tesouro Nacional", "bis": "BIS", "ocde": "OCDE", "tesouro_eua": "Tesouro dos EUA",
          "bls": "BLS, dos EUA", "census": "Census, dos EUA", "ofr": "OFR, dos EUA", "eurostat": "Eurostat",
          "bce": "Banco Central Europeu", "banco_mundial": "Banco Mundial"}


def _mini(m: dict[int, float], meses: int) -> list[float]:
    return [round(m[k], 4) for k in sorted(m)[-meses:]]


def _regiao(regiao, montados, dados: Dados, catalogo, hoje: date) -> dict:
    sinais, contam, parcial = [], [], False
    este_mes = hoje.year * 12 + hoje.month - 1
    for s in (s for s in SINAIS if s.regiao == regiao):
        m = montados[s.id]
        achado = atual(s, m, hoje)
        tarde = atrasado(s, dados, catalogo, hoje)
        if achado and not tarde:
            contam.append(achado[1])
            diario = any(catalogo[i.split("__")[0]].frequencia == "diaria" for i in s.series)
            parcial = parcial or (achado[0] == este_mes and diario)
        sinais.append({
            "id": s.id, "nome": s.nome, "regra": s.regra, "series": [i.split("__")[0] for i in s.series],
            "direcao": achado[1] if achado else None, "data": rotulo(achado[0]) if achado else None,
            "atrasado": tarde, "publicado": all(catalogo[i.split("__")[0]].publicavel for i in s.series),
            "mini": _mini({k: v for k, v in m.items() if k <= este_mes}, MINI_DO_SINAL),
        })
    # O histórico supõe a demora normal de cada fonte; no mês atual vale o que já foi publicado, como no resumo.
    passado = [[rotulo(k), *resto] for k, *resto in historico(regiao, montados, hoje) if k < este_mes]
    if len(contam) >= MINIMO_DE_SINAIS:
        passado.append([rotulo(este_mes), contam.count(1), contam.count(-1), len(contam)])
    return {
        "resumo": resumo(contam), "melhorando": contam.count(1), "piorando": contam.count(-1), "validos": len(contam),
        "parcial": parcial, "sinais": sinais,
        "fatos": fatos(regiao, dados, catalogo, hoje), "pressoes": pressoes(regiao, dados, catalogo, hoje),
        "historico": passado,
    }


def _canais(montados, dados: Dados, hoje: date) -> list[dict]:
    selic, fed = para_mensal(dados("selic_mensal")), para_mensal(dados("juro_fed"))
    canais = [
        ("dolar", "Dólar, média do mês", "R$ por US$", para_mensal(dados("dolar"))),
        ("diferencial", "Selic menos juro do Fed", "pontos percentuais", {k: selic[k] - fed[k] for k in selic if k in fed}),
        ("commodities_usd", "Commodities em dólar", "índice", montados["commodities_usd"]),
        ("china", "China: indicador antecedente", "índice", montados["antecedente_china"]),
    ]
    return [{"id": id, "nome": nome, "unidade": un, "valor": round(m[max(m)], 2) if m else None,
             "data": rotulo(max(m)) if m else None, "mini": _mini(m, MINI),
             # só o dólar é diário; a média do mês atual ainda vai mudar
             "parcial": id == "dolar" and bool(m) and rotulo(max(m)) == hoje.isoformat()[:7]} for id, nome, un, m in canais]


def _ultima_coleta(estado: dict | None, hoje: date) -> str:
    """Dia da coleta boa mais recente, de qualquer fonte."""
    return max((e.get("ultima_coleta") or "" for e in (estado or {}).values()), default="") or hoje.isoformat()


def _falhou(s: Serie, estado: dict | None, hoje: date) -> bool:
    """Tentou e deu erro, ou ficou para trás das outras: uma etapa que nem rodou deixa o estado antigo, sem erro."""
    if estado is None:
        return False
    item = estado.get(s.id, {})
    coleta = item.get("ultima_coleta") or ""
    return coleta < _ultima_coleta(estado, hoje) or (bool(item.get("erro")) and coleta < hoje.isoformat())


def _falhas(catalogo: dict[str, Serie], estado: dict | None, hoje: date) -> list[dict]:
    saida = []
    for fonte, nome in FONTES.items():
        ruins = [s for s in catalogo.values() if s.fonte == fonte and s.publicavel and _falhou(s, estado, hoje)]
        if ruins:
            datas = [estado.get(s.id, {}).get("ultima_coleta") for s in ruins]
            saida.append({"fonte": nome, "series": len(ruins), "desde": min(datas) if all(datas) else None})
    return saida


def _em_dolar(id: str, dados: Dados) -> dict:
    """Cada mês dividido pelo dólar médio do próprio mês. Mês sem dólar publicado fica de fora."""
    if id not in EM_DOLAR:
        return {}
    dolar = {d[:7]: v for d, v in dados("dolar_mensal").items()}
    pontos = {d: round(v / dolar[d[:7]], CASAS) for d, v in dados(id).items() if d[:7] in dolar}
    if not pontos:
        return {}
    return {"usd": {"unidade": EM_DOLAR[id], "datas": list(pontos), "valores": list(pontos.values()), "ultima": max(pontos)}}


def _serie(s: Serie, pontos: dict[str, float], hoje: date, estado: dict | None) -> dict:
    ultima = max(pontos, default=None)
    proxima = None
    if ultima:
        depois = armazem.fim_do_periodo(ultima, s.frequencia) + timedelta(days=1)
        if s.frequencia == "diaria":
            proxima = date.fromisoformat(ultima) + timedelta(days=1 + s.atraso_dias)
        else:
            proxima = armazem.fim_do_periodo(depois.isoformat(), s.frequencia) + timedelta(days=s.atraso_dias)
    campos = ("id", "nome", "regiao", "tema", "unidade", "frequencia", "atribuicao", "link", "explicacao", "por_que_importa")
    return {c: getattr(s, c) for c in campos} | {
        "publicavel": s.publicavel, "datas": list(pontos), "valores": [round(v, CASAS) for v in pontos.values()],
        "ultima": ultima, "proxima": proxima and proxima.isoformat(),
        "atrasado": ultima is None or armazem.atrasada(ultima, s, hoje),
        "coletado": (estado or {}).get(s.id, {}).get("ultima_coleta"), "falhou": _falhou(s, estado, hoje),
    }


def construir(catalogo: dict[str, Serie], ler: Dados, hoje: date, pasta: Path,
              estado: dict | None = None) -> None:
    @cache
    def dados(id: str):
        """Única porta de entrada dos dados: sem licença confirmada, a série chega vazia a todos os cálculos."""
        return ler(id) if catalogo[id.split("__")[0]].publicavel else {}

    montados = montar(dados)
    regioes = {r: _regiao(r, montados, dados, catalogo, hoje) for r in ("brasil", "mundo")}
    simples = [s for s in catalogo.values() if s.id not in VARIAS_COLUNAS]
    temas: dict = {}
    nos_sinais = {id for s in SINAIS for id in s.series}
    for s in sorted(simples, key=lambda s: s.id not in nos_sinais):  # primeiro o que explica o resumo; depois, a ordem do catálogo
        lados = temas.setdefault(s.tema, {"brasil": [], "mundo": []})
        if s.publicavel:
            lados[s.regiao].append(s.id)
    arquivos = {
        "inicio.json": {"atualizado": _ultima_coleta(estado, hoje), "regioes": regioes, "canais": _canais(montados, dados, hoje),
                        "falhas": _falhas(catalogo, estado, hoje)},
        "temas.json": temas,
        "fontes.json": [{c: getattr(s, c) for c in ("id", "nome", "regiao", "tema", "atribuicao", "link", "publicavel")}
                        for s in catalogo.values()],
        "curvas.json": curvas(dados, hoje),
        "bancos_centrais.json": bancos_centrais(dados),
        "cartas.json": cartas.carregar(),
        "comparacao.json": comparar(historico("brasil", montados, hoje)) | {"recessoes": RECESSOES},
        **{f"series/{s.id}.json": _serie(s, dados(s.id), hoje, estado) | _em_dolar(s.id, dados) for s in simples},
    }
    pasta = Path(pasta)
    (pasta / "series").mkdir(parents=True, exist_ok=True)
    for velho in (pasta / "series").glob("*.json"):
        if f"series/{velho.name}" not in arquivos:
            velho.unlink()
    for nome, conteudo in arquivos.items():
        texto = json.dumps(conteudo, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        (pasta / nome).write_text(texto + "\n", encoding="utf-8", newline="\n")
