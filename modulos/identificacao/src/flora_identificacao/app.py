"""App FastAPI do módulo identificacao."""

from fastapi import FastAPI

MODULO = "identificacao"

app = FastAPI(title=f"flora-{MODULO}")


@app.get("/saude")
def saude() -> dict[str, str]:
    return {"modulo": MODULO, "status": "ok"}
