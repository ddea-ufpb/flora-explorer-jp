"""AC-2 do 02-04: C6 devolve só os pares mesma_especie de confiança alta (seed)."""

import pytest

ROTA = "/interno/equivalencias"


def test_par_do_seed_pelos_dois_lados(cliente, interno) -> None:
    ida = cliente.get(ROTA, params={"binomio": "Caesalpinia echinata"}, headers=interno)
    volta = cliente.get(ROTA, params={"binomio": "paubrasilia ECHINATA"}, headers=interno)

    assert ida.status_code == 200
    assert ida.json() == [
        {"binomio": "Paubrasilia echinata", "mesma_especie": True, "confianca": "alta"}
    ]
    assert volta.json() == [
        {"binomio": "Caesalpinia echinata", "mesma_especie": True, "confianca": "alta"}
    ]


def test_par_que_nao_e_mesma_especie_ou_nao_e_alta_nao_aparece(cliente, interno, conn) -> None:
    excluidos = conn.execute(
        "SELECT binomio_a FROM especie_equivalencia WHERE NOT mesma_especie OR confianca <> 'alta'"
    ).fetchall()
    for (binomio,) in excluidos[:10]:
        devolvidos = cliente.get(ROTA, params={"binomio": binomio}, headers=interno).json()
        permitidos = {
            outro
            for (outro,) in conn.execute(
                "SELECT binomio_b FROM especie_equivalencia WHERE binomio_a = %s"
                " AND mesma_especie AND confianca = 'alta'"
                " UNION SELECT binomio_a FROM especie_equivalencia WHERE binomio_b = %s"
                " AND mesma_especie AND confianca = 'alta'",
                (binomio, binomio),
            ).fetchall()
        }
        assert {d["binomio"] for d in devolvidos} == permitidos


def test_todos_os_pares_devolvidos_sao_mesma_especie_e_alta(cliente, interno, conn) -> None:
    validos = conn.execute(
        "SELECT binomio_a, binomio_b FROM especie_equivalencia"
        " WHERE mesma_especie AND confianca = 'alta'"
    ).fetchall()
    assert validos, "seed especie_equivalencia não carregado"
    for a, b in validos:
        devolvidos = cliente.get(ROTA, params={"binomio": a}, headers=interno).json()
        assert {"binomio": b, "mesma_especie": True, "confianca": "alta"} in devolvidos


def test_binomio_sem_par_da_lista_vazia(cliente, interno) -> None:
    resposta = cliente.get(ROTA, params={"binomio": "Opuntia dillenii"}, headers=interno)
    assert resposta.status_code == 200
    assert resposta.json() == []


@pytest.mark.parametrize("binomio", ["", "   ", "x" * 301])
def test_binomio_invalido_da_422(cliente, interno, binomio) -> None:
    assert cliente.get(ROTA, params={"binomio": binomio}, headers=interno).status_code == 422


def test_sem_token_da_401(cliente) -> None:
    resposta = cliente.get(ROTA, params={"binomio": "Caesalpinia echinata"})
    assert resposta.status_code == 401


def test_sem_token_configurado_da_503(cliente, interno, monkeypatch) -> None:
    monkeypatch.delenv("INTERNO_TOKEN")
    resposta = cliente.get(ROTA, params={"binomio": "Caesalpinia echinata"}, headers=interno)
    assert resposta.status_code == 503


def test_nome_com_variedade_usa_o_par_infraespecifico_e_o_do_binomio(cliente, interno) -> None:
    variedade = cliente.get(
        ROTA, params={"binomio": "Catharanthus roseus var. albus"}, headers=interno
    ).json()
    com_autor = cliente.get(
        ROTA, params={"binomio": "Caesalpinia echinata Lam."}, headers=interno
    ).json()

    assert {"binomio": "Catharanthus roseus", "mesma_especie": True, "confianca": "alta"} in (
        variedade
    )
    assert com_autor == [
        {"binomio": "Paubrasilia echinata", "mesma_especie": True, "confianca": "alta"}
    ]
