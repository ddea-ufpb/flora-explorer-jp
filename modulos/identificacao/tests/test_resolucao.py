"""Resolução da espécie: C5 exato, depois equivalentes de C6 por C5 (QUESTIONARIO 4.3)."""

import asyncio

import pytest
from duplos import TOKEN_TESTE

from flora_identificacao import resolucao
from flora_identificacao.provedor import FalhaTemporaria


def resolver(duplos, nome):
    async def _rodar():
        async with duplos.cliente() as http:
            return await resolucao.resolver(http, nome)

    return asyncio.run(_rodar())


def test_nome_exato_resolve_sem_consultar_o_mapa(ambiente, duplos) -> None:
    assert resolver(duplos, "Opuntia dillenii") == 101
    assert [r.url.host for r in duplos.requisicoes] == ["catalogo.teste"]
    assert duplos.requisicoes[0].headers["authorization"] == f"Bearer {TOKEN_TESTE}"


def test_equivalente_do_mapa_resolve(ambiente, duplos) -> None:
    assert resolver(duplos, "Bryophyllum calycinum") == 104


def test_sem_correspondencia_devolve_none(ambiente, duplos) -> None:
    assert resolver(duplos, "Elaeis guineensis") is None
    assert [r.url.host for r in duplos.requisicoes] == ["catalogo.teste", "mapa.teste"]


@pytest.mark.parametrize("fora", ["catalogo", "mapa"])
def test_modulo_fora_do_ar_e_falha_temporaria(ambiente, duplos, fora) -> None:
    duplos.fora_do_ar.add(fora)
    with pytest.raises(FalhaTemporaria):
        resolver(duplos, "Elaeis guineensis")
