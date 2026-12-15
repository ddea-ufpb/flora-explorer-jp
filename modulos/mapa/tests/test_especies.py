"""Cópia das espécies do catálogo (C8). O catálogo é um duplo: httpx.MockTransport."""

import httpx
import pytest

from flora_mapa import banco, especies

VALIDA = [
    {"id": 900000001, "nome_cientifico": "Nativa teste", "origem": "nativa"},
    {"id": 900000002, "nome_cientifico": "Exotica teste", "origem": "exotica"},
]


@pytest.fixture
def copia_original(mapa):
    """Guarda e devolve a cópia que o banco local já tiver."""
    antes = mapa.consulta("SELECT id, nome_cientifico, origem FROM especie")
    yield
    mapa.db.execute("DELETE FROM especie")
    with mapa.db.cursor() as cursor:
        cursor.executemany(
            "INSERT INTO especie (id, nome_cientifico, origem) VALUES (%s, %s, %s)", antes
        )


def catalogo(resposta) -> httpx.Client:
    def atender(pedido: httpx.Request) -> httpx.Response:
        assert pedido.url.path == "/interno/especies"
        assert pedido.headers["authorization"].startswith("Bearer ")
        if isinstance(resposta, Exception):
            raise resposta
        return resposta

    return httpx.Client(transport=httpx.MockTransport(atender))


def copia(mapa):
    return mapa.consulta("SELECT id, origem FROM especie ORDER BY id")


def test_troca_a_copia_inteira(mapa, copia_original) -> None:
    assert especies.copiar(banco.pool(), catalogo(httpx.Response(200, json=VALIDA))) == 2
    assert copia(mapa) == [(900000001, "nativa"), (900000002, "exotica")]
    nova = [{**VALIDA[0], "origem": "exotica_invasora"}]
    especies.copiar(banco.pool(), catalogo(httpx.Response(200, json=nova)))
    assert copia(mapa) == [(900000001, "exotica_invasora")]


@pytest.mark.parametrize(
    "resposta",
    [
        httpx.Response(200, json=[]),
        httpx.Response(200, json=[{"id": 1}]),
        httpx.Response(200, json=[{**VALIDA[0], "origem": "marciana"}]),
        httpx.Response(200, text="<html>"),
        httpx.Response(503),
        httpx.ConnectError("fora"),
    ],
)
def test_falha_mantem_a_copia_anterior(mapa, copia_original, resposta) -> None:
    especies.copiar(banco.pool(), catalogo(httpx.Response(200, json=VALIDA)))
    antes = copia(mapa)
    with pytest.raises((httpx.HTTPError, ValueError)):
        especies.copiar(banco.pool(), catalogo(resposta))
    assert copia(mapa) == antes
