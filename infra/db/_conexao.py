"""Conexão de superusuário para os scripts de infraestrutura do banco.

Lê DATABASE_URL do ambiente; se ausente, do .env na raiz do repositório.
"""

import os
from pathlib import Path

import psycopg

RAIZ = Path(__file__).resolve().parents[2]
MODULOS = ("captura", "identificacao", "catalogo", "mapa")


def _ler_env(caminho: Path) -> dict[str, str]:
    valores: dict[str, str] = {}
    if not caminho.exists():
        return valores
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#") or "=" not in linha:
            continue
        chave, valor = linha.split("=", 1)
        valores[chave.strip()] = valor.strip()
    return valores


def database_url() -> str:
    url = os.environ.get("DATABASE_URL") or _ler_env(RAIZ / ".env").get("DATABASE_URL")
    if not url:
        raise SystemExit("DATABASE_URL não definida (ambiente ou .env na raiz).")
    return url


def conectar() -> psycopg.Connection:
    return psycopg.connect(database_url(), autocommit=True)


def como_modulo(conn: psycopg.Connection, modulo: str) -> None:
    """Passa a agir como o papel do módulo, enxergando só o próprio schema e public."""
    if modulo not in MODULOS:
        raise SystemExit(f"Módulo desconhecido: {modulo}")
    conn.execute(f"SET ROLE {modulo}_app")
    conn.execute(f"SET search_path = {modulo}, public")
