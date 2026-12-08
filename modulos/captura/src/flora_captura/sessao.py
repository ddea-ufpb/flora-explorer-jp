"""Sessão anônima (CONTRATOS C1): o servidor emite o autor_id e o token; o aparelho só guarda.

Se o identificador nascesse no aparelho, qualquer um poderia escolher o autor_id de outro
(QUESTIONARIO 2.1).
"""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from fastapi import APIRouter, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

from . import config
from .problemas import Problema

ALGORITMO = "HS256"
PAPEIS = ("explorador", "gestor", "pesquisador", "escola")

router = APIRouter()
_bearer = HTTPBearer(auto_error=False)


class SessaoCriada(BaseModel):
    autor_id: uuid.UUID
    token: str
    expira_em: datetime


def emitir(
    autor_id: uuid.UUID, papel: str, segredo: str, validade: timedelta
) -> tuple[str, datetime]:
    if papel not in PAPEIS:
        raise ValueError(f"papel desconhecido: {papel}")
    agora = datetime.now(UTC)
    expira = agora + validade
    claims = {"sub": str(autor_id), "papel": papel, "iat": agora, "exp": expira}
    return jwt.encode(claims, segredo, algorithm=ALGORITMO), expira


@router.post("/sessao", status_code=201, response_model=SessaoCriada)
def criar_sessao() -> SessaoCriada:
    autor_id = uuid.uuid4()
    token, expira = emitir(
        autor_id,
        "explorador",
        config.segredo_sessao(),
        timedelta(days=config.VALIDADE_SESSAO_DIAS),
    )
    return SessaoCriada(autor_id=autor_id, token=token, expira_em=expira)


def _nao_autenticado(detalhe: str) -> Problema:
    return Problema(401, detalhe, headers={"WWW-Authenticate": "Bearer"})


def autor_atual(
    credenciais: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> uuid.UUID:
    """Valida o token de sessão e devolve o autor_id. Qualquer falha vira 401."""
    if credenciais is None or credenciais.scheme.lower() != "bearer":
        raise _nao_autenticado("Envie o token de sessão no cabeçalho Authorization: Bearer.")
    try:
        claims = jwt.decode(
            credenciais.credentials,
            config.segredo_sessao(),
            algorithms=[ALGORITMO],
            options={"require": ["exp", "iat", "sub"]},
        )
        if claims.get("papel") not in PAPEIS:
            raise jwt.InvalidTokenError("papel inválido")
        return uuid.UUID(claims["sub"])
    except (jwt.InvalidTokenError, ValueError):
        raise _nao_autenticado("Token de sessão inválido ou vencido.") from None
