import pytest
from psycopg import errors

INSERIR = (
    "INSERT INTO identificacao (registro_id, provedor, especie_id, confianca, limiar, resultado,"
    " evidencia) VALUES (gen_random_uuid(), %(provedor)s, %(especie)s, %(confianca)s, %(limiar)s,"
    " %(resultado)s, '{}'::jsonb)"
)
IDENTIFICADA = {
    "provedor": "plantnet",
    "especie": 414,
    "confianca": 0.9,
    "limiar": 0.7,
    "resultado": "identificado",
}


def inserir(conn, **mudancas) -> None:
    conn.execute(INSERIR, {**IDENTIFICADA, **mudancas})


def test_identificado_no_limiar_ou_acima_aceito(conn) -> None:
    inserir(conn)
    inserir(conn, confianca=0.7)


def test_nao_identificado_abaixo_do_limiar_aceito(conn) -> None:
    inserir(conn, especie=None, confianca=0.4, resultado="nao_identificado")


def test_nao_identificado_sem_especie_mesmo_com_confianca_alta_aceito(conn) -> None:
    inserir(conn, especie=None, confianca=0.95, resultado="nao_identificado")


def test_identificado_abaixo_do_limiar_rejeitado(conn) -> None:
    with pytest.raises(errors.CheckViolation):
        inserir(conn, confianca=0.6999)


def test_identificado_sem_especie_rejeitado(conn) -> None:
    with pytest.raises(errors.CheckViolation):
        inserir(conn, especie=None)


def test_nao_identificado_com_especie_rejeitado(conn) -> None:
    with pytest.raises(errors.CheckViolation):
        inserir(conn, resultado="nao_identificado")


@pytest.mark.parametrize(("confianca", "limiar"), [(1.5, 0.7), (-0.1, 0.7), (0.9, 1.2)])
def test_confianca_e_limiar_fora_de_0_1_rejeitados(conn, confianca, limiar) -> None:
    with pytest.raises(errors.CheckViolation):
        inserir(conn, confianca=confianca, limiar=limiar)


@pytest.mark.parametrize("provedor", ["Pl@ntNet", "", "x"])
def test_provedor_fora_do_padrao_rejeitado(conn, provedor) -> None:
    with pytest.raises(errors.CheckViolation):
        inserir(conn, provedor=provedor)
