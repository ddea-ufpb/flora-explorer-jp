import pytest
from psycopg import errors

INSERIR = (
    "INSERT INTO ocorrencia_referencia (gbif_id, binomio, nome_publicado, latitude, longitude,"
    " celula_publica, licenca, fonte) VALUES (%(id)s, 'Teste teste', 'Teste teste L.',"
    " -7.12, -34.86, %(celula)s, %(licenca)s, 'teste')"
)
BBOX_JP = "ST_MakeEnvelope(-34.98, -7.25, -34.79, -7.05, 4326)"


def test_seeds_carregados(conn) -> None:
    assert conn.execute("SELECT count(*) FROM ocorrencia_referencia").fetchone() == (4573,)
    assert conn.execute("SELECT count(*) FROM especie_equivalencia").fetchone() == (31,)


def test_ocorrencia_valida_aceita(conn) -> None:
    conn.execute(INSERIR, {"id": -1, "celula": "31985:1175:36851", "licenca": "CC0_1_0"})


@pytest.mark.parametrize("celula", ["1175:36851", "31985:a:1", "4326:1:1", "31985:1:1:1"])
def test_celula_fora_do_formato_rejeitada(conn, celula) -> None:
    with pytest.raises(errors.CheckViolation):
        conn.execute(INSERIR, {"id": -1, "celula": celula, "licenca": "CC0_1_0"})


def test_licenca_nc_rejeitada(conn) -> None:
    with pytest.raises(errors.CheckViolation):
        conn.execute(INSERIR, {"id": -1, "celula": "31985:1:1", "licenca": "CC_BY_NC_4_0"})


def test_equivalencia_fora_de_ordem_rejeitada(conn) -> None:
    with pytest.raises(errors.CheckViolation):
        conn.execute(
            "INSERT INTO especie_equivalencia VALUES ('Zeta a', 'Alfa b', true, 'regra', 'alta')"
        )


def test_geom_derivada_em_4326_dentro_de_jp(conn) -> None:
    srid, dentro = conn.execute(
        f"SELECT ST_SRID(geom), ST_Within(geom, {BBOX_JP})"
        " FROM ocorrencia_referencia WHERE gbif_id = 912088688"
    ).fetchone()
    assert (srid, dentro) == (4326, True)


def test_geom_tem_indice_gist(conn) -> None:
    (indice,) = conn.execute(
        "SELECT indexdef FROM pg_indexes"
        " WHERE schemaname = 'mapa' AND indexname = 'ocorrencia_referencia_geom_idx'"
    ).fetchone()
    assert "USING gist" in indice


def test_mapa_nao_le_schema_do_catalogo(conn) -> None:
    with pytest.raises(errors.InsufficientPrivilege):
        conn.execute("SELECT count(*) FROM catalogo.especie_catalogo")


def test_contribuicao_sem_coordenada_e_com_celula_valida(conn) -> None:
    colunas = {
        c
        for (c,) in conn.execute(
            "SELECT column_name FROM information_schema.columns"
            " WHERE table_schema = 'mapa' AND table_name = 'contribuicao'"
        )
    }
    assert not colunas & {"latitude", "longitude", "geom", "precisao_m"}
    with pytest.raises(errors.CheckViolation):
        conn.execute(
            "INSERT INTO contribuicao (registro_id, autor_id, celula_publica, resultado,"
            " capturado_em, ocorrido_em) VALUES (gen_random_uuid(), gen_random_uuid(),"
            " '4326:1:1', 'nao_identificado', now(), now())"
        )


def test_um_so_parametro(conn) -> None:
    with pytest.raises(errors.UniqueViolation):
        conn.execute("INSERT INTO parametro (atraso_h) VALUES (0)")
