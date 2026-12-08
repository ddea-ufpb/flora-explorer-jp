"""Erros em application/problem+json (RFC 9457), como pede CONTRATOS.md §1, regra 6."""

import logging

import psycopg
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from minio.error import MinioException
from psycopg_pool import PoolTimeout
from starlette.exceptions import HTTPException as StarletteHTTPException

from .config import ConfiguracaoAusente

log = logging.getLogger(__name__)

TIPO_PROBLEMA = "application/problem+json"

_TITULOS = {
    400: "Requisição inválida",
    401: "Não autenticado",
    403: "Proibido",
    404: "Não encontrado",
    405: "Método não permitido",
    413: "Arquivo grande demais",
    409: "Conflito",
    415: "Formato não aceito",
    422: "Dados recusados",
    500: "Erro interno",
    503: "Serviço indisponível",
}


class Problema(Exception):
    def __init__(self, status: int, detail: str, *, tipo: str = "about:blank", headers=None):
        super().__init__(detail)
        self.status = status
        self.detail = detail
        self.tipo = tipo
        self.headers = headers or {}


def resposta(status: int, detail: str, tipo: str = "about:blank", headers=None) -> JSONResponse:
    corpo = {
        "type": tipo,
        "title": _TITULOS.get(status, "Erro"),
        "status": status,
        "detail": detail,
    }
    return JSONResponse(corpo, status_code=status, media_type=TIPO_PROBLEMA, headers=headers)


def instalar(app: FastAPI) -> None:
    @app.exception_handler(Problema)
    async def _problema(_: Request, erro: Problema) -> JSONResponse:
        return resposta(erro.status, erro.detail, erro.tipo, erro.headers)

    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, erro: StarletteHTTPException) -> JSONResponse:
        detail = erro.detail if isinstance(erro.detail, str) else _TITULOS.get(erro.status_code, "")
        return resposta(erro.status_code, detail, headers=getattr(erro, "headers", None))

    @app.exception_handler(RequestValidationError)
    async def _validacao(_: Request, erro: RequestValidationError) -> JSONResponse:
        # Só local e mensagem: o valor enviado (que pode ser coordenada) não volta na resposta.
        partes = []
        for item in erro.errors():
            local = ".".join(str(p) for p in item.get("loc", ()) if p not in ("body", "query"))
            partes.append(f"{local}: {item.get('msg', 'inválido')}")
        return resposta(422, "; ".join(partes) or "dados inválidos")

    # Banco, S3 ou configuração fora do ar: 503 em problem+json, que a fila offline do aparelho
    # entende como "tente de novo". Detalhe técnico só no log.
    @app.exception_handler(psycopg.Error)
    @app.exception_handler(PoolTimeout)
    @app.exception_handler(MinioException)
    @app.exception_handler(ConfiguracaoAusente)
    async def _indisponivel(_: Request, erro: Exception) -> JSONResponse:
        log.error("dependência indisponível: %s", type(erro).__name__)
        return resposta(503, "Serviço temporariamente indisponível; tente de novo.")

    @app.exception_handler(Exception)
    async def _interno(_: Request, erro: Exception) -> JSONResponse:
        log.exception("erro interno", exc_info=erro)
        return resposta(500, "Erro interno.")
