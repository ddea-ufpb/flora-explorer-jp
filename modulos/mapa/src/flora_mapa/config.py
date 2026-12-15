"""Configuração do mapa, lida do ambiente na primeira vez que é usada.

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
    """MAPA_DATABASE_URL, senão o papel mapa_app com DB_SENHA_MAPA."""
    if url := os.environ.get("MAPA_DATABASE_URL"):
        return url
    senha = quote(_obrigatoria("DB_SENHA_MAPA"), safe="")
    host = os.environ.get("DB_HOST") or "127.0.0.1"
    porta = os.environ.get("DB_PORTA") or "5432"
    return f"postgresql://mapa_app:{senha}@{host}:{porta}/flora"


def interno_token() -> str:
    """Segredo das rotas /interno/* entre módulos (CONTRATOS §1, regra 5)."""
    segredo = _obrigatoria("INTERNO_TOKEN")
    if len(segredo.encode()) < SEGREDO_MIN_BYTES:
        raise ConfiguracaoAusente(f"INTERNO_TOKEN precisa de pelo menos {SEGREDO_MIN_BYTES} bytes")
    if segredo.startswith("troque-me"):
        raise ConfiguracaoAusente("INTERNO_TOKEN ainda é o valor de exemplo; gere um aleatório")
    return segredo


ATRASO_PADRAO_H = 24
ATRASO_MAX_H = 24 * 365


def atraso_publicacao_h() -> int:
    """Horas entre a captura e a publicação na célula (QUESTIONARIO 2.5). 0 só na demo e no e2e."""
    bruto = os.environ.get("ATRASO_PUBLICACAO_H") or str(ATRASO_PADRAO_H)
    if not (bruto.isascii() and bruto.isdigit() and int(bruto) <= ATRASO_MAX_H):
        raise ConfiguracaoAusente(
            f"ATRASO_PUBLICACAO_H precisa ser um inteiro de 0 a {ATRASO_MAX_H}"
        )
    return int(bruto)


def catalogo_url() -> str:
    """Endereço do catálogo, para copiar as espécies (C8)."""
    return _obrigatoria("CATALOGO_URL").rstrip("/")
