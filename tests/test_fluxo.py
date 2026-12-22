import re
from pathlib import Path

PASTA = Path(__file__).parents[1] / ".github" / "workflows"
TODOS = {p.name: p.read_text(encoding="utf-8") for p in PASTA.glob("*.yml")}
DIARIO = TODOS.get("diario.yml", "")


def trabalhos(texto):
    """Separa o texto de cada trabalho (dois espaços de recuo abaixo de `jobs:`)."""
    partes = re.split(r"^  (\w+):\n", texto.split("\njobs:\n")[1], flags=re.M)
    return dict(zip(partes[1::2], partes[2::2]))


def test_chave_do_fred_em_um_passo_so():
    passos = re.split(r"^      - ", DIARIO, flags=re.M)
    com_chave = [p for p in passos if "secrets.FRED_API_KEY" in p]
    assert len(com_chave) == 1 and "--fonte fred" in com_chave[0]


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
    ordem = ["--fonte bis", "git status --porcelain", "painel construir", "checar_saida.py", "git push", "upload-pages-artifact"]
    assert [c.index(x) for x in ordem] == sorted(c.index(x) for x in ordem)
    for fonte in ("bcb", "focus", "sidra", "tesouro", "bis", "fred"):
        assert f"--fonte {fonte} --publicar" in c
    assert c.count("continue-on-error: true") == 6


def test_token_so_no_envio():
    assert DIARIO.count("persist-credentials: false") == DIARIO.count("actions/checkout@")
    assert DIARIO.count("github.token") == 1


def test_repetir_parte_da_versao_mais_nova():
    assert "ref: ${{ github.ref_name }}" in trabalhos(DIARIO)["coletar"]


def test_data_de_sao_paulo():
    assert "\nenv:\n  TZ: America/Sao_Paulo\n" in DIARIO
