"""Carrega os seeds do Trabalho 2 no schema do módulo dono, sem editar os arquivos.

Uso: uv run python infra/db/carregar_seeds.py [--modulo catalogo|mapa]

Os seeds usam nomes de tabela sem schema; aqui eles rodam como <m>_app com search_path no
schema do módulo. Os arquivos são idempotentes (ON CONFLICT), então rodar de novo não duplica.
"""

import argparse
import sys

from _conexao import RAIZ, como_modulo, conectar

SEEDS = {
    "catalogo": ["especie_catalogo.sql", "especie_nome_popular.sql"],
    "mapa": ["ocorrencia_referencia.sql", "especie_equivalencia.sql"],
}
CONTAGENS = {
    "catalogo": ["especie_catalogo", "especie_nome_popular"],
    "mapa": ["ocorrencia_referencia", "especie_equivalencia"],
}


def carregar(modulo: str) -> None:
    pasta = RAIZ / "modulos" / modulo / "enriquecimento" / "seed"
    with conectar() as conn:
        como_modulo(conn, modulo)
        for nome in SEEDS[modulo]:
            conn.execute((pasta / nome).read_text(encoding="utf-8"))
        for tabela in CONTAGENS[modulo]:
            (total,) = conn.execute(f"SELECT count(*) FROM {tabela}").fetchone()
            print(f"[{modulo}] {tabela}: {total}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--modulo", choices=list(SEEDS), action="append")
    args = parser.parse_args()
    for modulo in args.modulo or list(SEEDS):
        carregar(modulo)


if __name__ == "__main__":
    try:
        main()
    except Exception as erro:  # noqa: BLE001 - qualquer falha deve sair com código != 0
        print(f"ERRO: {erro}", file=sys.stderr)
        sys.exit(1)
