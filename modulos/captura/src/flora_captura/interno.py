"""Rotas entre módulos (CONTRATOS §1, regra 5): só com o INTERNO_TOKEN, nunca com token de sessão.

C3: GET /interno/registros/{id}/foto → URL assinada de 5 min da foto comprimida e sem EXIF.
"""

import hmac
import uuid
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.concurrency import run_in_threadpool
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

from . import armazenamento, banco, config
from .problemas import Problema

router = APIRouter()
_bearer = HTTPBearer(auto_error=False)


def modulo_interno(
    credenciais: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> None:
    esperado = config.interno_token().encode()
    recebido = (credenciais.credentials if credenciais else "").encode()
    if not hmac.compare_digest(recebido, esperado):
        raise Problema(
            401,
            "Rota interna: envie o token entre módulos.",
            headers={"WWW-Authenticate": "Bearer"},
        )


class FotoAssinada(BaseModel):
    url: str
    expira_em: datetime


def _chave_final(registro_id: uuid.UUID) -> str | None:
    with banco.pool().connection() as conn:
        linha = conn.execute(
            "SELECT foto_chave FROM registro WHERE id = %s", (registro_id,)
        ).fetchone()
    if linha is None or not linha[0].startswith("registros/"):
        return None
    return linha[0]


@router.get(
    "/interno/registros/{registro_id}/foto",
    response_model=FotoAssinada,
    dependencies=[Depends(modulo_interno)],
)
async def foto_para_identificacao(registro_id: uuid.UUID) -> FotoAssinada:
    chave = await run_in_threadpool(_chave_final, registro_id)
    if chave is None:
        # Inexistente, apagado ou ainda sem a versão comprimida: a identificação tenta depois.
        raise Problema(404, "Registro sem foto final.")
    validade = config.VALIDADE_URL_FOTO_S
    # A identificação está na rede interna: URL com o endpoint interno, não o público da PWA.
    url = armazenamento.padrao().url_assinada(chave, validade, publica=False)
    return FotoAssinada(url=url, expira_em=datetime.now(UTC) + timedelta(seconds=validade))
