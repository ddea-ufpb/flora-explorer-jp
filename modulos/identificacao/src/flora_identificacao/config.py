"""Configuração da identificação, lida do ambiente na primeira vez que é usada.

Nada é lido ao importar o módulo: a imagem precisa subir e responder /saude sem banco e sem
segredo (job `imagem` do CI). Variável ausente ou inválida só falha quando alguém precisa dela.
"""

import os
from decimal import Decimal, InvalidOperation
from functools import lru_cache
from urllib.parse import quote

SEGREDO_MIN_BYTES = 32

# Provedor (QUESTIONARIO 4.1, 4.5, 4.7)
TIMEOUT_PROVEDOR_S = 10.0
TENTATIVAS_MAX = 3
ESPERAS_S = (2, 8, 30)  # espera depois da 1ª e da 2ª falha (com variação); a 3ª rejeita
VARIACAO_MEIA_NOITE_S = 300  # 429 ou orçamento esgotado: volta entre 00:00 e 00:05 UTC
PRAZO_TAREFA_S = 120  # tarefa em_andamento além disso volta a ser pega (e conta tentativa)
TAMANHO_MAX_FOTO = 15 * 1024 * 1024  # a captura entrega ≤ 1600 px; o limite só evita abuso

# Chamadas a outros módulos e saída (CONTRATOS §1, regra 4)
TIMEOUT_HTTP_S = 5.0
ESPERA_SAIDA_MAX_S = 600
DESTINOS_EVENTO = ("captura", "catalogo", "mapa")

LIMIAR_PADRAO = Decimal("0.75")  # calibrado com o gabarito (gabarito/respostas/README.md)
ORCAMENTO_DIA_PADRAO = 450
SIMULTANEAS_PADRAO = 10
SIMULTANEAS_MAX = 20  # limite do Pl@ntNet por cliente


class ConfiguracaoAusente(RuntimeError):
    """Variável obrigatória faltando ou inválida."""


def _obrigatoria(nome: str) -> str:
    valor = os.environ.get(nome, "")
    if not valor:
        raise ConfiguracaoAusente(f"defina {nome} no ambiente")
    return valor


@lru_cache(maxsize=1)
def database_url() -> str:
    """IDENTIFICACAO_DATABASE_URL, senão o papel identificacao_app com DB_SENHA_IDENTIFICACAO."""
    if url := os.environ.get("IDENTIFICACAO_DATABASE_URL"):
        return url
    senha = quote(_obrigatoria("DB_SENHA_IDENTIFICACAO"), safe="")
    host = os.environ.get("DB_HOST") or "127.0.0.1"
    porta = os.environ.get("DB_PORTA") or "5432"
    return f"postgresql://identificacao_app:{senha}@{host}:{porta}/flora"


def interno_token() -> str:
    """Segredo das rotas /interno/* e /eventos entre módulos (CONTRATOS §1, regra 5)."""
    segredo = _obrigatoria("INTERNO_TOKEN")
    if len(segredo.encode()) < SEGREDO_MIN_BYTES:
        raise ConfiguracaoAusente(f"INTERNO_TOKEN precisa de pelo menos {SEGREDO_MIN_BYTES} bytes")
    if segredo.startswith("troque-me"):
        raise ConfiguracaoAusente("INTERNO_TOKEN ainda é o valor de exemplo; gere um aleatório")
    return segredo


def url_destino(destino: str) -> str | None:
    """URL base de outro módulo (CAPTURA_URL, CATALOGO_URL, MAPA_URL), ou None."""
    valor = os.environ.get(f"{destino.upper()}_URL", "").rstrip("/")
    return valor or None


def url_obrigatoria(destino: str) -> str:
    url = url_destino(destino)
    if url is None:
        raise ConfiguracaoAusente(f"defina {destino.upper()}_URL no ambiente")
    return url


def limiar() -> Decimal:
    """Limiar de confiança em vigor (QUESTIONARIO 4.2), entre 0 e 1."""
    bruto = os.environ.get("LIMIAR") or str(LIMIAR_PADRAO)
    try:
        valor = Decimal(bruto)
    except InvalidOperation:
        raise ConfiguracaoAusente("LIMIAR precisa ser um número entre 0 e 1") from None
    if not Decimal(0) <= valor <= Decimal(1):
        raise ConfiguracaoAusente("LIMIAR precisa ser um número entre 0 e 1")
    return valor.quantize(Decimal("0.0001"))


def _inteiro(nome: str, padrao: int, minimo: int, maximo: int | None = None) -> int:
    bruto = os.environ.get(nome) or str(padrao)
    try:
        valor = int(bruto)
    except ValueError:
        raise ConfiguracaoAusente(f"{nome} precisa ser inteiro") from None
    if valor < minimo or (maximo is not None and valor > maximo):
        faixa = f"entre {minimo} e {maximo}" if maximo is not None else f">= {minimo}"
        raise ConfiguracaoAusente(f"{nome} precisa ser {faixa}")
    return valor


def orcamento_dia() -> int:
    """Chamadas ao provedor por dia UTC (QUESTIONARIO 4.7: 450, margem sobre os 500 da cota)."""
    return _inteiro("ORCAMENTO_DIA", ORCAMENTO_DIA_PADRAO, 1)


def simultaneas() -> int:
    """Chamadas simultâneas ao provedor (QUESTIONARIO 4.7: 10, metade das 20 permitidas)."""
    return _inteiro("SIMULTANEAS", SIMULTANEAS_PADRAO, 1, SIMULTANEAS_MAX)


def identificador() -> str:
    return os.environ.get("IDENTIFICADOR") or "plantnet"


def plantnet_url() -> str:
    return (os.environ.get("PLANTNET_URL") or "https://my-api.plantnet.org").rstrip("/")


def plantnet_chave() -> str:
    """Chave da conta do Pl@ntNet: só no .env ou nos secrets, nunca no repositório (4.1)."""
    return _obrigatoria("PLANTNET_CHAVE")


def plantnet_projeto() -> str:
    projeto = os.environ.get("PLANTNET_PROJETO") or "all"
    if not projeto.replace("-", "").replace("_", "").isalnum():
        raise ConfiguracaoAusente("PLANTNET_PROJETO inválido")
    return projeto
