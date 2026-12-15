"""Rotas públicas do mapa: k ≥ 3, atraso, filtros e formato (QUESTIONARIO 2.5; FASE3 3.1 a 3.3)."""

import json
import uuid

import pytest

NATIVA, EXOTICA, INVASORA = 900000001, 900000002, 900000003


def test_celula_com_dois_autores_nao_aparece_com_nenhum_filtro(mapa) -> None:
    celula = mapa.celula()
    a, b = uuid.uuid4(), uuid.uuid4()
    for autor in (a, a, a, b, b):
        mapa.e1(celula, autor)
    mapa.aplicar()
    assert mapa.ver(celula) is None
    assert mapa.ver(celula, especie_id=1613) is None
    assert mapa.consulta("SELECT 1 FROM agregado_celula WHERE celula_publica = %s", celula) == []

    terceiro = mapa.e1(celula)
    mapa.aplicar()
    assert mapa.ver(celula)["registros"] == 6
    mapa.e3(terceiro)
    mapa.aplicar()
    assert mapa.ver(celula) is None


def test_planta_sem_especie_conta_no_k_e_no_total(mapa, especies) -> None:
    celula = mapa.celula()
    mapa.e1(celula, especie=None)
    mapa.e1(celula, especie=None)
    mapa.e1(celula, especie=NATIVA)
    mapa.aplicar()
    vista = mapa.ver(celula)
    assert (vista["registros"], vista["sem_especie"], vista["nativas"]) == (3, 2, 1)
    assert vista["especies"] == 1
    assert [e["especie_id"] for e in vista["lista"]] == [NATIVA]


def test_registro_recente_nao_entra_no_total_nem_no_k(mapa) -> None:
    celula = mapa.celula()
    mapa.e1(celula)
    mapa.e1(celula)
    mapa.e1(celula, horas=23)
    mapa.aplicar()
    assert mapa.ver(celula) is None
    mapa.e1(celula, horas=25)
    mapa.aplicar()
    assert mapa.ver(celula)["registros"] == 3


def test_atraso_zero_publica_na_hora(mapa, monkeypatch) -> None:
    monkeypatch.setenv("ATRASO_PUBLICACAO_H", "0")
    celula = mapa.celula()
    for _ in range(3):
        mapa.e1(celula, horas=0)
    mapa.aplicar()
    assert mapa.ver(celula)["registros"] == 3


def test_filtro_muda_as_contagens_mas_nao_o_k(mapa, especies) -> None:
    celula = mapa.celula()
    for especie in (NATIVA, NATIVA, EXOTICA, INVASORA, None):
        mapa.e1(celula, especie=especie)
    mapa.aplicar()
    tudo = mapa.ver(celula)
    assert tudo == {
        "celula": celula,
        "registros": 5,
        "especies": 3,
        "nativas": 2,
        "exoticas": 1,
        "invasoras": 1,
        "sem_origem": 0,
        "sem_especie": 1,
        "lista": [
            {
                "especie_id": NATIVA,
                "nome_cientifico": "Nativa teste",
                "origem": "nativa",
                "registros": 2,
            },
            {
                "especie_id": EXOTICA,
                "nome_cientifico": "Exotica teste",
                "origem": "exotica",
                "registros": 1,
            },
            {
                "especie_id": INVASORA,
                "nome_cientifico": "Invasora teste",
                "origem": "exotica_invasora",
                "registros": 1,
            },
        ],
    }
    # Um autor só para a exótica: a célula já passou no k, e o filtro só escolhe o que aparece.
    exoticas = mapa.ver(celula, origem="exotica")
    assert (exoticas["registros"], exoticas["sem_especie"]) == (1, 0)
    assert mapa.ver(celula, especie_id=NATIVA)["registros"] == 2
    assert mapa.ver(celula, especie_id=414) is None


def test_aviso_de_sintetico_nao_depende_do_filtro(mapa, especies) -> None:
    celula = mapa.celula()
    mapa.e1(celula, especie=NATIVA)
    mapa.e1(celula, especie=EXOTICA, sintetico=True)
    mapa.e1(celula, especie=EXOTICA, sintetico=True)
    mapa.aplicar()
    corpo = mapa.cliente.get("/mapa/celulas", params={"origem": "nativa"}).json()
    assert celula in {f["id"] for f in corpo["features"]}
    assert corpo["inclui_sinteticos"] is True


def test_especie_fora_da_copia_vai_para_sem_origem(mapa) -> None:
    celula = mapa.celula()
    for _ in range(3):
        mapa.e1(celula, especie=999999999)
    mapa.aplicar()
    vista = mapa.ver(celula)
    assert (vista["sem_origem"], vista["lista"][0]["nome_cientifico"]) == (3, None)


