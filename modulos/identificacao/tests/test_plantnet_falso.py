"""AC-6: app plantnet-falso responde no formato do Pl@ntNet, por cenário e com latência."""

import time

import pytest
from fastapi.testclient import TestClient

from flora_identificacao import plantnet_falso
from flora_identificacao.provedor import palpite_plantnet


@pytest.fixture
def falso(monkeypatch):
    monkeypatch.delenv("PLANTNET_FALSO_CENARIO", raising=False)
    monkeypatch.delenv("PLANTNET_FALSO_LATENCIA_MS", raising=False)
    with TestClient(plantnet_falso.app) as c:
        c.post("/estatisticas/zerar")
        yield c


def enviar(cliente, nome="alta.jpg", chave="k"):
    return cliente.post(
        "/v2/identify/all",
        params={"api-key": chave} if chave else {},
        files={"images": (nome, b"foto", "image/jpeg")},
        data={"organs": "auto"},
    )


@pytest.mark.parametrize(
    ("arquivo", "status", "nome"),
    [
        ("alta.jpg", 200, "Opuntia dillenii"),
        ("baixa.jpg", 200, "Ipomoea imperati"),
        ("sinonimo.jpg", 200, "Caesalpinia echinata"),
        ("fora.jpg", 200, "Elaeis guineensis"),
        ("sem_planta.jpg", 404, None),
        ("cota.jpg", 429, None),
        ("erro.jpg", 500, None),
    ],
)
def test_cenario_pelo_nome_do_arquivo(falso, arquivo, status, nome) -> None:
    resposta = enviar(falso, arquivo)

    assert resposta.status_code == status
    if status == 200:
        corpo = resposta.json()
        assert palpite_plantnet(corpo).nome == nome
        assert corpo["results"][0]["score"] > 0
        assert "remainingIdentificationRequests" in corpo


def test_cenario_padrao_pelo_ambiente(falso, monkeypatch) -> None:
    monkeypatch.setenv("PLANTNET_FALSO_CENARIO", "cota")
    assert enviar(falso, "registro-qualquer.jpg").status_code == 429


def test_sem_api_key_responde_401(falso) -> None:
    assert enviar(falso, chave=None).status_code == 401


def test_latencia_configuravel_e_estatisticas(falso, monkeypatch) -> None:
    monkeypatch.setenv("PLANTNET_FALSO_LATENCIA_MS", "120,150")
    inicio = time.monotonic()
    enviar(falso)
    assert time.monotonic() - inicio >= 0.12
    assert falso.get("/estatisticas").json() == {"chamadas": 1, "em_curso": 0, "pico": 1}


def test_saude(falso) -> None:
    assert falso.get("/saude").json()["status"] == "ok"
