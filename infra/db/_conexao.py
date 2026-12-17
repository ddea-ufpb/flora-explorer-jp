"""Conexão de superusuário para os scripts de infraestrutura do banco.

Usa DATABASE_URL do ambiente ou do .env na raiz. Sem ela, monta a URL do Postgres do Compose
a partir de POSTGRES_PASSWORD e DB_PORTA (padrão 5432), as mesmas variáveis do docker-compose.yml.
O host é 127.0.0.1; dentro do Compose (serviço preparar-banco), DB_HOST aponta para o banco.
"""

import os
from pathlib import Path
from urllib.parse import quote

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
        valor = valor.strip()
        if len(valor) >= 2 and valor[0] == valor[-1] and valor[0] in "'\"":
            valor = valor[1:-1]
        valores[chave.strip()] = valor
    return valores


def database_url() -> str:
    env = {**_ler_env(RAIZ / ".env"), **os.environ}
    if env.get("DATABASE_URL"):
        return env["DATABASE_URL"]
    if env.get("POSTGRES_PASSWORD"):
        senha = quote(env["POSTGRES_PASSWORD"], safe="")
        porta = env.get("DB_PORTA") or "5432"
        # Só do ambiente do processo: um DB_HOST no .env não pode levar o script a outro banco.
        host = os.environ.get("DB_HOST") or "127.0.0.1"
        return f"postgresql://postgres:{senha}@{host}:{porta}/flora"
    raise SystemExit("Defina DATABASE_URL ou POSTGRES_PASSWORD (ambiente ou .env na raiz).")


def conectar() -> psycopg.Connection:
    return psycopg.connect(database_url(), autocommit=True)


def como_modulo(conn: psycopg.Connection, modulo: str) -> None:
    """Passa a agir como o papel do módulo, enxergando só o próprio schema e public."""
    if modulo not in MODULOS:
        raise SystemExit(f"Módulo desconhecido: {modulo}")
    conn.execute(f"SET ROLE {modulo}_app")
    conn.execute(f"SET search_path = {modulo}, public")
