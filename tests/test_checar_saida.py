import pytest

from tools.checar_saida import verificar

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
