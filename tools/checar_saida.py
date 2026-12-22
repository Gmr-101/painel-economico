"""Procura, antes de um envio ao GitHub, o que nunca pode sair deste computador."""

import re
import subprocess
import sys
from pathlib import Path

PASTAS = {".github", "config", "dados", "painel", "site", "tests", "tools"}
NA_RAIZ = {".gitignore", "pyproject.toml", "README.md", "LICENSE"}
EMAILS_ACEITOS = ("@users.noreply.github.com", "@localhost.invalid")

CHAVE = re.compile(r"(?<![0-9a-f])[0-9a-f]{32}(?![0-9a-f])", re.I)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PASTA_PESSOAL = re.compile(r"[a-z]:[\\/]+Users[\\/]|/(?:home|Users)/\w", re.I)


def verificar(arquivos: dict[str, str]) -> list[str]:
    """Recebe caminho -> texto e devolve os problemas, sem repetir o conteúdo suspeito."""
    problemas = []
    for caminho, texto in arquivos.items():
        partes = caminho.split("/")
        permitido = partes[0] in PASTAS if len(partes) > 1 else caminho in NA_RAIZ
        if not permitido or partes[-1].startswith(".env"):
            problemas.append(f"{caminho}: arquivo fora do que pode ser publicado")
        for n, linha in enumerate(texto.splitlines(), 1):
            if CHAVE.search(linha):
                problemas.append(f"{caminho}:{n}: parece uma chave de acesso")
            if any(not e.lower().endswith(EMAILS_ACEITOS) for e in EMAIL.findall(linha)):
                problemas.append(f"{caminho}:{n}: endereço de e-mail")
            if PASTA_PESSOAL.search(linha):
                problemas.append(f"{caminho}:{n}: caminho de pasta pessoal")
    return problemas


def _do_git() -> dict[str, str]:
    nomes = subprocess.run(["git", "ls-files", "-z"], capture_output=True, check=True).stdout.decode().split("\0")
    return {n: Path(n).read_text(encoding="utf-8", errors="replace") for n in nomes if n and Path(n).is_file()}


if __name__ == "__main__":
    arquivos = _do_git()
    achados = verificar(arquivos)
    print("\n".join(achados) or f"{len(arquivos)} arquivos conferidos, nada a bloquear.")
    sys.exit(1 if achados else 0)
