"""Configuração do catalogo, lida do ambiente na primeira vez que é usada.

Nada é lido ao importar: a imagem sobe e responde /saude sem banco e sem segredo (job `imagem` do
CI). Variável ausente ou inválida só falha quando alguém precisa dela (503).
"""

import os
from functools import lru_cache
from urllib.parse import quote

SEGREDO_MIN_BYTES = 32


class ConfiguracaoAusente(RuntimeError):
    """Variável obrigatória faltando ou inválida."""


def _obrigatoria(nome: str) -> str:
    valor = os.environ.get(nome, "")
    if not valor:
        raise ConfiguracaoAusente(f"defina {nome} no ambiente")
    return valor


@lru_cache(maxsize=1)
def database_url() -> str:
    """CATALOGO_DATABASE_URL, senão o papel catalogo_app com DB_SENHA_CATALOGO."""
    if url := os.environ.get("CATALOGO_DATABASE_URL"):
        return url
    senha = quote(_obrigatoria("DB_SENHA_CATALOGO"), safe="")
    host = os.environ.get("DB_HOST") or "127.0.0.1"
    porta = os.environ.get("DB_PORTA") or "5432"
    return f"postgresql://catalogo_app:{senha}@{host}:{porta}/flora"


def interno_token() -> str:
    """Segredo das rotas /interno/* entre módulos (CONTRATOS §1, regra 5)."""
    segredo = _obrigatoria("INTERNO_TOKEN")
    if len(segredo.encode()) < SEGREDO_MIN_BYTES:
        raise ConfiguracaoAusente(f"INTERNO_TOKEN precisa de pelo menos {SEGREDO_MIN_BYTES} bytes")
    if segredo.startswith("troque-me"):
        raise ConfiguracaoAusente("INTERNO_TOKEN ainda é o valor de exemplo; gere um aleatório")
    return segredo


def segredo_sessao() -> str:
    """Segredo que assina o token de sessão (CONTRATOS C1). O catálogo só valida o token."""
    segredo = _obrigatoria("SESSAO_SEGREDO")
    if len(segredo.encode()) < SEGREDO_MIN_BYTES:
        raise ConfiguracaoAusente(f"SESSAO_SEGREDO precisa de pelo menos {SEGREDO_MIN_BYTES} bytes")
    if segredo.startswith("troque-me"):
        raise ConfiguracaoAusente("SESSAO_SEGREDO ainda é o valor de exemplo; gere um aleatório")
    return segredo
