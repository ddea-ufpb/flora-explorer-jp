"""App FastAPI do módulo catalogo."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from . import banco, especies, eventos, leituras, problemas

MODULO = "catalogo"


@asynccontextmanager
async def ciclo_de_vida(_: FastAPI):
    # Nada é aberto na subida: /saude responde sem banco e sem segredo.
    yield
    banco.fechar()


app = FastAPI(title=f"flora-{MODULO}", lifespan=ciclo_de_vida)
problemas.instalar(app)
app.include_router(especies.router)
app.include_router(eventos.router)
app.include_router(leituras.router)


@app.get("/saude")
def saude() -> dict[str, str]:
    return {"modulo": MODULO, "status": "ok"}
