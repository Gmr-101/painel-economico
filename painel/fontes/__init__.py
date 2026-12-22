"""Leitores das fontes. Tudo o que chega de fora é dado: só passam datas e números no formato esperado."""

import json
import math
from datetime import date

Pontos = dict[str, float]
INICIO = date(2003, 1, 1)


class RespostaInvalida(Exception):
    """A fonte respondeu algo que não são os dados esperados. A mensagem nunca repete o conteúdo recebido."""


def numero(texto) -> float:
    try:
        v = float(texto)
    except (TypeError, ValueError):
        raise RespostaInvalida("valor que não é número") from None
    if not math.isfinite(v):
        raise RespostaInvalida("valor que não é número")
    return v


def dia(texto, formato: str = "iso") -> date:
    try:
        if formato == "iso":
            return date.fromisoformat(texto)
        d, m, a = texto.split("/")
        return date(int(a), int(m), int(d))
    except (TypeError, ValueError, AttributeError):
        raise RespostaInvalida("data em formato inesperado") from None


def json_lista(corpo: bytes, campo: str | None = None) -> list[dict]:
    try:
        dados = json.loads(corpo)
    except ValueError:
        raise RespostaInvalida("resposta que não é JSON") from None
    if campo is not None:
        dados = dados.get(campo) if isinstance(dados, dict) else None
    if not isinstance(dados, list) or not all(isinstance(x, dict) for x in dados):
        raise RespostaInvalida("JSON em formato inesperado")
    return dados


def fechar(pontos: Pontos) -> Pontos:
    if not pontos:
        raise RespostaInvalida("resposta sem dados")
    return dict(sorted(pontos.items()))
