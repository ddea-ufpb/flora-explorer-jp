"""Rotas da PWA (QUESTIONARIO-FASE3 2.1 a 2.4)."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest

AGORA = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)
ROTAS = ["/catalogo/meu", "/catalogo/coletivo", "/catalogo/especies/1613"]


@pytest.fixture
def especies(catalogo) -> tuple[int, int]:
    """Uma nativa e uma exótica sem nenhum registro: os totais não dependem do resto do banco."""
    sql = (
        "SELECT id FROM especie_catalogo e WHERE origem = %s"
        " AND NOT EXISTS (SELECT 1 FROM contribuicao c WHERE c.especie_id = e.id)"
        " ORDER BY id DESC LIMIT 1"
    )
    return catalogo.consulta(sql, "nativa")[0][0], catalogo.consulta(sql, "exotica")[0][0]


def test_meu_catalogo_so_do_autor_mais_recente_primeiro_e_com_filtro(catalogo, especies) -> None:
    nativa, exotica = especies
    eu, outro = uuid.uuid4(), uuid.uuid4()
    catalogo.e1(uuid.uuid4(), eu, nativa, capturado_em=AGORA)
    catalogo.e1(uuid.uuid4(), eu, exotica, capturado_em=AGORA + timedelta(hours=1))
    catalogo.e1(uuid.uuid4(), eu, None)
    catalogo.e1(uuid.uuid4(), outro, 1613)
    catalogo.processar()

    corpo = catalogo.meu(eu)
    assert [e["especie_id"] for e in corpo["especies"]] == [exotica, nativa]
    assert (corpo["total_especies"], corpo["sem_especie"]) == (2, 1)
    assert set(corpo["especies"][0]) == {
        "especie_id",
        "nome_cientifico",
        "nome_popular",
        "familia",
        "origem",
        "registros",
        "primeira_descoberta_em",
        "primeiro_registro_id",
    }
    filtrado = catalogo.meu(eu, origem="nativa")
    assert [e["especie_id"] for e in filtrado["especies"]] == [nativa]
    assert (filtrado["total_especies"], filtrado["sem_especie"]) == (2, 1)


def test_catalogo_vazio(catalogo) -> None:
    assert catalogo.meu(uuid.uuid4()) == {
        "total_especies": 0,
        "sem_especie": 0,
        "inclui_sinteticos": False,
        "especies": [],
    }


def test_coletivo_conta_registros_e_exploradores_sem_dado_pessoal(catalogo, especies) -> None:
    nativa, exotica = especies
    a, b = uuid.uuid4(), uuid.uuid4()
    antes = catalogo.get("/catalogo/coletivo", a).json()
    for autor, especie in [(a, nativa), (a, nativa), (b, nativa), (b, exotica), (b, None)]:
        catalogo.e1(uuid.uuid4(), autor, especie)
    catalogo.processar()

    corpo = catalogo.get("/catalogo/coletivo", a).json()
    por_id = {e["especie_id"]: e for e in corpo["especies"]}
    assert (por_id[nativa]["registros"], por_id[nativa]["exploradores"]) == (3, 2)
    assert (por_id[exotica]["registros"], por_id[exotica]["exploradores"]) == (1, 1)
    assert corpo["total_especies"] == antes["total_especies"] + 2
    assert corpo["por_origem"]["nativa"] == antes["por_origem"]["nativa"] + 1
    assert corpo["por_origem"]["exotica"] == antes["por_origem"]["exotica"] + 1
    assert corpo["por_origem"]["exotica_invasora"] == 0
    assert set(por_id[nativa]) == {
        "especie_id",
        "nome_cientifico",
        "nome_popular",
        "familia",
        "origem",
        "registros",
        "exploradores",
    }
    # A resposta é a mesma para todos os exploradores.
    assert catalogo.get("/catalogo/coletivo", b).json() == corpo

    filtrado = catalogo.get("/catalogo/coletivo?origem=exotica", a).json()
    assert {e["origem"] for e in filtrado["especies"]} == {"exotica"}
    assert filtrado["por_origem"] == corpo["por_origem"]


def test_detalhe_da_especie(catalogo, especies) -> None:
    nativa, _ = especies
    eu, outro = uuid.uuid4(), uuid.uuid4()
    catalogo.e1(uuid.uuid4(), eu, nativa)
    catalogo.e1(uuid.uuid4(), outro, nativa)
    catalogo.processar()
    corpo = catalogo.get(f"/catalogo/especies/{nativa}", eu).json()
    assert (corpo["registros_meus"], corpo["registros_todos"]) == (1, 2)
    assert corpo["fonte"] == "Flora e Funga do Brasil (REFLORA)"
    assert {"nome_cientifico", "nome_popular", "familia", "origem", "bioma"} <= set(corpo)


@pytest.mark.parametrize("coluna", ["nome_popular", "bioma"])
def test_detalhe_com_campo_vazio_no_seed(catalogo, coluna) -> None:
    especie = catalogo.consulta(
        f"SELECT id FROM especie_catalogo WHERE {coluna} IS NULL ORDER BY id LIMIT 1"
    )[0][0]
    resposta = catalogo.get(f"/catalogo/especies/{especie}", uuid.uuid4())
    assert (resposta.status_code, resposta.json()[coluna]) == (200, None)


@pytest.mark.parametrize(
    ("rota", "status"),
    [
        ("/catalogo/especies/2000000000", 404),
        ("/catalogo/especies/0", 422),
        ("/catalogo/especies/99999999999", 422),
        ("/catalogo/meu?origem=invasora", 422),
        ("/catalogo/coletivo?origem=x", 422),
    ],
)
def test_pedidos_invalidos(catalogo, rota, status) -> None:
    assert catalogo.get(rota, uuid.uuid4()).status_code == status


@pytest.mark.parametrize("rota", ROTAS)
def test_rotas_exigem_token_de_sessao(cliente, rota, interno, emitir_token) -> None:
    autor = uuid.uuid4()
    invalidos = [
        interno["Authorization"].removeprefix("Bearer "),
        emitir_token(autor, validade=timedelta(seconds=-1)),
        emitir_token(autor, papel="admin"),
        emitir_token(autor, segredo="outro-segredo-qualquer-com-mais-de-32-bytes"),
        emitir_token("nao-e-uuid"),
    ]
    assert cliente.get(rota).status_code == 401
    for token in invalidos:
        resposta = cliente.get(rota, headers={"Authorization": f"Bearer {token}"})
        assert resposta.status_code == 401


@pytest.mark.parametrize("rota", ROTAS)
def test_respostas_nao_ficam_em_cache(catalogo, rota) -> None:
    resposta = catalogo.get(rota, uuid.uuid4())
    assert resposta.headers["cache-control"] == "private, no-store"


def test_sem_segredo_de_sessao_da_503(cliente, monkeypatch, emitir_token) -> None:
    monkeypatch.delenv("SESSAO_SEGREDO")
    token = emitir_token(uuid.uuid4())
    resposta = cliente.get("/catalogo/meu", headers={"Authorization": f"Bearer {token}"})
    assert resposta.status_code == 503
