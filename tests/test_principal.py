import json
from datetime import date

import pytest

from painel import __main__ as principal


def rodar(monkeypatch, *argumentos):
    monkeypatch.setattr("sys.argv", ["painel", *map(str, argumentos)])
    monkeypatch.setattr("sys.stdout.reconfigure", lambda **k: None, raising=False)
    return principal.main()


def atualizado(monkeypatch, tmp_path):
    rodar(monkeypatch, "construir", "--dados", tmp_path / "dados", "--saida", tmp_path / "saida")
    return json.loads((tmp_path / "saida" / "inicio.json").read_text(encoding="utf-8"))["atualizado"]


def test_data_da_execucao_vale_em_todas_as_etapas(monkeypatch, tmp_path, capsys):
    """Uma execução que passa da meia-noite continua no dia em que começou."""
    monkeypatch.setenv("PAINEL_HOJE", "2026-12-23")
    pedidos = []
    monkeypatch.setattr(principal, "coletar", lambda fonte, cat, hoje, *a: pedidos.append(hoje) or 0)
    monkeypatch.setattr(principal, "paradas", lambda cat, estado, hoje: pedidos.append(hoje) or [])
    rodar(monkeypatch, "coletar", "--fonte", "bcb")
    rodar(monkeypatch, "paradas")
    assert pedidos == [date(2026, 12, 23)] * 2
    assert atualizado(monkeypatch, tmp_path) == "2026-12-23"


def test_sem_data_marcada_usa_a_de_hoje(monkeypatch, tmp_path):
    monkeypatch.delenv("PAINEL_HOJE", raising=False)
    assert atualizado(monkeypatch, tmp_path) == date.today().isoformat()


@pytest.mark.parametrize("ruim", ["ontem", "", "23/12/2026"])
def test_data_marcada_errada_para_tudo(monkeypatch, tmp_path, ruim):
    monkeypatch.setenv("PAINEL_HOJE", ruim)
    with pytest.raises(ValueError):
        atualizado(monkeypatch, tmp_path)
