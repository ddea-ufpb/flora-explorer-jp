import pytest
from psycopg import errors

INSERIR = (
    "INSERT INTO registro (autor_id, foto_chave, latitude, longitude, precisao_m, celula_publica,"
    " capturado_em, status) VALUES (gen_random_uuid(), %(foto)s, -7.12, -34.86, %(precisao)s,"
    " %(celula)s, now() + %(atraso)s::interval, %(status)s) RETURNING id"
)
VALIDO = {
    "foto": "registros/2026/12/abc.jpg",
    "precisao": 8.5,
    "celula": "31985:1175:36851",
    "atraso": "0 seconds",
    "status": "recebido",
}


def inserir(conn, **mudancas):
    return conn.execute(INSERIR, {**VALIDO, **mudancas}).fetchone()


def test_registro_valido_aceito(conn) -> None:
    assert inserir(conn) is not None


@pytest.mark.parametrize(
    "foto",
    [
        "http://x.com/a.jpg",
        "https://bucket/a.jpg",
        "HTTPS://A/b",
        " https://x.com/a.jpg",
        "//x.com/a.jpg",
        "s3://bucket/a.jpg",
        "/abs/a.jpg",
        "fotos/../a.jpg",
    ],
)
def test_foto_como_url_publica_rejeitada(conn, foto) -> None:
    with pytest.raises(errors.CheckViolation):
        inserir(conn, foto=foto)


def test_foto_vazia_rejeitada(conn) -> None:
    with pytest.raises(errors.CheckViolation):
        inserir(conn, foto="")


def test_celula_fora_do_formato_rejeitada(conn) -> None:
    with pytest.raises(errors.CheckViolation):
        inserir(conn, celula="-7.12,-34.86")


def test_foto_do_futuro_rejeitada(conn) -> None:
    with pytest.raises(errors.CheckViolation):
        inserir(conn, atraso="1 hour")


def test_precisao_negativa_rejeitada(conn) -> None:
    with pytest.raises(errors.CheckViolation):
        inserir(conn, precisao=-1)


def test_status_invalido_rejeitado(conn) -> None:
    with pytest.raises(errors.CheckViolation):
        inserir(conn, status="aprovado")


def test_geom_derivada_em_4326_dentro_de_jp(conn) -> None:
    (registro_id,) = inserir(conn)
    srid, dentro = conn.execute(
        "SELECT ST_SRID(geom), ST_Within(geom, ST_MakeEnvelope(-34.98, -7.25, -34.79, -7.05, 4326))"
        " FROM registro WHERE id = %s",
        (registro_id,),
    ).fetchone()
    assert (srid, dentro) == (4326, True)
