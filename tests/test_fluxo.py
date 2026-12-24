import re
from pathlib import Path

from painel.armazem import LEITORES

PASTA = Path(__file__).parents[1] / ".github" / "workflows"
TODOS = {p.name: p.read_text(encoding="utf-8") for p in PASTA.glob("*.yml")}
DIARIO = TODOS.get("diario.yml", "")


def trabalhos(texto):
    """Separa o texto de cada trabalho (dois espaços de recuo abaixo de `jobs:`)."""
    partes = re.split(r"^  (\w+):\n", texto.split("\njobs:\n")[1], flags=re.M)
    return dict(zip(partes[1::2], partes[2::2]))


def test_nenhuma_fonte_pede_chave():
    assert all("secrets." not in t for t in TODOS.values())


def test_acoes_fixadas_por_codigo():
    usos = [u for t in TODOS.values() for u in re.findall(r"uses: (\S+)", t)]
    assert usos and all(re.fullmatch(r"actions/[\w-]+@[0-9a-f]{40}", u) for u in usos)


def test_sem_gatilho_de_terceiros():
    for texto in TODOS.values():
        assert "pull_request" not in texto and "issue" not in texto and "workflow_run" not in texto


def test_permissoes_minimas():
    t = trabalhos(DIARIO)
    assert [n for n, x in t.items() if "contents: write" in x] == ["coletar"]
    assert [n for n, x in t.items() if "pages: write" in x] == ["publicar"]
    assert "\npermissions: {}\n" in DIARIO


def test_ordem_e_travas():
    t = trabalhos(DIARIO)
    assert "needs: testes" in t["coletar"] and "needs: coletar" in t["publicar"]
    c = t["coletar"]
    ordem = ["--fonte banco_mundial", "git status --porcelain", "painel construir", "checar_saida.py", "git push", "upload-pages-artifact"]
    assert [c.index(x) for x in ordem] == sorted(c.index(x) for x in ordem)
    for fonte in LEITORES:
        assert f"--fonte {fonte} --publicar" in c
    assert c.count("continue-on-error: true") == len(LEITORES)


def test_sondagem_cobre_todas_as_fontes():
    lista = re.search(r"fonte: \[(.*)\]", TODOS["sondagem.yml"])[1]
    assert sorted(lista.split(", ")) == sorted(LEITORES)


def test_token_so_no_envio():
    assert DIARIO.count("persist-credentials: false") == DIARIO.count("actions/checkout@")
    assert DIARIO.count("github.token") == 1


def test_repetir_parte_da_versao_mais_nova():
    assert "ref: ${{ github.ref_name }}" in trabalhos(DIARIO)["coletar"]


def test_data_de_sao_paulo():
    assert "\nenv:\n  TZ: America/Sao_Paulo\n" in DIARIO


def test_roda_duas_vezes_por_dia():
    """09:17 e 18:43 de São Paulo. O horário do GitHub é o UTC, três horas à frente."""
    assert re.findall(r'^    - cron: "(.*)"$', DIARIO, flags=re.M) == ["17 12 * * *", "43 21 * * *"]


def test_alerta_so_para_fonte_parada():
    t = trabalhos(DIARIO)
    assert t["coletar"].index("painel paradas") > t["coletar"].index("--fonte banco_mundial")
    assert "paradas: ${{ steps.paradas.outputs.lista }}" in t["coletar"]
    assert "needs.coletar.outputs.paradas" in t["avisar"] and "falhas" not in DIARIO


def test_uma_so_data_por_execucao():
    """A data é anotada antes da primeira fonte; etapas depois da meia-noite não podem mudar de dia."""
    c = trabalhos(DIARIO)["coletar"]
    marca = 'echo "PAINEL_HOJE=$(date +%F)" >> "$GITHUB_ENV"'
    assert marca in c and c.index(marca) < c.index("painel coletar")
    assert 'git commit -qm "dados: $PAINEL_HOJE"' in c
    assert DIARIO.count("$(date") == 1
