"""C8: lista de espécies para o mapa."""

import uuid

import pytest

ROTA = "/interno/especies"


def test_lista_completa_com_os_campos_do_contrato(cliente, interno) -> None:
    resposta = cliente.get(f"{ROTA}?campos=id,nome_cientifico,origem", headers=interno)
    assert resposta.status_code == 200
    especies = resposta.json()
    assert len(especies) == 872
    assert {"id": 1613, "nome_cientifico": "Opuntia dillenii", "origem": "exotica"} in especies
    assert all(set(e) == {"id", "nome_cientifico", "origem"} for e in especies)
    assert cliente.get(ROTA, headers=interno).json() == especies


def test_so_os_campos_pedidos(cliente, interno) -> None:
    especies = cliente.get(f"{ROTA}?campos=id,origem", headers=interno).json()
    assert set(especies[0]) == {"id", "origem"}


@pytest.mark.parametrize("campos", ["", "fonte_reflora_id", "id,descricao", "id;DROP"])
def test_campo_desconhecido_da_422(cliente, interno, campos) -> None:
    assert cliente.get(ROTA, params={"campos": campos}, headers=interno).status_code == 422


def test_exige_token_interno(cliente, emitir_token) -> None:
    assert cliente.get(ROTA).status_code == 401
    token = emitir_token(uuid.uuid4())
    assert cliente.get(ROTA, headers={"Authorization": f"Bearer {token}"}).status_code == 401
