"""Lê e confere config/catalogo.json, a lista de todas as séries do painel."""

import json
import re
from dataclasses import dataclass
from pathlib import Path

CATALOGO = Path(__file__).parent.parent / "config" / "catalogo.json"
VALORES = {
    "regiao": {"brasil", "mundo"},
    "tema": {"atividade", "inflacao", "juros", "credito", "fiscal", "trabalho", "cambio"},
    "fonte": {"bcb", "focus", "sidra", "tesouro", "bis", "ocde", "tesouro_eua", "bls", "census", "ofr", "eurostat", "bce",
              "banco_mundial"},
    "frequencia": {"diaria", "semanal", "mensal", "trimestral"},
    "licenca": {"publicar", "citar", "confirmar", "somente_link"},
}


@dataclass(frozen=True)
class Serie:
    id: str
    nome: str
    regiao: str
    tema: str
    fonte: str
    codigo: dict
    unidade: str
    frequencia: str
    atraso_dias: int
    minimo: float
    maximo: float
    licenca: str
    atribuicao: str
    link: str
    explicacao: str
    por_que_importa: str

    @property
    def publicavel(self) -> bool:
        return self.licenca in ("publicar", "citar")


def carregar(caminho: Path = CATALOGO) -> dict[str, Serie]:
    series = {}
    for entrada in json.loads(Path(caminho).read_text(encoding="utf-8")):
        s = Serie(**entrada)
        if not re.fullmatch(r"[a-z0-9_]+", s.id) or s.id in series:
            raise ValueError(f"id inválido ou repetido: {s.id!r}")
        for campo, aceitos in VALORES.items():
            if getattr(s, campo) not in aceitos:
                raise ValueError(f"{s.id}: {campo} desconhecido")
        if s.minimo >= s.maximo:
            raise ValueError(f"{s.id}: faixa inválida")
        series[s.id] = s
    return series
