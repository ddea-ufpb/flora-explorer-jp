"""Auxiliares dos testes da identificação: banco de teste, tarefas e laço assíncrono."""

import asyncio
import os
import uuid
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import quote

import psycopg
import pytest

MODULO = "identificacao"
RAIZ = Path(__file__).resolve().parents[3]


def ler_env() -> dict[str, str]:
    valores: dict[str, str] = {}
    caminho = RAIZ / ".env"
    if caminho.exists():
        for linha in caminho.read_text(encoding="utf-8").splitlines():
            linha = linha.strip()
            if linha and not linha.startswith("#") and "=" in linha:
                chave, valor = linha.split("=", 1)
                valores[chave.strip()] = valor.strip().strip("'\"")
    return valores


def database_url() -> str:
    """Mesma regra de infra/db/_conexao.py: DATABASE_URL, senão POSTGRES_PASSWORD + DB_PORTA."""
    env = {**ler_env(), **os.environ}
    if env.get("DATABASE_URL"):
        return env["DATABASE_URL"]
    if env.get("POSTGRES_PASSWORD"):
        senha = quote(env["POSTGRES_PASSWORD"], safe="")
        porta = env.get("DB_PORTA") or "5432"
        return f"postgresql://postgres:{senha}@127.0.0.1:{porta}/flora"
    pytest.fail("Banco não configurado: suba o banco (docker compose up -d db) e crie o .env")


def sql(consulta: str, params=()):
    """Executa fora das transações do app (autocommit) e devolve todas as linhas, se houver."""
    with psycopg.connect(database_url(), autocommit=True) as c:
        c.execute(f"SET search_path = {MODULO}, public")
        cursor = c.execute(consulta, params)
        return cursor.fetchall() if cursor.description else []


def limpar() -> None:
    sql(
        "DELETE FROM identificacao; DELETE FROM tarefa; DELETE FROM saida;"
        " DELETE FROM nome_sem_correspondencia; DELETE FROM registro_apagado;"
        " DELETE FROM orcamento_diario WHERE dia >= (now() AT TIME ZONE 'UTC')::date - 1"
    )


def rodar(corrotina_fn):
    """Roda `corrotina_fn(pool)` num laço novo e fecha o pool no fim (um laço por teste)."""
    from flora_identificacao import banco

    async def _principal():
        try:
            return await corrotina_fn(await banco.pool())
        finally:
            await banco.fechar()

    return asyncio.run(_principal())


def nova_tarefa(**campos) -> dict:
    """Insere uma tarefa pendente direto no banco e devolve os campos (com id)."""
    dados = {
        "registro_id": uuid.uuid4(),
        "autor_id": uuid.uuid4(),
        "celula_publica": "31985:1172:36557",
        "capturado_em": datetime(2026, 12, 8, 17, 3, tzinfo=UTC),
        **campos,
    }
    colunas = ", ".join(dados)
    valores = ", ".join(f"%({c})s" for c in dados)
    dados["id"] = sql(f"INSERT INTO tarefa ({colunas}) VALUES ({valores}) RETURNING id", dados)[0][
        0
    ]
    return dados


def adiantar() -> None:
    """Torna disponíveis já as tarefas pendentes reagendadas com espera curta (não as de 00:00)."""
    sql(
        "UPDATE tarefa SET disponivel_em = now() WHERE estado = 'pendente'"
        " AND disponivel_em < now() + interval '1 hour'"
    )
