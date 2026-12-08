import uuid

import pytest
from psycopg import errors

INSERIR = (
    "INSERT INTO registro (autor_id, client_uuid, foto_chave, latitude, longitude, precisao_m,"
    " celula_publica, capturado_em, status, motivo) VALUES (%(autor)s, %(client)s, %(foto)s, -7.12,"
    " -34.86, %(precisao)s, %(celula)s, now() + %(atraso)s::interval, %(status)s, %(motivo)s)"
    " RETURNING id"
)
VALIDO = {
    "foto": "brutas/abc",
    "precisao": 8.5,
    "celula": "31985:1175:36851",
    "atraso": "0 seconds",
    "status": "recebido",
    "motivo": None,
}


def inserir(conn, **mudancas):
    valores = {"autor": uuid.uuid4(), "client": uuid.uuid4(), **VALIDO, **mudancas}
    return conn.execute(INSERIR, valores).fetchone()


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


# Regras da migração 002 (envio pela API, plano 02-01).


@pytest.mark.parametrize("precisao", [100.01, 150, 1000])
def test_precisao_acima_de_100_rejeitada_no_schema(conn, precisao) -> None:
    with pytest.raises(errors.CheckViolation):
        inserir(conn, precisao=precisao)


def test_precisao_100_aceita(conn) -> None:
    assert inserir(conn, precisao=100) is not None


def test_precisao_ausente_rejeitada_no_schema(conn) -> None:
    with pytest.raises(errors.NotNullViolation):
        inserir(conn, precisao=None)


def test_mesmo_client_uuid_do_mesmo_autor_rejeitado(conn) -> None:
    autor, client = uuid.uuid4(), uuid.uuid4()
    inserir(conn, autor=autor, client=client)
    with pytest.raises(errors.UniqueViolation):
        inserir(conn, autor=autor, client=client)


def test_mesmo_client_uuid_de_outro_autor_aceito(conn) -> None:
    client = uuid.uuid4()
    inserir(conn, client=client)
    assert inserir(conn, client=client) is not None


def test_rejeitado_exige_motivo(conn) -> None:
    with pytest.raises(errors.CheckViolation):
        inserir(conn, status="rejeitado", motivo=None)


def test_motivo_so_com_rejeitado(conn) -> None:
    with pytest.raises(errors.CheckViolation):
        inserir(conn, status="recebido", motivo="timeout do provedor")


def test_rejeitado_com_motivo_aceito(conn) -> None:
    assert inserir(conn, status="rejeitado", motivo="timeout do provedor") is not None


def test_fila_compressao_estado_invalido_rejeitado(conn) -> None:
    (registro_id,) = inserir(conn)
    with pytest.raises(errors.CheckViolation):
        conn.execute(
            "INSERT INTO fila_compressao (registro_id, estado) VALUES (%s, 'pronta')",
            (registro_id,),
        )


def test_fila_compressao_uma_tarefa_por_registro(conn) -> None:
    (registro_id,) = inserir(conn)
    conn.execute("INSERT INTO fila_compressao (registro_id) VALUES (%s)", (registro_id,))
    with pytest.raises(errors.UniqueViolation):
        conn.execute("INSERT INTO fila_compressao (registro_id) VALUES (%s)", (registro_id,))


def test_limite_municipal_de_jp_carregado(conn) -> None:
    dentro, fora = conn.execute(
        "SELECT ST_Contains(geom, ST_SetSRID(ST_MakePoint(-34.8631, -7.1195), 4326)),"
        " ST_Contains(geom, ST_SetSRID(ST_MakePoint(-34.8339, -6.9817), 4326))"
        " FROM limite_municipal WHERE codigo_ibge = '2507507'"
    ).fetchone()
    assert (dentro, fora) == (True, False)


# --- Migração 004 (plano 02-02) ----------------------------------------------------------------

FINAL = "registros/2026/12/abc.jpg"


@pytest.mark.parametrize(
    ("status", "foto", "motivo"),
    [
        ("recebido", "brutas/abc", None),
        ("processando", FINAL, None),
        ("processado", FINAL, None),
        ("rejeitado", "brutas/abc", "ilegível"),
        ("rejeitado", FINAL, "sem planta"),
    ],
)
def test_chave_por_estagio_aceita(conn, status, foto, motivo) -> None:
    assert inserir(conn, status=status, foto=foto, motivo=motivo) is not None


@pytest.mark.parametrize(
    ("status", "foto"),
    [
        ("recebido", FINAL),
        ("processando", "brutas/abc"),
        ("processado", "brutas/abc"),
        ("processado", "registros/abc.jpg"),
        ("recebido", "outra/abc"),
    ],
)
def test_chave_por_estagio_recusa(conn, status, foto) -> None:
    with pytest.raises(errors.CheckViolation):
        inserir(conn, status=status, foto=foto)


def _saida(conn, **mudancas):
    valores = {"tipo": "evento", "destino": "catalogo", "estado": "pendente", "enviada": None}
    valores.update(mudancas)
    conn.execute(
        "INSERT INTO saida (tipo, destino, corpo, estado, enviada_em)"
        " VALUES (%(tipo)s, %(destino)s, '{}', %(estado)s, %(enviada)s)",
        valores,
    )


def test_saida_valida(conn) -> None:
    _saida(conn)
    _saida(conn, tipo="apagar_objeto", destino="s3")


@pytest.mark.parametrize(
    "mudancas",
    [
        {"estado": "enviado"},  # enviado sem enviada_em
        {"tipo": "apagar_objeto", "destino": "catalogo"},
        {"tipo": "evento", "destino": "s3"},
        {"destino": "outro"},
    ],
)
def test_saida_invalida(conn, mudancas) -> None:
    with pytest.raises(errors.CheckViolation):
        _saida(conn, **mudancas)


def test_resultado_identificado_exige_especie(conn) -> None:
    rid = inserir(conn, status="processando", foto=FINAL)[0]
    with pytest.raises(errors.CheckViolation):
        conn.execute(
            "INSERT INTO resultado_identificacao (registro_id, resultado, ocorrido_em)"
            " VALUES (%s, 'identificado', now())",
            (rid,),
        )


def test_resultado_some_com_o_registro(conn) -> None:
    rid = inserir(conn, status="processando", foto=FINAL)[0]
    conn.execute(
        "INSERT INTO resultado_identificacao (registro_id, resultado, ocorrido_em)"
        " VALUES (%s, 'nao_identificado', now())",
        (rid,),
    )
    conn.execute("DELETE FROM registro WHERE id = %s", (rid,))
    assert (
        conn.execute(
            "SELECT count(*) FROM resultado_identificacao WHERE registro_id = %s", (rid,)
        ).fetchone()[0]
        == 0
    )
