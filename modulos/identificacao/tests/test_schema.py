import uuid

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


# --- 002: tarefa, orçamento, saída, candidatos -----------------------------------------------

INSERIR_TAREFA = (
    "INSERT INTO tarefa (registro_id, autor_id, celula_publica, capturado_em, estado, motivo)"
    " VALUES (%(registro)s, gen_random_uuid(), %(celula)s, now(), %(estado)s, %(motivo)s)"
)


def inserir_tarefa(conn, **mudancas) -> None:
    valores = {
        "registro": uuid.uuid4(),
        "celula": "31985:1172:36557",
        "estado": "pendente",
        "motivo": None,
        **mudancas,
    }
    conn.execute(INSERIR_TAREFA, valores)


@pytest.mark.parametrize("celula", ["4326:1:2", "31985:1", "31985:a:b", ""])
def test_tarefa_com_celula_fora_do_formato_rejeitada(conn, celula) -> None:
    with pytest.raises(errors.CheckViolation):
        inserir_tarefa(conn, celula=celula)


def test_uma_tarefa_aberta_por_registro(conn) -> None:
    registro = uuid.uuid4()
    inserir_tarefa(conn, registro=registro, estado="concluida")
    inserir_tarefa(conn, registro=registro, estado="concluida")
    inserir_tarefa(conn, registro=registro)
    with pytest.raises(errors.UniqueViolation):
        inserir_tarefa(conn, registro=registro, estado="rejeitada", motivo="x")


@pytest.mark.parametrize(("estado", "motivo"), [("rejeitada", None), ("pendente", "x")])
def test_motivo_existe_se_e_so_se_rejeitada(conn, estado, motivo) -> None:
    with pytest.raises(errors.CheckViolation):
        inserir_tarefa(conn, estado=estado, motivo=motivo)


def test_tarefa_com_estado_desconhecido_rejeitada(conn) -> None:
    with pytest.raises(errors.CheckViolation):
        inserir_tarefa(conn, estado="falhou")


def test_orcamento_nao_passa_do_limite(conn) -> None:
    conn.execute("INSERT INTO orcamento_diario (dia, usados, limite) VALUES ('2000-01-01', 2, 2)")
    with pytest.raises(errors.CheckViolation):
        conn.execute("UPDATE orcamento_diario SET usados = 3 WHERE dia = '2000-01-01'")


def test_saida_so_para_destinos_conhecidos(conn) -> None:
    with pytest.raises(errors.CheckViolation):
        conn.execute(
            "INSERT INTO saida (tipo, destino, corpo) VALUES ('evento', 'identificacao', '{}')"
        )


def test_saida_enviada_exige_data(conn) -> None:
    with pytest.raises(errors.CheckViolation):
        conn.execute(
            "INSERT INTO saida (tipo, destino, corpo, estado) VALUES ('evento', 'mapa', '{}',"
            " 'enviado')"
        )
