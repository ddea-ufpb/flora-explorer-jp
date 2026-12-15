"""Recálculo do agregado público: o componente concorrente do mapa (QUESTIONARIO 6.4).

`REFRESH MATERIALIZED VIEW CONCURRENTLY` não bloqueia as leituras, e cada leitura é um comando só:
vê o agregado inteiro de antes ou o inteiro de depois. A trava consultiva deixa um recálculo por
vez, mesmo com vários processos.
"""

from . import config

_TRAVA = "mapa:recalculo"


def recalcular(pool) -> bool:
    """Grava o atraso em vigor e refaz o agregado. Devolve False se outro processo já está nisso."""
    atraso = config.atraso_publicacao_h()
    with pool.connection() as conn, conn.transaction():
        livre = conn.execute(
            "SELECT pg_try_advisory_xact_lock(hashtextextended(%s, 0))", (_TRAVA,)
        ).fetchone()[0]
        if not livre:
            return False
        conn.execute(
            "UPDATE parametro SET atraso_h = %s WHERE atraso_h <> %s",
            (atraso, atraso),
        )
        conn.execute("REFRESH MATERIALIZED VIEW CONCURRENTLY agregado_celula")
    return True
