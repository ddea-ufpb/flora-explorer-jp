"""Erros em application/problem+json (RFC 9457), como pede CONTRATOS.md §1, regra 6."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

TIPO_PROBLEMA = "application/problem+json"

_TITULOS = {
    400: "Requisição inválida",
    401: "Não autenticado",
    403: "Proibido",
    404: "Não encontrado",
    405: "Método não permitido",
    413: "Arquivo grande demais",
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
