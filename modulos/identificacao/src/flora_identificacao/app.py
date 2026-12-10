"""App FastAPI do módulo identificacao."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from . import banco, eventos, problemas, tarefas
from .limite import LimiteCorpo

MODULO = "identificacao"

# C4 e eventos são JSON pequenos; o limite vale antes de conferir o token.
LIMITE_CORPO = 64 * 1024


@asynccontextmanager
async def ciclo_de_vida(_: FastAPI):
    # Nada é aberto na subida: /saude responde sem banco e sem segredo.
    yield
    await banco.fechar()


app = FastAPI(title=f"flora-{MODULO}", lifespan=ciclo_de_vida)
app.add_middleware(
    LimiteCorpo,
    limite=LIMITE_CORPO,
    caminhos=("/eventos", "/interno/tarefas"),
    mensagem="Corpo grande demais.",
)
problemas.instalar(app)
app.include_router(tarefas.router)
app.include_router(eventos.router)


@app.get("/saude")
def saude() -> dict[str, str]:
    return {"modulo": MODULO, "status": "ok"}
