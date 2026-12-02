"""Aplica as migrações SQL de cada módulo, em ordem, uma única vez.

Uso: uv run python infra/db/migrar.py [--modulo captura|identificacao|catalogo|mapa]

Cada módulo guarda as próprias migrações em modulos/<m>/db/migracoes/NNN_*.sql e o controle
em <m>.schema_migracao. As migrações rodam como o papel do módulo (<m>_app), então os objetos
pertencem a ele e ficam no schema dele.
"""

import argparse
import sys

from _conexao import MODULOS, RAIZ, como_modulo, conectar


def migrar(modulo: str) -> int:
    pasta = RAIZ / "modulos" / modulo / "db" / "migracoes"
    arquivos = sorted(pasta.glob("[0-9][0-9][0-9]_*.sql"))
    aplicadas = 0
    with conectar() as conn:
        como_modulo(conn, modulo)
        conn.execute(
            "CREATE TABLE IF NOT EXISTS schema_migracao ("
            " versao text PRIMARY KEY,"
            " aplicada_em timestamptz NOT NULL DEFAULT now())"
        )
        feitas = {v for (v,) in conn.execute("SELECT versao FROM schema_migracao")}
        for arquivo in arquivos:
            versao = arquivo.stem
            if versao in feitas:
                continue
            with conn.transaction():
                conn.execute(arquivo.read_text(encoding="utf-8"))
                conn.execute("INSERT INTO schema_migracao (versao) VALUES (%s)", (versao,))
            print(f"[{modulo}] aplicada {versao}")
            aplicadas += 1
    if not aplicadas:
        print(f"[{modulo}] nada a aplicar ({len(arquivos)} migração(ões) já aplicadas)")
    return aplicadas


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--modulo", choices=MODULOS, action="append")
    args = parser.parse_args()
    for modulo in args.modulo or MODULOS:
        migrar(modulo)


if __name__ == "__main__":
    try:
        main()
    except Exception as erro:  # noqa: BLE001 - qualquer falha deve sair com código != 0
        print(f"ERRO: {erro}", file=sys.stderr)
        sys.exit(1)
