"""App FastAPI do módulo mapa."""

from fastapi import FastAPI

MODULO = "mapa"

app = FastAPI(title=f"flora-{MODULO}")


@app.get("/saude")
def saude() -> dict[str, str]:
    return {"modulo": MODULO, "status": "ok"}
