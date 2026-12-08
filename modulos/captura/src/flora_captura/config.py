"""Configuração da captura, lida do ambiente na primeira vez que é usada.

Nada é lido ao importar o módulo: a imagem precisa subir e responder /saude sem banco, sem S3 e
sem segredo (job `imagem` do CI). Segredo ausente ou fraco só falha quando uma rota precisa dele.
"""

import os
from dataclasses import dataclass
from functools import lru_cache
from urllib.parse import quote

TAMANHO_MAX_FOTO = 12 * 1024 * 1024  # 12 MB (QUESTIONARIO 3.1)
PRECISAO_MAX_M = 100.0  # QUESTIONARIO 3.3
DIVERGENCIA_EXIF_M = 200.0  # QUESTIONARIO 3.2
TOLERANCIA_FUTURO_S = 5 * 60  # mesma tolerância do CHECK de registro
VALIDADE_SESSAO_DIAS = 30  # CONTRATOS C1
SEGREDO_MIN_BYTES = 32
CODIGO_IBGE_JP = "2507507"


class ConfiguracaoAusente(RuntimeError):
    """Variável obrigatória faltando ou inválida."""


@dataclass(frozen=True)
class Config:
    database_url: str
    sessao_segredo: str
    s3_endpoint: str
    s3_acesso: str
    s3_segredo: str
    fotos_bucket: str


def _obrigatoria(nome: str) -> str:
    valor = os.environ.get(nome, "")
    if not valor:
        raise ConfiguracaoAusente(f"defina {nome} no ambiente")
    return valor


def _database_url() -> str:
    """CAPTURA_DATABASE_URL, senão o papel captura_app com DB_SENHA_CAPTURA, DB_HOST e DB_PORTA."""
    if url := os.environ.get("CAPTURA_DATABASE_URL"):
        return url
    senha = quote(_obrigatoria("DB_SENHA_CAPTURA"), safe="")
    host = os.environ.get("DB_HOST") or "127.0.0.1"
    porta = os.environ.get("DB_PORTA") or "5432"
    return f"postgresql://captura_app:{senha}@{host}:{porta}/flora"


def segredo_sessao() -> str:
    segredo = _obrigatoria("SESSAO_SEGREDO")
    if len(segredo.encode()) < SEGREDO_MIN_BYTES:
        raise ConfiguracaoAusente(f"SESSAO_SEGREDO precisa de pelo menos {SEGREDO_MIN_BYTES} bytes")
    if segredo.startswith("troque-me"):
        # Valor de exemplo do .env.example: com ele, qualquer um forjaria tokens de sessão.
        raise ConfiguracaoAusente("SESSAO_SEGREDO ainda é o valor de exemplo; gere um aleatório")
    return segredo


@lru_cache(maxsize=1)
def carregar() -> Config:
    return Config(
        database_url=_database_url(),
        sessao_segredo=segredo_sessao(),
        s3_endpoint=_obrigatoria("S3_ENDPOINT"),
        s3_acesso=_obrigatoria("S3_ACESSO_CAPTURA"),
        s3_segredo=_obrigatoria("S3_SEGREDO_CAPTURA"),
        fotos_bucket=os.environ.get("FOTOS_BUCKET") or "flora-fotos",
    )
