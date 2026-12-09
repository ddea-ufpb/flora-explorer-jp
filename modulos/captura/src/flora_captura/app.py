"""App FastAPI do módulo captura."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from . import banco, eventos, interno, problemas, registros, sessao
from .config import TAMANHO_MAX_FOTO
from .limite import LimiteCorpo

MODULO = "captura"

# Folga para os campos de texto e os delimitadores do multipart, além da foto de até 12 MB.
LIMITE_CORPO = TAMANHO_MAX_FOTO + 256 * 1024
LIMITE_EVENTO = 64 * 1024


@asynccontextmanager
async def ciclo_de_vida(_: FastAPI):
    # Nada é aberto na subida: /saude responde sem banco, sem S3 e sem segredo.
    yield
    banco.fechar()


app = FastAPI(title=f"flora-{MODULO}", lifespan=ciclo_de_vida)
app.add_middleware(LimiteCorpo, limite=LIMITE_CORPO, caminhos=("/registros",))
# Eventos são pequenos; o limite vale antes de conferir o token (o corpo é lido antes da rota).
app.add_middleware(
    LimiteCorpo, limite=LIMITE_EVENTO, caminhos=("/eventos",), mensagem="Evento grande demais."
)
problemas.instalar(app)
app.include_router(sessao.router)
app.include_router(registros.router)
app.include_router(interno.router)
app.include_router(eventos.router)


@app.get("/saude")
def saude() -> dict[str, str]:
    return {"modulo": MODULO, "status": "ok"}
