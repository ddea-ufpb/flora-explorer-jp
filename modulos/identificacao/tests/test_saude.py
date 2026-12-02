from fastapi.testclient import TestClient

from flora_identificacao.app import MODULO, app


def test_saude_responde_ok() -> None:
    resposta = TestClient(app).get("/saude")

    assert resposta.status_code == 200
    assert resposta.json() == {"modulo": "identificacao", "status": "ok"}
    assert MODULO == "identificacao"
