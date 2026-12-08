"""Pool de conexões do papel captura_app, aberto na primeira requisição que precisa do banco."""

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
                    config.carregar().database_url,
                    min_size=1,
                    max_size=10,
                    open=False,
                    kwargs={"options": "-c search_path=captura,public"},
                )
                novo.open(wait=True, timeout=10)
                _pool = novo
    return _pool


def fechar() -> None:
    global _pool
    with _trava:
        if _pool is not None:
            _pool.close()
            _pool = None
