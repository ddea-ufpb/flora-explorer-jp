"""Fixtures da identificação: banco real (papel identificacao_app) e duplos HTTP.

Sem banco configurado o teste falha (não pula): teste de banco pulado em silêncio deixaria o CI
verde sem testar nada.

Os testes da API e dos workers comitam. Eles são donos das tabelas de trabalho do schema
`identificacao` no banco de teste: `limpo` esvazia tarefa, identificação, saída, candidatos e o
orçamento do dia antes e depois de cada teste (não rode contra um banco com dados de verdade).
"""

import asyncio
import os
import sys
from pathlib import Path

import psycopg
import pytest

# Com --import-mode=importlib a pasta de testes não entra no sys.path; os testes importam duplos.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from apoio import MODULO, database_url, ler_env, limpar, rodar  # noqa: E402
from duplos import CHAVE_PLANTNET, PLANTNET_URL, TOKEN_TESTE, URLS, Duplos  # noqa: E402

INTERNO = {"Authorization": f"Bearer {TOKEN_TESTE}"}


@pytest.fixture
def conn():
    with psycopg.connect(database_url()) as conexao:
        conexao.execute(f"SET ROLE {MODULO}_app")
        conexao.execute(f"SET search_path = {MODULO}, public")
        yield conexao
        conexao.rollback()


@pytest.fixture
def ambiente(monkeypatch):
    """Ambiente do app e dos workers: banco do .env ou do CI, token e URLs dos duplos."""
    env = {**ler_env(), **os.environ}
    if not (env.get("IDENTIFICACAO_DATABASE_URL") or env.get("DB_SENHA_IDENTIFICACAO")):
        pytest.fail("Defina DB_SENHA_IDENTIFICACAO (no .env ou no ambiente)")
    for chave in ("DB_SENHA_IDENTIFICACAO", "DB_PORTA", "DB_HOST", "IDENTIFICACAO_DATABASE_URL"):
        if env.get(chave):
            monkeypatch.setenv(chave, env[chave])
    monkeypatch.setenv("INTERNO_TOKEN", TOKEN_TESTE)
    for chave, valor in URLS.items():
        monkeypatch.setenv(chave, valor)
    monkeypatch.setenv("PLANTNET_URL", PLANTNET_URL)
    monkeypatch.setenv("PLANTNET_CHAVE", CHAVE_PLANTNET)
    for chave in ("LIMIAR", "ORCAMENTO_DIA", "SIMULTANEAS", "IDENTIFICADOR"):
        monkeypatch.delenv(chave, raising=False)

    from flora_identificacao import config

    config.database_url.cache_clear()
    yield
    config.database_url.cache_clear()


@pytest.fixture
def limpo(ambiente):
    limpar()
    yield
    limpar()


@pytest.fixture
def cliente(limpo):
    from fastapi.testclient import TestClient

    from flora_identificacao.app import app

    with TestClient(app) as c:
        yield c


@pytest.fixture
def interno():
    return dict(INTERNO)


@pytest.fixture
def duplos():
    return Duplos()


@pytest.fixture
def processar(limpo):
    """Roda o worker de identificação até a fila não ter tarefa disponível."""
    from flora_identificacao import identificar
    from flora_identificacao.provedor import PlantNet

    def _processar(duplos: Duplos, *, limite_dia=None, limiar=None, simultaneas=10, maximo=200):
        async def _rodar(pool):
            feitos = 0
            semaforo = asyncio.Semaphore(simultaneas)
            async with duplos.cliente() as http:
                provedor = PlantNet(http, PLANTNET_URL, CHAVE_PLANTNET)
                while feitos < maximo and await identificar.processar_um(
                    pool, http, provedor, semaforo, limite_dia=limite_dia, limiar=limiar
                ):
                    feitos += 1
            return feitos

        return rodar(_rodar)

    return _processar


@pytest.fixture
def entregar(limpo):
    """Roda o worker de saída até não haver item disponível."""
    from flora_identificacao import saida

    def _entregar(duplos: Duplos, maximo=200):
        async def _rodar(pool):
            feitos = 0
            async with duplos.cliente() as http:
                while feitos < maximo and await saida.entregar_um(pool, http):
                    feitos += 1
            return feitos

        return rodar(_rodar)

    return _entregar
