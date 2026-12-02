"""App FastAPI do módulo catalogo."""

from fastapi import FastAPI

MODULO = "catalogo"

app = FastAPI(title=f"flora-{MODULO}")


@app.get("/saude")
def saude() -> dict[str, str]:
    return {"modulo": MODULO, "status": "ok"}
