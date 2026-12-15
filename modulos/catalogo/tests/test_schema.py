import psycopg
import pytest
from psycopg import errors

INSERIR = (
    "INSERT INTO especie_catalogo (id, nome_cientifico, origem, status_ameaca, fonte_reflora_id)"
    " VALUES (%(id)s, %(nome)s, %(origem)s, %(status)s, %(fonte)s)"
)
VALIDA = {
    "id": 9_000_001,
    "nome": "Planta teste",
    "origem": "nativa",
    "status": "LC",
    "fonte": "x1",
}


def inserir(conn: psycopg.Connection, **mudancas) -> None:
    conn.execute(INSERIR, {**VALIDA, **mudancas})


def test_seeds_carregados(conn) -> None:
    assert conn.execute("SELECT count(*) FROM especie_catalogo").fetchone() == (872,)
    assert conn.execute("SELECT count(*) FROM especie_nome_popular").fetchone() == (2121,)
    por_origem = dict(conn.execute("SELECT origem, count(*) FROM especie_catalogo GROUP BY 1"))
    assert por_origem == {"nativa": 612, "exotica": 260}


@pytest.mark.parametrize("origem", ["nativa", "exotica", "exotica_invasora"])
def test_origem_valida_aceita(conn, origem) -> None:
    inserir(conn, origem=origem)


def test_origem_invalida_rejeitada(conn) -> None:
    with pytest.raises(errors.CheckViolation):
        inserir(conn, origem="invasora")


def test_status_ameaca_invalido_rejeitado(conn) -> None:
    with pytest.raises(errors.CheckViolation):
        inserir(conn, status="ameacada")


def test_nome_cientifico_duplicado_rejeitado(conn) -> None:
    with pytest.raises(errors.UniqueViolation):
        inserir(conn, nome="Citrus ×limon")


def test_fonte_reflora_duplicada_rejeitada(conn) -> None:
    with pytest.raises(errors.UniqueViolation):
        inserir(conn, fonte="414")


def test_nome_popular_aponta_para_especie_existente(conn) -> None:
    conn.execute("INSERT INTO especie_nome_popular VALUES ('nome-teste', 414, 'regra', 'alta')")


def test_nome_popular_com_especie_inexistente_rejeitado(conn) -> None:
    with pytest.raises(errors.ForeignKeyViolation):
        conn.execute("INSERT INTO especie_nome_popular VALUES ('nome-teste', -1, 'regra', 'alta')")


CONTRIBUICAO = (
    "INSERT INTO contribuicao (registro_id, autor_id, resultado, especie_id, capturado_em,"
    " ocorrido_em) VALUES (gen_random_uuid(), gen_random_uuid(), %s, %s, now(), now())"
)


@pytest.mark.parametrize(
    ("resultado", "especie", "erro"),
    [
        ("identificado", None, errors.CheckViolation),
        ("nao_identificado", 1613, errors.CheckViolation),
        ("rejeitado", None, errors.CheckViolation),
        ("identificado", -1, errors.ForeignKeyViolation),
    ],
)
def test_contribuicao_incoerente_rejeitada(conn, resultado, especie, erro) -> None:
    with pytest.raises(erro):
        conn.execute(CONTRIBUICAO, (resultado, especie))


def test_uma_descoberta_por_explorador_e_especie(conn) -> None:
    sql = (
        "INSERT INTO descoberta_pessoal (autor_id, especie_id, registro_id, descoberta_em)"
        " VALUES ('00000000-0000-0000-0000-000000000001', 1613, gen_random_uuid(), now())"
    )
    conn.execute(sql)
    with pytest.raises(errors.UniqueViolation):
        conn.execute(sql)
