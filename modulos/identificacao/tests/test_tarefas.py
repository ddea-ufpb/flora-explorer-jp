"""AC-1: C4 idempotente e reprocessamento."""

import uuid

from apoio import sql


def corpo_c4(**mudancas) -> dict:
    return {
        "registro_id": str(uuid.uuid4()),
        "autor_id": str(uuid.uuid4()),
        "celula_publica": "31985:1172:36557",
        "capturado_em": "2026-12-08T14:03:00-03:00",
        **mudancas,
    }


def test_c4_cria_tarefa_pendente(cliente, interno) -> None:
    corpo = corpo_c4()
    resposta = cliente.post("/interno/tarefas", json=corpo, headers=interno)

    assert resposta.status_code == 202
    tarefa_id = resposta.json()["tarefa_id"]
    linha = sql(
        "SELECT registro_id::text, autor_id::text, celula_publica, estado, tentativas"
        " FROM tarefa WHERE id = %s",
        (tarefa_id,),
    )
    assert linha == [(corpo["registro_id"], corpo["autor_id"], "31985:1172:36557", "pendente", 0)]


def test_c4_repetido_devolve_a_mesma_tarefa(cliente, interno) -> None:
    corpo = corpo_c4()
    primeira = cliente.post("/interno/tarefas", json=corpo, headers=interno)
    segunda = cliente.post("/interno/tarefas", json=corpo, headers=interno)

    assert (primeira.status_code, segunda.status_code) == (202, 200)
    assert primeira.json() == segunda.json()
    assert sql("SELECT count(*) FROM tarefa WHERE registro_id = %s", (corpo["registro_id"],)) == [
        (1,)
    ]


def test_c4_com_tarefa_rejeitada_aberta_devolve_a_mesma(cliente, interno) -> None:
    corpo = corpo_c4()
    tarefa_id = cliente.post("/interno/tarefas", json=corpo, headers=interno).json()["tarefa_id"]
    sql("UPDATE tarefa SET estado = 'rejeitada', motivo = 'x' WHERE id = %s", (tarefa_id,))

    resposta = cliente.post("/interno/tarefas", json=corpo, headers=interno)

    assert resposta.status_code == 200
    assert resposta.json()["tarefa_id"] == tarefa_id


def test_c4_depois_de_concluida_devolve_a_mesma(cliente, interno) -> None:
    corpo = corpo_c4()
    primeira = cliente.post("/interno/tarefas", json=corpo, headers=interno).json()["tarefa_id"]
    sql("UPDATE tarefa SET estado = 'concluida' WHERE id = %s", (primeira,))

    resposta = cliente.post("/interno/tarefas", json=corpo, headers=interno)

    assert resposta.status_code == 200
    assert resposta.json()["tarefa_id"] == primeira
    assert sql("SELECT count(*) FROM tarefa") == [(1,)]


def test_c4_depois_do_e3_nao_cria_tarefa(cliente, interno) -> None:
    corpo = corpo_c4()
    sql("INSERT INTO registro_apagado (registro_id) VALUES (%s)", (corpo["registro_id"],))

    resposta = cliente.post("/interno/tarefas", json=corpo, headers=interno)

    assert resposta.status_code == 200
    assert resposta.json() == {"tarefa_id": None}
    assert sql("SELECT count(*) FROM tarefa") == [(0,)]


def test_reprocessar_reabre_tarefa_rejeitada(cliente, interno) -> None:
    corpo = corpo_c4()
    tarefa_id = cliente.post("/interno/tarefas", json=corpo, headers=interno).json()["tarefa_id"]
    sql(
        "UPDATE tarefa SET estado = 'rejeitada', motivo = 'falhou', tentativas = 3,"
        " disponivel_em = now() + interval '1 day' WHERE id = %s",
        (tarefa_id,),
    )

    resposta = cliente.post(f"/interno/tarefas/{corpo['registro_id']}/reprocessar", headers=interno)

    assert resposta.status_code == 200
    assert resposta.json()["tarefa_id"] == tarefa_id
    linha = sql(
        "SELECT estado, tentativas, motivo, disponivel_em <= now() FROM tarefa WHERE id = %s",
        (tarefa_id,),
    )
    assert linha == [("pendente", 0, None, True)]


def test_reprocessar_tarefa_nao_rejeitada_responde_409(cliente, interno) -> None:
    corpo = corpo_c4()
    cliente.post("/interno/tarefas", json=corpo, headers=interno)

    resposta = cliente.post(f"/interno/tarefas/{corpo['registro_id']}/reprocessar", headers=interno)

    assert resposta.status_code == 409
    assert resposta.headers["content-type"].startswith("application/problem+json")


def test_reprocessar_registro_sem_tarefa_responde_404(cliente, interno) -> None:
    resposta = cliente.post(f"/interno/tarefas/{uuid.uuid4()}/reprocessar", headers=interno)

    assert resposta.status_code == 404


def test_c4_corpo_invalido_responde_422(cliente, interno) -> None:
    for corpo in (
        corpo_c4(celula_publica="4326:1:2"),
        corpo_c4(capturado_em="2026-12-08T14:03:00"),  # sem fuso
        corpo_c4(registro_id="nao-e-uuid"),
        {"registro_id": str(uuid.uuid4())},
    ):
        resposta = cliente.post("/interno/tarefas", json=corpo, headers=interno)
        assert resposta.status_code == 422, corpo
        assert resposta.json()["status"] == 422


def test_rotas_internas_exigem_o_token_entre_modulos(cliente) -> None:
    corpo = corpo_c4()
    # Um token de sessão da PWA (JWT qualquer) não vale nas rotas internas.
    sessao = {"Authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJ4In0.assinatura"}
    for cabecalhos in ({}, sessao):
        assert cliente.post("/interno/tarefas", json=corpo, headers=cabecalhos).status_code == 401
        assert (
            cliente.post(
                f"/interno/tarefas/{corpo['registro_id']}/reprocessar", headers=cabecalhos
            ).status_code
            == 401
        )
    assert sql("SELECT count(*) FROM tarefa") == [(0,)]


def test_corpo_grande_demais_responde_413(cliente, interno) -> None:
    corpo = corpo_c4(sobra="x" * (70 * 1024))
    resposta = cliente.post("/interno/tarefas", json=corpo, headers=interno)

    assert resposta.status_code == 413
