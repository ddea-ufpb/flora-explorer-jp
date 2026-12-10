"""Nome do provedor → espécie do catálogo (QUESTIONARIO 4.3; CONTRATOS C5, C6).

Ordem: binômio exato no catálogo (C5); senão cada equivalente de alta confiança do mapa (C6),
também por C5. Vale o primeiro encontrado. Os sinônimos do REFLORA (passo 3) chegam pelo próprio
C5 (`via = sinonimo_reflora`) quando o catálogo os carregar.

Falha do catálogo ou do mapa não é "sem correspondência": vira `FalhaTemporaria` e a tarefa tenta
de novo, para um módulo fora do ar não marcar registros como não identificados.
"""

import httpx

from . import config
from .provedor import FalhaTemporaria


def _cabecalhos() -> dict[str, str]:
    return {"Authorization": f"Bearer {config.interno_token()}"}


async def _get(http: httpx.AsyncClient, url: str, params: dict) -> httpx.Response:
    try:
        return await http.get(url, params=params, headers=_cabecalhos())
    except httpx.HTTPError as erro:
        raise FalhaTemporaria(f"{url}: {type(erro).__name__}") from None


async def _especie(http: httpx.AsyncClient, nome: str) -> int | None:
    url = f"{config.url_obrigatoria('catalogo')}/interno/especies/resolver"
    resposta = await _get(http, url, {"nome_cientifico": nome})
    if resposta.status_code == 404:
        return None
    if resposta.status_code != 200:
        raise FalhaTemporaria(f"C5 respondeu {resposta.status_code}")
    try:
        return int(resposta.json()["especie_id"])
    except (ValueError, KeyError, TypeError):
        raise FalhaTemporaria("C5 respondeu sem especie_id válido") from None


async def _equivalentes(http: httpx.AsyncClient, nome: str) -> list[str]:
    url = f"{config.url_obrigatoria('mapa')}/interno/equivalencias"
    resposta = await _get(http, url, {"binomio": nome})
    if resposta.status_code != 200:
        raise FalhaTemporaria(f"C6 respondeu {resposta.status_code}")
    try:
        pares = resposta.json()
        return [
            str(p["binomio"])
            for p in pares
            if p.get("mesma_especie") is True and str(p.get("binomio") or "").strip()
        ]
    except (ValueError, KeyError, TypeError, AttributeError):
        raise FalhaTemporaria("C6 respondeu fora do contrato") from None


async def resolver(http: httpx.AsyncClient, nome: str) -> int | None:
    """especie_id do catálogo para o nome, ou None se não houver correspondência."""
    especie = await _especie(http, nome)
    if especie is not None:
        return especie
    for equivalente in await _equivalentes(http, nome):
        especie = await _especie(http, equivalente)
        if especie is not None:
            return especie
    return None
