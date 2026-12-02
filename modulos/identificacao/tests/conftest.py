"""Conexão de teste ao banco, agindo como o papel do módulo identificacao.

Cada teste roda numa transação desfeita ao final. Sem DATABASE_URL o teste falha (não pula):
teste de banco pulado em silêncio deixaria o CI verde sem testar nada.
"""

import os
from pathlib import Path

import psycopg
import pytest

MODULO = "identificacao"
RAIZ = Path(__file__).resolve().parents[3]


def _database_url() -> str:
    url = os.environ.get("DATABASE_URL")
    env = RAIZ / ".env"
    if not url and env.exists():
        for linha in env.read_text(encoding="utf-8").splitlines():
            if linha.startswith("DATABASE_URL="):
                url = linha.split("=", 1)[1].strip()
    if not url:
        pytest.fail("DATABASE_URL não definida: suba o banco (docker compose up -d db) e o .env")
    return url


@pytest.fixture
def conn():
    with psycopg.connect(_database_url()) as conexao:
        conexao.execute(f"SET ROLE {MODULO}_app")
        conexao.execute(f"SET search_path = {MODULO}, public")
        yield conexao
        conexao.rollback()
