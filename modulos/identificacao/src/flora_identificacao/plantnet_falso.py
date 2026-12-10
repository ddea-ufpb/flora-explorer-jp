"""Duplo do Pl@ntNet para integração e carga (QUESTIONARIO 4.6, 4.7): `plantnet-falso`.

Uso: uvicorn flora_identificacao.plantnet_falso:app --port 8099

- `POST /v2/identify/{projeto}?api-key=…` com multipart `images`: responde no formato do Pl@ntNet.
  O cenário vem do nome do arquivo enviado (`alta.jpg`, `sem_planta.jpg`…) ou, se o nome não for
  um cenário, de `PLANTNET_FALSO_CENARIO` (padrão `alta`). Cenários em `respostas_plantnet`.
- Latência: `PLANTNET_FALSO_LATENCIA_MS` = `min,max` (ou um valor só), sorteada por chamada.
- `GET /estatisticas`: chamadas, em curso e pico de chamadas simultâneas, para o teste de carga
  mostrar que os workers nunca passam do semáforo.
"""

import asyncio
import os
import random
from pathlib import PurePath
from typing import Annotated

from fastapi import FastAPI, File, Query, UploadFile
from fastapi.responses import JSONResponse

from .respostas_plantnet import CENARIOS, cenario

app = FastAPI(title="plantnet-falso")

_estado = {"chamadas": 0, "em_curso": 0, "pico": 0}


def _latencia_s() -> float:
    bruto = os.environ.get("PLANTNET_FALSO_LATENCIA_MS", "0")
    partes = [float(p) for p in bruto.split(",") if p.strip()] or [0.0]
    minimo, maximo = partes[0], partes[-1]
    return random.uniform(minimo, max(minimo, maximo)) / 1000


def _escolher(nome_arquivo: str | None) -> str:
    candidato = PurePath(nome_arquivo or "").stem
    if candidato in CENARIOS:
        return candidato
    padrao = os.environ.get("PLANTNET_FALSO_CENARIO") or "alta"
    return padrao if padrao in CENARIOS else "alta"


@app.post("/v2/identify/{projeto}")
async def identificar(
    projeto: str,
    images: Annotated[list[UploadFile], File()],
    api_key: Annotated[str, Query(alias="api-key")] = "",
) -> JSONResponse:
    if not api_key:
        return JSONResponse(
            {"statusCode": 401, "error": "Unauthorized", "message": "Invalid API key"},
            status_code=401,
        )
    _estado["chamadas"] += 1
    _estado["em_curso"] += 1
    _estado["pico"] = max(_estado["pico"], _estado["em_curso"])
    try:
        await asyncio.sleep(_latencia_s())
        status, corpo = cenario(_escolher(images[0].filename))
    finally:
        _estado["em_curso"] -= 1
    if status == 200:
        corpo["query"]["project"] = projeto
    return JSONResponse(corpo, status_code=status)


@app.get("/estatisticas")
def estatisticas() -> dict[str, int]:
    return dict(_estado)


@app.post("/estatisticas/zerar")
def zerar() -> dict[str, int]:
    _estado.update(chamadas=0, em_curso=0, pico=0)
    return dict(_estado)


@app.get("/saude")
def saude() -> dict[str, str]:
    return {"modulo": "plantnet-falso", "status": "ok"}
