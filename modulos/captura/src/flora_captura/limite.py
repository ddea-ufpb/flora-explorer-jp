"""Corta o corpo da requisição acima do limite, antes de o multipart ir todo para o disco.

Content-Length acima do limite responde 413 na hora; sem ele (chunked), conta os bytes que chegam
e interrompe ao passar. O tamanho exato da foto é conferido de novo na rota.
"""

from starlette.exceptions import HTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from .problemas import resposta
from .registros import MSG_TAMANHO


class _CorpoGrande(HTTPException):
    """HTTPException para o FastAPI repassar (outro erro no parse do corpo viraria 400)."""

    def __init__(self, mensagem: str) -> None:
        super().__init__(413, mensagem)


class LimiteCorpo:
    def __init__(
        self, app: ASGIApp, limite: int, caminhos: tuple[str, ...], mensagem: str = MSG_TAMANHO
    ):
        self.app = app
        self.limite = limite
        self.caminhos = caminhos
        self.mensagem = mensagem

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope.get("path") not in self.caminhos:
            await self.app(scope, receive, send)
            return

        cabecalhos = dict(scope.get("headers") or [])
        declarado = cabecalhos.get(b"content-length")
        if declarado is not None and declarado.isdigit() and int(declarado) > self.limite:
            await resposta(413, self.mensagem)(scope, receive, send)
            return

        recebido = 0
        iniciou = False

        async def receber() -> Message:
            nonlocal recebido
            mensagem = await receive()
            if mensagem["type"] == "http.request":
                recebido += len(mensagem.get("body", b""))
                if recebido > self.limite:
                    raise _CorpoGrande(self.mensagem)
            return mensagem

        async def enviar(mensagem: Message) -> None:
            nonlocal iniciou
            if mensagem["type"] == "http.response.start":
                iniciou = True
            await send(mensagem)

        try:
            await self.app(scope, receber, enviar)
        except _CorpoGrande:
            if not iniciou:
                await resposta(413, self.mensagem)(scope, receive, send)
