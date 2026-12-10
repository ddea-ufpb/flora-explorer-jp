"""Pool de conexões do papel catalogo_app, aberto na primeira requisição que precisa do banco."""

import threading

from psycopg_pool import ConnectionPool

from . import config

_trava = threading.Lock()
_pool: ConnectionPool | None = None


def pool() -> ConnectionPool:
    global _pool
    if _pool is None:
        with _trava:
            if _pool is None:
                novo = ConnectionPool(
                    config.database_url(),
                    min_size=1,
                    max_size=10,
                    open=False,
                    kwargs={"options": "-c search_path=catalogo,public"},
                )
                try:
                    novo.open(wait=True, timeout=5)
                except BaseException:
                    # Banco fora: sem isso, cada requisição deixaria um pool tentando conectar.
                    novo.close()
                    raise
                _pool = novo
    return _pool


def fechar() -> None:
    global _pool
    with _trava:
        if _pool is not None:
            _pool.close()
            _pool = None
