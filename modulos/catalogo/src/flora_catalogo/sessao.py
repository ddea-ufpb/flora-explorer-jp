"""Validação do token de sessão emitido pela captura (CONTRATOS C1). O catálogo não emite token."""

import uuid
from typing import Annotated

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from . import config
from .problemas import Problema

ALGORITMO = "HS256"
PAPEIS = ("explorador", "gestor", "pesquisador", "escola")

_bearer = HTTPBearer(auto_error=False)


def _nao_autenticado(detalhe: str) -> Problema:
    return Problema(401, detalhe, headers={"WWW-Authenticate": "Bearer"})


def autor_atual(
    credenciais: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> uuid.UUID:
    """Valida o token de sessão e devolve o autor_id. Qualquer falha vira 401."""
    if credenciais is None:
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
