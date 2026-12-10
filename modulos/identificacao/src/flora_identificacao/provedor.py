"""Adaptador do identificador de plantas (QUESTIONARIO 4.1, 4.4, 4.5).

A interface `Identificador` aceita outros provedores; só o Pl@ntNet está implementado (o
iNaturalist não tem API pública do modelo). O provedor é escolhido por `IDENTIFICADOR`.

Respostas do Pl@ntNet (`POST /v2/identify/{projeto}`):
- 200: `results[]` em ordem de `score`; o melhor é `results[0]`;
- 404 "Species not found": não reconheceu planta → `Palpite` vazio (não é falha);
- 429: cota do dia esgotada → `CotaEsgotada` (a tarefa espera a 00:00 UTC sem gastar tentativa);
- timeout, 5xx, rede ou outro status → `FalhaTemporaria` (conta tentativa).

A chave vai na query (`api-key`), como a API exige. Por isso a URL nunca é registrada com a query:
nem nas mensagens de erro daqui nem no log de requisições do httpx, que é silenciado.
"""

import json
import logging
from dataclasses import dataclass, field
from decimal import ROUND_DOWN, Decimal
from typing import Protocol

import httpx

from . import config

log = logging.getLogger(__name__)
# O httpx registra em INFO cada requisição com a URL completa, que inclui a api-key.
logging.getLogger("httpx").setLevel(logging.WARNING)


class CotaEsgotada(Exception):
    """O provedor recusou por cota (HTTP 429)."""


class FalhaTemporaria(Exception):
    """Timeout, 5xx ou rede: vale tentar de novo mais tarde. A mensagem nunca tem a chave."""


@dataclass(frozen=True)
class Palpite:
    nome: str | None  # binômio sem autor, ou None quando o provedor não reconheceu planta
    confianca: Decimal  # 0–1, 4 casas, arredondado para baixo (nunca exagera a confiança)
    bruta: dict = field(default_factory=dict)  # resposta do provedor, sem imagens de referência
    provedor: str = "plantnet"


class Identificador(Protocol):
    nome: str

    async def identificar(self, foto: bytes, nome_arquivo: str) -> Palpite: ...


def confianca(valor) -> Decimal:
    numero = Decimal(str(valor or 0))
    numero = min(max(numero, Decimal(0)), Decimal(1))
    return numero.quantize(Decimal("0.0001"), rounding=ROUND_DOWN)


def sem_imagens(resposta: dict) -> dict:
    """Tira `results[].images` (imagens de referência do Pl@ntNet, que não guardamos: 4.4)."""
    limpa = dict(resposta)
    if isinstance(limpa.get("results"), list):
        limpa["results"] = [
            {k: v for k, v in r.items() if k != "images"} if isinstance(r, dict) else r
            for r in limpa["results"]
        ]
    return limpa


def palpite_plantnet(corpo: dict) -> Palpite:
    """Melhor resultado de uma resposta 200 do Pl@ntNet."""
    resultados = corpo.get("results") or []
    bruta = sem_imagens(corpo)
    if not resultados:
        return Palpite(None, Decimal(0), bruta)
    melhor = resultados[0]
    try:
        nome = ((melhor.get("species") or {}).get("scientificNameWithoutAuthor") or "").strip()
        return Palpite(nome[:300] or None, confianca(melhor.get("score")), bruta)
    except (AttributeError, TypeError, ArithmeticError):  # InvalidOperation é ArithmeticError
        raise FalhaTemporaria("Pl@ntNet respondeu fora do formato esperado") from None


class PlantNet:
    nome = "plantnet"

    def __init__(self, http: httpx.AsyncClient, url: str, chave: str, projeto: str = "all"):
        self._http = http
        self._url = f"{url.rstrip('/')}/v2/identify/{projeto}"
        self._chave = chave

    async def identificar(self, foto: bytes, nome_arquivo: str) -> Palpite:
        try:
            resposta = await self._http.post(
                self._url,
                params={"api-key": self._chave, "include-related-images": "false"},
                files={"images": (nome_arquivo, foto, "image/jpeg")},
                data={"organs": "auto"},
                timeout=config.TIMEOUT_PROVEDOR_S,
            )
        except httpx.TimeoutException:
            raise FalhaTemporaria(f"tempo esgotado ({config.TIMEOUT_PROVEDOR_S:g} s)") from None
        except httpx.HTTPError as erro:
            # str(erro) pode citar a URL; só o tipo vai adiante.
            raise FalhaTemporaria(f"erro de rede ({type(erro).__name__})") from None

        status = resposta.status_code
        if status == 429:
            raise CotaEsgotada("cota diária do Pl@ntNet esgotada (429)")
        if status == 404:
            return Palpite(None, Decimal(0), _json_ou_vazio(resposta))
        if status != 200:
            raise FalhaTemporaria(f"Pl@ntNet respondeu {status}")
        corpo = _json_ou_vazio(resposta)
        if not corpo:
            raise FalhaTemporaria("Pl@ntNet respondeu 200 sem JSON válido")
        return palpite_plantnet(corpo)


def _json_ou_vazio(resposta: httpx.Response) -> dict:
    try:
        corpo = resposta.json()
    except (json.JSONDecodeError, UnicodeDecodeError):
        return {}
    return corpo if isinstance(corpo, dict) else {}


def adaptador(http: httpx.AsyncClient) -> Identificador:
    """Provedor configurado em IDENTIFICADOR (padrão: plantnet)."""
    escolhido = config.identificador()
    if escolhido == "plantnet":
        return PlantNet(
            http, config.plantnet_url(), config.plantnet_chave(), config.plantnet_projeto()
        )
    raise config.ConfiguracaoAusente(
        f"IDENTIFICADOR={escolhido!r} não implementado (disponível: plantnet)"
    )
