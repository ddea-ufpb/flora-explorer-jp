"""Conexão de teste ao banco, agindo como o papel do módulo captura.

Cada teste roda numa transação desfeita ao final. Sem banco configurado o teste falha (não pula):
teste de banco pulado em silêncio deixaria o CI verde sem testar nada.
"""

import os
import sys
from pathlib import Path
from urllib.parse import quote

import psycopg
import pytest

# Com --import-mode=importlib a pasta de testes não entra no sys.path; os testes da API importam
# auxiliares daqui (fotos_teste, emitir_token_teste) e uns dos outros.
sys.path.insert(0, str(Path(__file__).resolve().parent))

MODULO = "captura"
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


# --- API: app real contra banco e S3 reais (plano 02-01) -------------------------------------

SEGREDO_TESTE = "segredo-de-teste-da-sessao-com-mais-de-32-bytes"
VARIAVEIS_APP = (
    "DB_SENHA_CAPTURA",
    "DB_PORTA",
    "S3_ENDPOINT",
    "S3_ACESSO_CAPTURA",
    "S3_SEGREDO_CAPTURA",
    "FOTOS_BUCKET",
    "CAPTURA_DATABASE_URL",
)


@pytest.fixture(scope="session")
def ambiente_app():
    """Ambiente da API: .env local ou variáveis do CI, com segredo de sessão fixo de teste."""
    env = {**_ler_env(), **os.environ}
    faltando = [
        v
        for v in ("DB_SENHA_CAPTURA", "S3_ENDPOINT", "S3_ACESSO_CAPTURA", "S3_SEGREDO_CAPTURA")
        if not env.get(v)
    ]
    if faltando:
        pytest.fail(f"Ambiente da API incompleto (suba db e s3 e confira o .env): {faltando}")
    antes = {k: os.environ.get(k) for k in (*VARIAVEIS_APP, "SESSAO_SEGREDO")}
    for chave in VARIAVEIS_APP:
        if env.get(chave):
            os.environ[chave] = env[chave]
    os.environ["SESSAO_SEGREDO"] = SEGREDO_TESTE

    from flora_captura import armazenamento, banco, config

    config.carregar.cache_clear()
    armazenamento.padrao.cache_clear()
    yield
    banco.fechar()
    config.carregar.cache_clear()
    armazenamento.padrao.cache_clear()
    for chave, valor in antes.items():
        if valor is None:
            os.environ.pop(chave, None)
        else:
            os.environ[chave] = valor


@pytest.fixture
def cliente(ambiente_app):
    from fastapi.testclient import TestClient

    from flora_captura.app import app

    with TestClient(app) as c:
        yield c


@pytest.fixture
def fotos(ambiente_app):
    from flora_captura import armazenamento

    return armazenamento.padrao()


def emitir_token_teste(autor_id, papel="explorador", segredo=SEGREDO_TESTE, validade=None):
    """Duplo de C1 (CONTRATOS §3): token de sessão com o segredo fixo de teste."""
    from datetime import timedelta

    from flora_captura.sessao import emitir

    token, _ = emitir(autor_id, papel, segredo, validade or timedelta(days=1))
    return token


@pytest.fixture
def autores(ambiente_app):
    """Gera autores de teste e, no fim, apaga os registros e os objetos deles (o envio comita)."""
    import uuid

    from flora_captura import armazenamento

    criados: list[uuid.UUID] = []

    def novo():
        autor = uuid.uuid4()
        criados.append(autor)
        return autor, {"Authorization": f"Bearer {emitir_token_teste(autor)}"}

    yield novo
    if criados:
        with psycopg.connect(_database_url(), autocommit=True) as c:
            chaves = c.execute(
                "DELETE FROM captura.registro WHERE autor_id = ANY(%s) RETURNING foto_chave",
                (criados,),
            ).fetchall()
        fotos = armazenamento.padrao()
        for (chave,) in chaves:
            try:
                fotos.remover(chave)
            except Exception:
                pass


@pytest.fixture
def contar():
    """Conta linhas de registro e da fila (fora da transação dos testes de schema)."""

    def _contar(sql, params=()):
        return _linha(sql, params)[0]

    return _contar


def _linha(sql, params=()):
    with psycopg.connect(_database_url(), autocommit=True) as c:
        return c.execute(sql, params).fetchone()


@pytest.fixture
def linha():
    """Lê uma linha fora da transação dos testes de schema (o envio já comitou)."""
    return _linha
