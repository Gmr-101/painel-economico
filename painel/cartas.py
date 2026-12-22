"""Fichas das cartas de gestoras. Texto próprio, curto e sem citações; não entram nos sinais."""

import json
import re
from datetime import date
from pathlib import Path

PASTA = Path(__file__).parent.parent / "cartas"
SENTIMENTOS = {"positivo", "neutro", "cauteloso", "negativo"}
SEM_OPINIAO = "sem_opiniao"  # a carta não trata desse lado
CAMPOS = {"gestora", "fundo", "mes", "link", "lida_em", "brasil", "mundo", "resumo", "leitura", "temas"}
LIMITE = 700  # resumo, não cópia


def _texto(t, limite=LIMITE) -> bool:
    return isinstance(t, dict) and set(t) == {"pt", "en"} and all(
        isinstance(v, str) and 0 < len(v.strip()) <= limite and not re.search(r'[“”"«»]', v) for v in t.values())


def _erro(c: dict, nome: str) -> str | None:
    if set(c) != CAMPOS:
        return "campos errados"
    if not c["gestora"]:
        return "falta a gestora"
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", c["mes"]) or not nome.startswith(c["mes"] + "-"):
        return "mês errado"
    if not re.fullmatch(r"https://[\w.-]+/\S+", c["link"]):
        return "link precisa ser https"
    try:
        date.fromisoformat(c["lida_em"])
    except ValueError:
        return "data de leitura errada"
    lados = {c["brasil"], c["mundo"]}
    if not lados <= SENTIMENTOS | {SEM_OPINIAO} or lados == {SEM_OPINIAO}:
        return "sentimento desconhecido"
    if not (_texto(c["resumo"]) and _texto(c["leitura"])):
        return "texto vazio, longo, com citação ou sem um dos idiomas"
    if not c["temas"] or not all(
            set(t) == {"tema", "sentimento", "posicao", "pagina"} and _texto(t["tema"], 80) and _texto(t["posicao"], 120)
            and t["sentimento"] in SENTIMENTOS for t in c["temas"]):
        return "tema errado"
    paginas = [t["pagina"] for t in c["temas"]]  # texto de site não tem página: todas ou nenhuma
    if any(p is not None for p in paginas) and not all(isinstance(p, int) and p > 0 for p in paginas):
        return "página errada"
    return None


def carregar(pasta: Path = PASTA) -> list[dict]:
    """Mais recentes primeiro. Cada carta leva o sentimento da anterior do mesmo fundo."""
    saida, ultima = [], {}
    for arquivo in sorted(Path(pasta).glob("*.json")):
        c = json.loads(arquivo.read_text(encoding="utf-8"))
        if erro := _erro(c, arquivo.name):
            raise ValueError(f"{arquivo.name}: {erro}")
        fundo = (c["gestora"], c["fundo"])
        saida.append(c | {"antes": ultima.get(fundo)})
        ultima[fundo] = {k: c[k] for k in ("mes", "brasil", "mundo")}
    return sorted(saida, key=lambda c: c["mes"], reverse=True)
