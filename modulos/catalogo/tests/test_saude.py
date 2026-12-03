from fastapi.testclient import TestClient

from flora_catalogo.app import MODULO, app


def test_saude_responde_ok() -> None:
    resposta = TestClient(app).get("/saude")

    assert resposta.status_code == 200
    assert resposta.json() == {"modulo": "catalogo", "status": "ok"}
    assert MODULO == "catalogo"
