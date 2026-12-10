"""Duplos HTTP da identificação (CONTRATOS §6): um `httpx.MockTransport` roteando por host.

- `captura.teste`: C3 (`GET /interno/registros/{id}/foto` → URL em `fotos.teste`) e `POST /eventos`;
- `fotos.teste`: a foto (bytes fixos);
- `catalogo.teste`: C5 com dicionário fixo, e `POST /eventos`;
- `mapa.teste`: C6 com 2 pares reais do seed, e `POST /eventos`;
- `plantnet.teste`: Pl@ntNet com fila de cenários, latência e contador de chamadas simultâneas.

Hosts em `fora_do_ar` respondem 503. `respostas_eventos[host]` é uma fila de status para
`POST /eventos` (vazia = 202).
"""

import asyncio
import json
import random
from collections import defaultdict, deque
from datetime import UTC, datetime, timedelta

import httpx

from flora_identificacao.respostas_plantnet import cenario

TOKEN_TESTE = "token-interno-de-teste-entre-modulos-com-48-bytes!!"
CHAVE_PLANTNET = "chave-plantnet-de-teste-nao-deve-vazar"
FOTO = b"\xff\xd8\xff\xe0jpeg-falso-de-teste\xff\xd9"

URLS = {
    "CAPTURA_URL": "http://captura.teste",
    "CATALOGO_URL": "http://catalogo.teste",
    "MAPA_URL": "http://mapa.teste",
}
PLANTNET_URL = "http://plantnet.teste"

# C5: espécies do catálogo da PB usadas nos cenários (chave em minúsculas).
CATALOGO = {
    "opuntia dillenii": 101,
    "ipomoea imperati": 102,
    "paubrasilia echinata": 103,
    "kalanchoe pinnata": 104,
}
# C6: pares mesma_especie de confiança alta (CONTRATOS C6), nos dois sentidos.
_PARES = [
    ("Caesalpinia echinata", "Paubrasilia echinata"),
    ("Bryophyllum calycinum", "Kalanchoe pinnata"),
]
EQUIVALENCIAS: dict[str, list[str]] = defaultdict(list)
for _a, _b in _PARES:
    EQUIVALENCIAS[_a.lower()].append(_b)
    EQUIVALENCIAS[_b.lower()].append(_a)


def _json(status: int, corpo) -> httpx.Response:
    return httpx.Response(status, json=corpo)


class Duplos:
    def __init__(self, cenario_padrao: str = "alta", latencia_ms: tuple[int, int] = (0, 0)):
        self.cenario_padrao = cenario_padrao
        self.cenarios: deque[str] = deque()
        self.latencia_ms = latencia_ms
        self.fora_do_ar: set[str] = set()
        self.respostas_eventos: dict[str, deque[int]] = defaultdict(deque)
        self.eventos: list[tuple[str, dict, dict]] = []  # (host, cabeçalhos, corpo)
        self.requisicoes: list[httpx.Request] = []
        self.chamadas_plantnet = 0
        self.em_curso = 0
        self.pico = 0

    def cliente(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(transport=httpx.MockTransport(self), timeout=5)

    async def __call__(self, req: httpx.Request) -> httpx.Response:
        self.requisicoes.append(req)
        host = req.url.host
        if host.split(".")[0] in self.fora_do_ar:
            return _json(503, {"title": "Serviço indisponível"})
        if req.url.path == "/eventos" and req.method == "POST":
            self.eventos.append((host, dict(req.headers), json.loads(req.content)))
            fila = self.respostas_eventos[host]
            return _json(fila.popleft() if fila else 202, {})
        if host == "plantnet.teste":
            return await self._plantnet(req)
        if host == "fotos.teste":
            return httpx.Response(200, content=FOTO, headers={"content-type": "image/jpeg"})
        if req.headers.get("authorization") != f"Bearer {TOKEN_TESTE}":
            return _json(401, {"title": "Não autenticado"})
        if host == "captura.teste" and req.url.path.endswith("/foto"):
            registro = req.url.path.split("/")[3]
            expira = (datetime.now(UTC) + timedelta(minutes=5)).isoformat()
            return _json(200, {"url": f"http://fotos.teste/{registro}.jpg", "expira_em": expira})
        if host == "catalogo.teste" and req.url.path == "/interno/especies/resolver":
            nome = req.url.params.get("nome_cientifico", "")
            especie = CATALOGO.get(nome.lower())
            if especie is None:
                return _json(404, {"title": "Não encontrado"})
            return _json(
                200,
                {
                    "especie_id": especie,
                    "nome_cientifico": nome,
                    "origem": "nativa",
                    "via": "exato",
                },
            )
        if host == "mapa.teste" and req.url.path == "/interno/equivalencias":
            binomio = req.url.params.get("binomio", "")
            pares = [
                {"binomio": b, "mesma_especie": True, "confianca": "alta"}
                for b in EQUIVALENCIAS.get(binomio.lower(), [])
            ]
            return _json(200, pares)
        return _json(404, {"title": "rota desconhecida no duplo"})

    async def _plantnet(self, req: httpx.Request) -> httpx.Response:
        nome = self.cenarios.popleft() if self.cenarios else self.cenario_padrao
        self.chamadas_plantnet += 1
        self.em_curso += 1
        self.pico = max(self.pico, self.em_curso)
        try:
            minimo, maximo = self.latencia_ms
            if maximo:
                await asyncio.sleep(random.uniform(minimo, maximo) / 1000)
            if nome == "timeout":
                raise httpx.ReadTimeout("tempo esgotado", request=req)
            status, corpo = cenario(nome)
        finally:
            self.em_curso -= 1
        return _json(status, corpo)
