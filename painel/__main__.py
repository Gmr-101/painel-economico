import argparse
import sys
from datetime import date
from pathlib import Path

from painel.armazem import LEITORES, coletar, ler_estado, ler_serie, paradas
from painel.catalogo import carregar
from painel.construir import construir

RAIZ = Path(__file__).parent.parent


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="painel")
    comandos = p.add_subparsers(dest="comando", required=True)
    c = comandos.add_parser("coletar", help="busca os dados de uma fonte aprovada")
    c.add_argument("--fonte", required=True, choices=sorted(LEITORES))
    c.add_argument("--dados", type=Path, default=RAIZ / "dados")
    c.add_argument("--publicar", action="store_true", help="só séries com licença confirmada")
    b = comandos.add_parser("construir", help="calcula e gera os arquivos do site")
    b.add_argument("--dados", type=Path, default=RAIZ / "dados")
    b.add_argument("--saida", type=Path, default=RAIZ / "site" / "dados")
    d = comandos.add_parser("paradas", help="lista as fontes sem coleta boa há dois dias ou mais")
    d.add_argument("--dados", type=Path, default=RAIZ / "dados")
    a = p.parse_args()
    if a.comando == "paradas":
        print(" ".join(paradas(carregar(), ler_estado(a.dados), date.today())))
        return 0
    if a.comando == "construir":
        construir(carregar(), lambda id: ler_serie(id, a.dados), date.today(), a.saida, ler_estado(a.dados))
        return 0
    return coletar(a.fonte, carregar(), date.today(), a.dados, a.publicar)


if __name__ == "__main__":
    sys.exit(main())
