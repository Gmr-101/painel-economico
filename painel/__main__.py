import argparse
import getpass
import os
import sys
from datetime import date
from pathlib import Path

from painel.armazem import LEITORES, coletar
from painel.catalogo import carregar

RAIZ = Path(__file__).parent.parent


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="painel")
    comandos = p.add_subparsers(dest="comando", required=True)
    c = comandos.add_parser("coletar", help="busca os dados de uma fonte aprovada")
    c.add_argument("--fonte", required=True, choices=sorted(LEITORES))
    c.add_argument("--dados", type=Path, default=RAIZ / "dados")
    c.add_argument("--publicar", action="store_true", help="só séries com licença confirmada")
    a = p.parse_args()
    if a.fonte == "fred" and not os.environ.get("FRED_API_KEY"):
        if not sys.stdin.isatty():
            print("falta FRED_API_KEY", file=sys.stderr)
            return 1
        os.environ["FRED_API_KEY"] = getpass.getpass("Chave do FRED (não aparece e não é guardada): ").strip()
    return coletar(a.fonte, carregar(), date.today(), a.dados, a.publicar)


if __name__ == "__main__":
    sys.exit(main())
