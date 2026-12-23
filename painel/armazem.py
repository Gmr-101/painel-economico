"""Confere e guarda as séries em CSV. Um lote ruim nunca substitui dados bons."""

import csv
import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

from painel import rede
from painel.catalogo import Serie
from painel.fontes import (Pontos, banco_mundial, bcb, bce, bis, bls, census, eurostat, focus, ocde, ofr, sidra, tesouro,
                           tesouro_eua)

LEITORES = {"bcb": bcb.ler, "focus": focus.ler, "sidra": sidra.ler, "tesouro": tesouro.ler,
            "bis": bis.ler, "ocde": ocde.ler, "tesouro_eua": tesouro_eua.ler, "bls": bls.ler, "census": census.ler,
            "ofr": ofr.ler, "eurostat": eurostat.ler, "bce": bce.ler, "banco_mundial": banco_mundial.ler}
TOLERANCIA = 45
TOLERANCIA_DIARIA = 7  # cobre feriados e fins de semana longos
DIAS_PARADA = 2  # sem coleta boa por tanto tempo, a fonte merece um aviso
PAUSA = 60  # segundos antes da segunda rodada
MESES = {"mensal": 1, "trimestral": 3}


_esperar = time.sleep


def ler_serie(id: str, pasta: Path) -> Pontos:
    arquivo = Path(pasta) / f"{id}.csv"
    if not arquivo.exists():
        return {}
    with arquivo.open(encoding="utf-8", newline="") as f:
        return {x["data"]: float(x["valor"]) for x in csv.DictReader(f)}


def gravar(id: str, novos: Pontos, serie: Serie, hoje: date, pasta: Path) -> str | None:
    """Guarda a série. Devolve o motivo quando recusa o lote."""
    for d, v in novos.items():
        if not serie.minimo <= v <= serie.maximo:
            return f"valor fora da faixa esperada em {d}"
        if d > hoje.isoformat():
            return f"data futura: {d}"
    antigos = ler_serie(id, pasta)
    if antigos:
        inicio, fim = min(antigos), max(antigos)
        retirados = len(antigos) - sum(inicio <= d <= fim for d in novos)
        if min(novos) > inicio or retirados > max(1, len(antigos) // 200):  # a fonte pode corrigir até 0,5%
            return "histórico menor que o já guardado"
    texto = "data,valor\n" + "".join(f"{d},{novos[d]}\n" for d in sorted(novos))
    Path(pasta).mkdir(parents=True, exist_ok=True)
    (Path(pasta) / f"{id}.csv").write_text(texto, encoding="utf-8", newline="\n")
    return None


def fim_do_periodo(ultima: str, frequencia: str) -> date:
    d = date.fromisoformat(ultima)
    if frequencia not in MESES:
        return d
    m = d.year * 12 + d.month - 1 + MESES[frequencia]
    return date(m // 12, m % 12 + 1, 1) - timedelta(days=1)


def atrasada(ultima: str, serie: Serie, hoje: date) -> bool:
    tolerancia = {"diaria": TOLERANCIA_DIARIA, "trimestral": TOLERANCIA + 90}.get(serie.frequencia, TOLERANCIA)
    folga = serie.atraso_dias + tolerancia
    return hoje > fim_do_periodo(ultima, serie.frequencia) + timedelta(days=folga)


def ler_estado(pasta: Path) -> dict:
    """Junta os arquivos de estado; há um por fonte, para que fontes possam rodar ao mesmo tempo."""
    estado = {}
    for arquivo in sorted(Path(pasta).glob("estado_*.json")):
        estado |= json.loads(arquivo.read_text(encoding="utf-8"))
    return estado


def paradas(catalogo: dict[str, Serie], estado: dict, hoje: date) -> list[str]:
    """Fontes com alguma série publicável sem coleta boa há dois dias ou mais."""
    limite = (hoje - timedelta(days=DIAS_PARADA)).isoformat()
    return sorted({s.fonte for s in catalogo.values()
                   if s.publicavel and (estado.get(s.id, {}).get("ultima_coleta") or "") <= limite})


def _coletar_uma(serie: Serie, hoje: date, pasta: Path, buscar) -> tuple[str | None, str | None, bool]:
    """Devolve (última data, erro, se vale tentar de novo)."""
    try:
        lido = LEITORES[serie.fonte](serie, hoje, buscar)
    except rede.Recusado as e:
        return None, str(e), False
    except Exception as e:  # uma fonte ruim não pode parar as outras
        conhecido = type(e).__module__.startswith("painel.")
        return None, str(e) if conhecido else f"erro inesperado: {type(e).__name__}", True
    varias = isinstance(next(iter(lido.values())), dict)
    partes = {f"{serie.id}__{k}": p for k, p in lido.items()} if varias else {serie.id: lido}
    recusas = [f"{id}: {motivo}" for id, p in partes.items() if (motivo := gravar(id, p, serie, hoje, pasta))]
    if recusas:
        return None, "; ".join(recusas), True
    return max(max(p) for p in partes.values()), None, False


def _rodada(series: list[Serie], hoje: date, pasta: Path) -> list[tuple[str | None, str | None, bool]]:
    buscar = rede.com_memoria()
    with ThreadPoolExecutor(4) as grupo:
        return list(grupo.map(lambda s: _coletar_uma(s, hoje, pasta, buscar), series))


def coletar(fonte: str, catalogo: dict[str, Serie], hoje: date, pasta: Path, publicar: bool = False) -> int:
    """Coleta todas as séries de uma fonte. Devolve 1 quando alguma falhou; as outras ficam guardadas."""
    series = [s for s in catalogo.values()
              if s.fonte == fonte and (s.publicavel or (s.licenca == "confirmar" and not publicar))]
    resultados = _rodada(series, hoje, pasta)
    de_novo = [i for i, (_, _, vale) in enumerate(resultados) if vale]
    if de_novo:  # recusas passageiras são comuns; uma pausa costuma bastar
        print(f"nova tentativa em {PAUSA} s: " + "; ".join(f"{series[i].id}: {resultados[i][1]}" for i in de_novo), flush=True)
        _esperar(PAUSA)
        for i, r in zip(de_novo, _rodada([series[i] for i in de_novo], hoje, pasta)):
            resultados[i] = r
    anterior, estado = ler_estado(pasta), {}
    for s, (ultima, erro, _) in zip(series, resultados):
        item = estado[s.id] = anterior.get(s.id, {"ultima_coleta": None, "ultima_data": None, "erro": None})
        item["erro"] = erro
        if erro is None:
            item |= {"ultima_coleta": hoje.isoformat(), "ultima_data": ultima}
        print(f"{s.id}: {erro or 'ok, até ' + ultima}")
    Path(pasta).mkdir(parents=True, exist_ok=True)
    (Path(pasta) / f"estado_{fonte}.json").write_text(
        json.dumps(estado, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    return 1 if any(erro for _, erro, _ in resultados) else 0
