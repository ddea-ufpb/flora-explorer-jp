"""Autenticação das rotas entre módulos (CONTRATOS §1, regra 5): só com o INTERNO_TOKEN.

Token de sessão da PWA não serve: a comparação é com o segredo entre módulos, em tempo constante.
"""

import hmac
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from . import config
from .problemas import Problema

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
