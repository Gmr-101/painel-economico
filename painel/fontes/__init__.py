"""Leitores das fontes. Tudo o que chega de fora é dado: só passam datas e números no formato esperado."""

import csv
import io
import json
import math
import re
import zipfile
import zlib
from datetime import date

Pontos = dict[str, float]
INICIO = date(2003, 1, 1)
DESDE = date(2000, 1, 1)  # começo das séries do mundo
LIMITE_ABERTO = 60 * 1024 * 1024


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


def tabela(corpo: bytes, *colunas: str) -> list[dict]:
    """Lê um CSV e confere se as colunas esperadas existem."""
    linhas = csv.DictReader(io.StringIO(corpo.decode("utf-8-sig", errors="replace"), newline=""))
    try:
        if not set(colunas) <= set(linhas.fieldnames or ()):
            raise RespostaInvalida("arquivo sem as colunas esperadas")
        return list(linhas)
    except csv.Error:
        raise RespostaInvalida("CSV em formato inesperado") from None


def periodo(texto) -> date:
    """Primeiro dia de 2026-11, 2026-Q3 ou 2026-12-18."""
    if m := re.fullmatch(r"(\d{4})-Q([1-4])", texto or "", re.ASCII):
        return date(int(m[1]), 3 * int(m[2]) - 2, 1)
    return dia(f"{texto}-01" if re.fullmatch(r"\d{4}-\d\d", texto or "", re.ASCII) else texto)


def sdmx(corpo: bytes, hoje: date, divisor: float = 1) -> Pontos:
    """CSV no padrão usado por OCDE, BCE e BIS, com uma única série."""
    pontos: Pontos = {}
    for x in tabela(corpo, "TIME_PERIOD", "OBS_VALUE"):
        if not x["TIME_PERIOD"] and not x["OBS_VALUE"]:
            continue  # linha só com a descrição da série
        d = periodo(x["TIME_PERIOD"])
        if x["OBS_VALUE"] in ("", "NaN", None) or not DESDE <= d <= hoje:
            continue
        if d.isoformat() in pontos:
            raise RespostaInvalida("mais de uma série na resposta")
        pontos[d.isoformat()] = numero(x["OBS_VALUE"]) / divisor
    return fechar(pontos)


def abrir_zip(corpo: bytes) -> dict[str, bytes]:
    """Conteúdo de um arquivo compactado, só na memória e com limite de tamanho."""
    try:
        with zipfile.ZipFile(io.BytesIO(corpo)) as z:
            if sum(i.file_size for i in z.infolist()) > LIMITE_ABERTO:
                raise RespostaInvalida("arquivo compactado maior que o limite")
            return {i.filename: z.read(i) for i in z.infolist()}
    except (zipfile.BadZipFile, zlib.error, RuntimeError, NotImplementedError, EOFError):
        raise RespostaInvalida("arquivo compactado inválido") from None
