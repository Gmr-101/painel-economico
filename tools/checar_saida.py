"""Procura, antes de um envio ao GitHub, o que nunca pode sair deste computador."""

import json
import re
import subprocess
import sys
from pathlib import Path

PASTAS = {".github", "config", "dados", "painel", "site", "tests", "tools"}
NA_RAIZ = {".gitignore", "pyproject.toml", "README.md", "LICENSE"}
FICHA_DE_CARTA = re.compile(r"cartas/\d{4}-\d{2}-[a-z0-9-]+\.json")  # só a ficha; o PDF é da gestora
EMAILS_ACEITOS = ("@users.noreply.github.com", "@localhost.invalid")

CHAVE = re.compile(r"(?<![0-9a-f])[0-9a-f]{32}(?![0-9a-f])", re.I)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PASTA_PESSOAL = re.compile(r"[a-z]:[\\/]+Users[\\/]|/(?:home|Users)/\w", re.I)

CATALOGO = Path(__file__).parent.parent / "config" / "catalogo.json"
SERIES = json.loads(CATALOGO.read_text(encoding="utf-8"))
PUBLICAVEIS = {s["id"] for s in SERIES if s["licenca"] in ("publicar", "citar")}
ESTADOS = {f"estado_{s['fonte']}.json" for s in SERIES}


def _dado_permitido(nome: str) -> bool:
    if nome in ESTADOS:
        return True
    return nome.endswith(".csv") and nome[:-4].split("__")[0] in PUBLICAVEIS


def verificar(arquivos: dict[str, str]) -> list[str]:
    """Recebe caminho -> texto e devolve os problemas, sem repetir o conteúdo suspeito."""
    problemas = []
    for caminho, texto in arquivos.items():
        partes = caminho.split("/")
        permitido = partes[0] in PASTAS if len(partes) > 1 else caminho in NA_RAIZ
        permitido = permitido or FICHA_DE_CARTA.fullmatch(caminho)
        if not permitido or partes[-1].startswith(".env") or caminho.lower().endswith(".pdf"):
            problemas.append(f"{caminho}: arquivo fora do que pode ser publicado")
        if partes[0] == "dados" and not _dado_permitido("/".join(partes[1:])):
            problemas.append(f"{caminho}: dado sem licença confirmada para publicar")
        for n, linha in enumerate(texto.splitlines(), 1):
            if CHAVE.search(linha):
                problemas.append(f"{caminho}:{n}: parece uma chave de acesso")
            if any(not e.lower().endswith(EMAILS_ACEITOS) for e in EMAIL.findall(linha)):
                problemas.append(f"{caminho}:{n}: endereço de e-mail")
            if PASTA_PESSOAL.search(linha):
                problemas.append(f"{caminho}:{n}: caminho de pasta pessoal")
    return problemas


def _git(*args: str, entrada: bytes | None = None) -> bytes:
    return subprocess.run(["git", *args], input=entrada, capture_output=True, check=True).stdout


def _conteudos(objetos: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """Recebe (código do git, caminho) e devolve (caminho, texto) dos arquivos."""
    bruto, saida, i = _git("cat-file", "--batch", entrada="".join(f"{o}\n" for o, _ in objetos).encode()), [], 0
    for _, caminho in objetos:
        fim = bruto.index(b"\n", i)
        _, tipo, tamanho = bruto[i:fim].decode().split()
        i = fim + 1 + int(tamanho) + 1
        if tipo == "blob":
            saida.append((caminho, bruto[fim + 1:i - 1].decode("utf-8", "replace")))
    return saida


def do_indice() -> list[tuple[str, str]]:
    """O que o git vai enviar, não o que está aberto na pasta."""
    linhas = [x for x in _git("ls-files", "-s", "-z").decode().split("\0") if x]
    return _conteudos([(x.split()[1], x.split("\t", 1)[1]) for x in linhas])


def do_historico() -> list[tuple[str, str]]:
    """Todas as versões de todos os arquivos já registradas."""
    linhas = _git("rev-list", "--objects", "HEAD").decode().splitlines()
    return _conteudos([tuple(x.split(" ", 1)) for x in linhas if " " in x and x.split(" ", 1)[1]])


if __name__ == "__main__":
    lidos = do_historico() if "--historico" in sys.argv else do_indice()
    achados = [p for c, texto in lidos for p in verificar({c: texto})]
    print("\n".join(achados) or f"{len(lidos)} arquivos conferidos, nada a bloquear.")
    sys.exit(1 if achados else 0)
