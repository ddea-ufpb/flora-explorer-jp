"""Conexão de teste ao banco, agindo como o papel do módulo catalogo.

Cada teste roda numa transação desfeita ao final. Sem banco configurado o teste falha (não pula):
teste de banco pulado em silêncio deixaria o CI verde sem testar nada.
"""

import os
from pathlib import Path
from urllib.parse import quote

import psycopg
import pytest

MODULO = "catalogo"
RAIZ = Path(__file__).resolve().parents[3]


def _ler_env() -> dict[str, str]:
    valores: dict[str, str] = {}
    caminho = RAIZ / ".env"
    if caminho.exists():
        for linha in caminho.read_text(encoding="utf-8").splitlines():
            linha = linha.strip()
            if linha and not linha.startswith("#") and "=" in linha:
                chave, valor = linha.split("=", 1)
                valores[chave.strip()] = valor.strip().strip("'\"")
    return valores


def _database_url() -> str:
    """Mesma regra de infra/db/_conexao.py: DATABASE_URL, senão POSTGRES_PASSWORD + DB_PORTA."""
    env = {**_ler_env(), **os.environ}
    if env.get("DATABASE_URL"):
        return env["DATABASE_URL"]
    if env.get("POSTGRES_PASSWORD"):
        senha = quote(env["POSTGRES_PASSWORD"], safe="")
        porta = env.get("DB_PORTA") or "5432"
        return f"postgresql://postgres:{senha}@127.0.0.1:{porta}/flora"
    pytest.fail("Banco não configurado: suba o banco (docker compose up -d db) e crie o .env")


@pytest.fixture
def conn():
    with psycopg.connect(_database_url()) as conexao:
        conexao.execute(f"SET ROLE {MODULO}_app")
        conexao.execute(f"SET search_path = {MODULO}, public")
        yield conexao
        conexao.rollback()


TOKEN_TESTE = "token-interno-de-teste-com-mais-de-32-bytes"
INTERNO = {"Authorization": f"Bearer {TOKEN_TESTE}"}


@pytest.fixture
def ambiente(monkeypatch):
    """Ambiente da API: papel catalogo_app com a senha do .env ou do CI e o token de teste."""
    env = {**_ler_env(), **os.environ}
    if not (env.get("CATALOGO_DATABASE_URL") or env.get("DB_SENHA_CATALOGO")):
        pytest.fail("Defina DB_SENHA_CATALOGO (no .env ou no ambiente)")
    for chave in ("DB_SENHA_CATALOGO", "DB_PORTA", "DB_HOST", "CATALOGO_DATABASE_URL"):
        if env.get(chave):
            monkeypatch.setenv(chave, env[chave])
    monkeypatch.setenv("INTERNO_TOKEN", TOKEN_TESTE)

    from flora_catalogo import config

    config.database_url.cache_clear()
    yield
    config.database_url.cache_clear()


@pytest.fixture
def cliente(ambiente):
    from fastapi.testclient import TestClient

    from flora_catalogo.app import app

    with TestClient(app) as c:
        yield c


@pytest.fixture
def interno() -> dict[str, str]:
    return dict(INTERNO)
