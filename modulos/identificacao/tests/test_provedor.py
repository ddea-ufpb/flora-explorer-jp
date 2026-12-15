"""Adaptador do Pl@ntNet contra o MockTransport (QUESTIONARIO 4.4, 4.5)."""

import asyncio
from decimal import Decimal

import httpx
import pytest
from duplos import CHAVE_PLANTNET, PLANTNET_URL, Duplos

from flora_identificacao import config, provedor
from flora_identificacao.provedor import CotaEsgotada, FalhaTemporaria, PlantNet


def identificar(duplos: Duplos, cenario: str):
    duplos.cenario_padrao = cenario

    async def _rodar():
        async with duplos.cliente() as http:
            return await PlantNet(http, PLANTNET_URL, CHAVE_PLANTNET).identificar(b"foto", "x.jpg")

    return asyncio.run(_rodar())


def test_requisicao_segue_a_api_do_plantnet(duplos) -> None:
    identificar(duplos, "alta")

    [req] = duplos.requisicoes
    assert req.method == "POST"
    assert req.url.path == "/v2/identify/all"
    assert req.url.params["api-key"] == CHAVE_PLANTNET
    assert req.url.params["include-related-images"] == "false"
    corpo = req.content
    assert b'name="images"; filename="x.jpg"' in corpo
    assert b'name="organs"' in corpo and b"auto" in corpo


def test_melhor_resultado_com_evidencia_sem_imagens(duplos) -> None:
    palpite = identificar(duplos, "alta")

    assert palpite.nome == "Opuntia dillenii"
    assert palpite.confianca == Decimal("0.8700")
    assert len(palpite.bruta["results"]) == 2
    assert all("images" not in r for r in palpite.bruta["results"])
    assert palpite.bruta["bestMatch"].startswith("Opuntia dillenii")


def test_404_e_palpite_vazio(duplos) -> None:
    palpite = identificar(duplos, "sem_planta")

    assert (palpite.nome, palpite.confianca) == (None, Decimal(0))
    assert palpite.bruta["message"] == "Species not found"


def test_429_e_cota_esgotada(duplos) -> None:
    with pytest.raises(CotaEsgotada):
        identificar(duplos, "cota")


@pytest.mark.parametrize("cenario", ["erro", "timeout"])
def test_500_e_timeout_sao_falha_temporaria_sem_a_chave(duplos, cenario) -> None:
    with pytest.raises(FalhaTemporaria) as erro:
        identificar(duplos, cenario)

    assert CHAVE_PLANTNET not in str(erro.value)
    # A exceção do httpx (que pode citar a URL com a chave) não vai junto no traceback.
    assert erro.value.__cause__ is None
    assert erro.value.__context__ is None or erro.value.__suppress_context__


def test_erro_de_rede_nao_leva_a_url_com_a_chave() -> None:
    def recusar(req):
        raise httpx.ConnectError(f"falhou {req.url}", request=req)

    async def _rodar():
        async with httpx.AsyncClient(transport=httpx.MockTransport(recusar)) as http:
            await PlantNet(http, PLANTNET_URL, CHAVE_PLANTNET).identificar(b"foto", "x.jpg")

    with pytest.raises(FalhaTemporaria) as erro:
        asyncio.run(_rodar())
    assert CHAVE_PLANTNET not in str(erro.value)


def test_200_sem_json_e_falha_temporaria() -> None:
    async def _rodar():
        transporte = httpx.MockTransport(lambda req: httpx.Response(200, content=b"<html>"))
        async with httpx.AsyncClient(transport=transporte) as http:
            await PlantNet(http, PLANTNET_URL, CHAVE_PLANTNET).identificar(b"foto", "x.jpg")

    with pytest.raises(FalhaTemporaria):
        asyncio.run(_rodar())


def test_confianca_arredonda_para_baixo_e_fica_entre_0_e_1() -> None:
    assert provedor.confianca(0.49999) == Decimal("0.4999")
    assert provedor.confianca(1.2) == Decimal("1.0000")
    assert provedor.confianca(-0.1) == Decimal("0.0000")
    assert provedor.confianca(None) == Decimal("0.0000")


def test_sem_resultados_e_palpite_vazio() -> None:
    palpite = provedor.palpite_plantnet({"results": []})
    assert (palpite.nome, palpite.confianca) == (None, Decimal(0))


def test_adaptador_escolhe_o_provedor_configurado(monkeypatch) -> None:
    monkeypatch.setenv("PLANTNET_CHAVE", CHAVE_PLANTNET)
    monkeypatch.delenv("IDENTIFICADOR", raising=False)
    assert isinstance(provedor.adaptador(None), PlantNet)

    monkeypatch.setenv("IDENTIFICADOR", "inaturalist")
    with pytest.raises(config.ConfiguracaoAusente, match="não implementado"):
        provedor.adaptador(None)


def test_sem_chave_o_adaptador_recusa(monkeypatch) -> None:
    monkeypatch.delenv("PLANTNET_CHAVE", raising=False)
    monkeypatch.delenv("IDENTIFICADOR", raising=False)
    with pytest.raises(config.ConfiguracaoAusente, match="PLANTNET_CHAVE"):
        provedor.adaptador(None)


@pytest.mark.parametrize(
    ("nome", "valor", "erro"),
    [
        ("LIMIAR", "1.5", "LIMIAR"),
        ("LIMIAR", "abc", "LIMIAR"),
        ("ORCAMENTO_DIA", "0", "ORCAMENTO_DIA"),
        ("SIMULTANEAS", "21", "SIMULTANEAS"),
    ],
)
def test_configuracao_invalida_recusada(monkeypatch, nome, valor, erro) -> None:
    monkeypatch.setenv(nome, valor)
    leitor = {
        "LIMIAR": config.limiar,
        "ORCAMENTO_DIA": config.orcamento_dia,
        "SIMULTANEAS": config.simultaneas,
    }[nome]
    with pytest.raises(config.ConfiguracaoAusente, match=erro):
        leitor()


def test_padroes_do_questionario(monkeypatch) -> None:
    for nome in ("LIMIAR", "ORCAMENTO_DIA", "SIMULTANEAS"):
        monkeypatch.delenv(nome, raising=False)
    assert (config.limiar(), config.orcamento_dia(), config.simultaneas()) == (
        Decimal("0.7500"),
        450,
        10,
    )


def test_score_fora_do_formato_vira_falha_temporaria() -> None:
    corpo = {"results": [{"score": "abc", "species": {"scientificNameWithoutAuthor": "X y"}}]}
    with pytest.raises(FalhaTemporaria):
        provedor.palpite_plantnet(corpo)