def test_resposta_sem_dado_pessoal_e_com_poligono_em_4326(mapa) -> None:
    celula = mapa.celula()
    autor = uuid.uuid4()
    registro = mapa.e1(celula, autor)
    mapa.e1(celula)
    mapa.e1(celula, sintetico=True)
    mapa.aplicar()
    resposta = mapa.cliente.get("/mapa/celulas")
    assert resposta.headers["cache-control"] == "public, max-age=30"
    corpo = resposta.json()
    assert (corpo["type"], corpo["k_minimo"]) == ("FeatureCollection", 3)
    assert corpo["inclui_sinteticos"] is True
    texto = json.dumps(corpo)
    for proibido in (str(autor), str(registro), "autor", "registro_id", "capturado", "latitude"):
        assert proibido not in texto
    feicao = next(f for f in corpo["features"] if f["id"] == celula)
    anel = feicao["geometry"]["coordinates"][0]
    assert feicao["geometry"]["type"] == "Polygon" and len(anel) == 5 and anel[0] == anel[-1]
    assert all(-180 <= lon <= 180 and -90 <= lat <= 90 for lon, lat in anel)


def test_bbox_seleciona_as_celulas_que_cruzam(mapa) -> None:
    celula = mapa.celula()
    for _ in range(3):
        mapa.e1(celula)
    mapa.aplicar()
    lon1, lat1, lon2, lat2 = mapa.consulta(
        "SELECT ST_XMin(p), ST_YMin(p), ST_XMax(p), ST_YMax(p) FROM celula_poligono(%s) p", celula
    )[0]
    meio_lon, meio_lat = (lon1 + lon2) / 2, (lat1 + lat2) / 2
    dentro = f"{meio_lon},{meio_lat},{lon2 + 1},{lat2 + 1}"
    assert mapa.ver(celula, bbox=dentro)
    assert mapa.ver(celula, bbox=f"{lon2 + 1},{lat1},{lon2 + 2},{lat2}") is None


@pytest.mark.parametrize("rota", ["/mapa/celulas", "/mapa/referencia"])
@pytest.mark.parametrize(
    "params",
    [
        {"bbox": "1,2,3"},
        {"bbox": "a,b,c,d"},
        {"bbox": "nan,0,1,1"},
        {"bbox": "-34.8,-7.1,-34.9,-7.0"},
        {"bbox": "-181,-7,-34,-6"},
        {"origem": "invasora"},
        {"especie_id": "0"},
    ],
)
def test_parametros_invalidos_dao_422(cliente, rota, params) -> None:
    resposta = cliente.get(rota, params=params)
    assert resposta.status_code == 422
    assert resposta.headers["content-type"] == "application/problem+json"


def test_referencia_soma_todo_o_seed_com_atribuicao(cliente) -> None:
    resposta = cliente.get("/mapa/referencia")
    corpo = resposta.json()
    assert len(corpo["features"]) == 341
    propriedades = [f["properties"] for f in corpo["features"]]
    assert sum(p["registros"] for p in propriedades) == 4573
    for p in propriedades:
        partes = ("nativas", "exoticas", "invasoras", "sem_origem", "sem_especie")
        assert p["registros"] == sum(p[c] for c in partes)
        assert p["registros"] == sum(e["registros"] for e in p["lista"])
    fora = [e for p in propriedades for e in p["lista"] if e["especie_id"] is None]
    assert sum(e["registros"] for e in fora) == 2989
    assert all(e["origem"] is None and e["nome_cientifico"] for e in fora)
    assert "CC-BY 4.0" in corpo["atribuicao"]["texto"]
    assert resposta.headers["cache-control"] == "public, max-age=3600"


def test_referencia_filtra_por_especie(cliente, conn) -> None:
    esperado = conn.execute(
        "SELECT count(*) FROM ocorrencia_referencia WHERE especie_catalogo_id = 23007"
    ).fetchone()[0]
    corpo = cliente.get("/mapa/referencia", params={"especie_id": 23007}).json()
    assert sum(f["properties"]["registros"] for f in corpo["features"]) == esperado > 0


def test_pares_equivalentes_ja_tem_a_mesma_especie_no_seed(conn) -> None:
    """Por isso a referência não precisa juntar sinônimos: o especie_catalogo_id já os junta."""
    assert conn.execute(
        "SELECT count(*) FROM especie_equivalencia q"
        " JOIN ocorrencia_referencia a ON a.binomio = q.binomio_a"
        " JOIN ocorrencia_referencia b ON b.binomio = q.binomio_b"
        " WHERE q.mesma_especie AND q.confianca = 'alta'"
        " AND a.especie_catalogo_id IS DISTINCT FROM b.especie_catalogo_id"
    ).fetchone() == (0,)
