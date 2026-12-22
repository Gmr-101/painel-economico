import subprocess

import pytest

from tools.checar_saida import do_historico, do_indice, verificar

HEX32 = "ab12" * 8  # montado aqui para este arquivo continuar limpo
SHA = "ab12" * 10


@pytest.mark.parametrize("texto", [
    f"k='{HEX32}'",
    "pessoa" + "@" + "exemplo.com",
    "C:" + "\\Users\\" + "alguem",
    "C:" + "/Users/" + "alguem",
    "/ho" + "me/alguem/x",
])
def test_bloqueia_vazamentos(texto):
    assert verificar({"painel/a.py": texto})


@pytest.mark.parametrize("caminho", ["docs/x.md", "APPs/x.py", ".env", "painel/.env.local", "solto.txt"])
def test_bloqueia_caminhos(caminho):
    assert verificar({caminho: "ok"})


def test_aceita_conteudo_normal():
    email = "1234+nome" + "@" + "users.noreply.github.com"
    fluxo = f"      - uses: actions/checkout@{SHA} # v1"
    assert verificar({"painel/a.py": "x = 1", "README.md": email, ".github/workflows/a.yml": fluxo}) == []


def test_problema_nao_repete_o_segredo():
    assert HEX32 not in " ".join(verificar({"painel/a.py": HEX32}))


def test_dados_so_de_series_publicaveis():
    ok = {"dados/ibc_br.csv": "data,valor", "dados/curva_br__pre_3.csv": "data,valor", "dados/estado_bcb.json": "{}"}
    assert verificar(ok) == []
    for ruim in ("dados/icei.csv", "dados/desconhecida.csv", "dados/planilha.xlsx", "dados/x/ibc_br.csv"):
        assert verificar({ruim: "x"}), ruim


def test_le_o_que_vai_ser_enviado_e_nao_o_arquivo_aberto(tmp_path, monkeypatch):
    def git(*a):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@localhost.invalid", *a], cwd=tmp_path, check=True, capture_output=True)
    git("init", "-q")
    (tmp_path / "painel").mkdir()
    (tmp_path / "painel" / "a.py").write_text(HEX32)
    git("add", "-A")
    git("commit", "-qm", "x")
    (tmp_path / "painel" / "a.py").write_text("limpo")
    monkeypatch.chdir(tmp_path)
    assert verificar(dict(do_indice()))
    git("add", "-A")
    git("commit", "-qm", "y")
    assert verificar(dict(do_indice())) == []
    assert any(verificar({c: t}) for c, t in do_historico())


def test_estado_de_cada_fonte_pode_sair():
    """O nome vem da fonte; um nome novo não pode travar a publicação, e um desconhecido não pode passar."""
    from painel.armazem import LEITORES
    assert verificar({f"dados/estado_{f}.json": "{}" for f in LEITORES}) == []
    assert verificar({"dados/estado_carteira.json": "{}"}) and verificar({"dados/estado_.json": "{}"})


def test_de_cartas_so_sai_a_ficha():
    """O arquivo original é da gestora: nunca pode sair."""
    assert verificar({"cartas/2026-10-kinea-sigma.json": "{}"}) == []
    for ruim in ("cartas/2026-10-kinea-sigma.pdf", "cartas/kinea.txt", "cartas/notas.json", "cartas/2026-10-kinea/x.json"):
        assert verificar({ruim: "x"}), ruim
    assert verificar({"site/carta.pdf": "x"})
