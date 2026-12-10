"""Pool assíncrono do papel identificacao_app, aberto na primeira vez que alguém precisa do banco.

A API e os workers rodam num laço asyncio só; o pool é desse laço. Os testes, que criam um laço por
teste, fecham o pool no fim de cada um (`fechar`).
"""

import asyncio

from psycopg_pool import AsyncConnectionPool

from . import config

_pool: AsyncConnectionPool | None = None
_trava: asyncio.Lock | None = None


async def pool() -> AsyncConnectionPool:
    global _pool, _trava
    if _pool is not None:
        return _pool
    if _trava is None:
        _trava = asyncio.Lock()
    async with _trava:
        if _pool is None:
            novo = AsyncConnectionPool(
                config.database_url(),
                min_size=1,
                max_size=10,
                open=False,
                kwargs={"options": "-c search_path=identificacao,public"},
            )
            await novo.open(wait=True, timeout=10)
            _pool = novo
    return _pool


async def fechar() -> None:
    global _pool, _trava
    if _pool is not None:
        await _pool.close()
    _pool = None
    _trava = None
