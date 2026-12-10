"""AC-1 do 02-04: C5 resolve pelo catálogo real (seed especie_catalogo)."""

import pytest

ROTA = "/interno/especies/resolver"


def test_binomio_exato_sem_diferenca_de_maiusculas(cliente, interno) -> None:
    resposta = cliente.get(ROTA, params={"nome_cientifico": "opuntia DILLENII"}, headers=interno)

    assert resposta.status_code == 200
    assert resposta.json() == {
        "especie_id": 1613,
        "nome_cientifico": "Opuntia dillenii",
        "origem": "exotica",
        "via": "exato",
    }


def test_nome_com_autor_e_espacos_extras(cliente, interno) -> None:
    resposta = cliente.get(
        ROTA, params={"nome_cientifico": "  Paubrasilia   echinata (Lam.) Gagnon"}, headers=interno
    )

    assert resposta.status_code == 200
    assert resposta.json()["especie_id"] == 602728
    assert resposta.json()["origem"] == "nativa"


def test_nome_fora_do_catalogo_da_404(cliente, interno) -> None:
    resposta = cliente.get(ROTA, params={"nome_cientifico": "Elaeis guineensis"}, headers=interno)

    assert resposta.status_code == 404
    assert resposta.headers["content-type"] == "application/problem+json"


@pytest.mark.parametrize("nome", ["", "   ", "x" * 301])
def test_nome_invalido_da_422(cliente, interno, nome) -> None:
    resposta = cliente.get(ROTA, params={"nome_cientifico": nome}, headers=interno)
    assert resposta.status_code == 422


@pytest.mark.parametrize(
    "cabecalhos",
    [
        {},
        {"Authorization": "Bearer token-errado-mas-com-mais-de-32-bytes-xx"},
        {"Authorization": "Basic dXN1YXJpbzpzZW5oYQ=="},
    ],
)
def test_sem_token_interno_da_401(cliente, cabecalhos) -> None:
    resposta = cliente.get(ROTA, params={"nome_cientifico": "Opuntia dillenii"}, headers=cabecalhos)
    assert resposta.status_code == 401


def test_sem_token_configurado_da_503(cliente, interno, monkeypatch) -> None:
    monkeypatch.delenv("INTERNO_TOKEN")
    resposta = cliente.get(ROTA, params={"nome_cientifico": "Opuntia dillenii"}, headers=interno)
    assert resposta.status_code == 503


def test_saude_sem_banco(monkeypatch) -> None:
    from fastapi.testclient import TestClient

    from flora_catalogo.app import app

    monkeypatch.delenv("DB_SENHA_CATALOGO", raising=False)
    monkeypatch.delenv("INTERNO_TOKEN", raising=False)
    with TestClient(app) as c:
        assert c.get("/saude").json() == {"modulo": "catalogo", "status": "ok"}


@pytest.mark.parametrize(
    "nome", ["Citrus × limon", "Citrus x limon", "citrus ×LIMON", "Citrus ×limon L."]
)
def test_hibrido_resolve_como_no_seed(cliente, interno, nome) -> None:
    resposta = cliente.get(ROTA, params={"nome_cientifico": nome}, headers=interno)

    assert resposta.status_code == 200
    assert resposta.json()["nome_cientifico"] == "Citrus ×limon"


def test_banco_fora_da_503_sem_deixar_pool_aberto(cliente, interno, monkeypatch) -> None:
    from flora_catalogo import banco, config

    monkeypatch.setenv("CATALOGO_DATABASE_URL", "postgresql://x:y@127.0.0.1:1/flora")
    config.database_url.cache_clear()
    banco.fechar()

    resposta = cliente.get(ROTA, params={"nome_cientifico": "Opuntia dillenii"}, headers=interno)

    assert resposta.status_code == 503
    assert banco._pool is None
