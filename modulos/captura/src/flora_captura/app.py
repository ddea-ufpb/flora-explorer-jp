"""App FastAPI do módulo captura."""

from fastapi import FastAPI

MODULO = "captura"

app = FastAPI(title=f"flora-{MODULO}")


@app.get("/saude")
def saude() -> dict[str, str]:
    return {"modulo": MODULO, "status": "ok"}
