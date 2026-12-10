"""AC-5: consumo de E3 `registro.apagado`."""

import uuid
from datetime import UTC, datetime

from apoio import nova_tarefa, sql


def envelope(tipo="registro.apagado", **dados) -> dict:
    return {
        "evento_id": str(uuid.uuid4()),
        "tipo": tipo,
        "ocorrido_em": datetime.now(UTC).isoformat(),
        "dados": {k: str(v) for k, v in dados.items()},
    }


def test_e3_apaga_identificacoes_tarefa_e_candidatos(processar, duplos, cliente, interno) -> None:
    duplos.cenario_padrao = "fora"
    apagado, outro = nova_tarefa(), nova_tarefa()
    processar(duplos)
    assert sql("SELECT vezes FROM nome_sem_correspondencia") == [(2,)]
    e1_antes = sql("SELECT count(*) FROM saida")[0][0]

    evento = envelope(registro_id=apagado["registro_id"], autor_id=apagado["autor_id"])
    resposta = cliente.post("/eventos", json=evento, headers=interno)

    assert resposta.status_code == 200
    assert resposta.json()["situacao"] == "aplicado"
    contar = "SELECT count(*) FROM {} WHERE registro_id = %s"
    for tabela in ("identificacao", "tarefa"):
        assert sql(contar.format(tabela), (apagado["registro_id"],)) == [(0,)]
        assert sql(contar.format(tabela), (outro["registro_id"],)) == [(1,)]
    assert sql("SELECT vezes FROM nome_sem_correspondencia") == [(1,)]
    # E1 ainda não entregue do registro apagado sai da fila; o do outro registro fica.
    assert e1_antes == 6
    restantes = sql("SELECT DISTINCT corpo -> 'dados' ->> 'registro_id' FROM saida")
    assert restantes == [(str(outro["registro_id"]),)]
    assert sql(
        "SELECT count(*) FROM registro_apagado WHERE registro_id = %s", (apagado["registro_id"],)
    ) == [(1,)]

    outro_evento = envelope(registro_id=outro["registro_id"], autor_id=outro["autor_id"])
    cliente.post("/eventos", json=outro_evento, headers=interno)
    assert sql("SELECT count(*) FROM nome_sem_correspondencia") == [(0,)]


def test_e3_repetido_nao_tem_efeito(cliente, interno) -> None:
    t = nova_tarefa()
    evento = envelope(registro_id=t["registro_id"], autor_id=t["autor_id"])

    primeira = cliente.post("/eventos", json=evento, headers=interno)
    nova = nova_tarefa(registro_id=t["registro_id"])  # inserida direto, sem passar pelo C4
    segunda = cliente.post("/eventos", json=evento, headers=interno)

    assert (primeira.json()["situacao"], segunda.json()["situacao"]) == ("sem_dados", "repetido")
    assert sql("SELECT id FROM tarefa") == [(nova["id"],)]


def test_e3_de_registro_desconhecido_responde_200(cliente, interno) -> None:
    resposta = cliente.post(
        "/eventos", json=envelope(registro_id=uuid.uuid4(), autor_id=uuid.uuid4()), headers=interno
    )
    assert resposta.status_code == 200


def test_tipo_desconhecido_e_ignorado(cliente, interno) -> None:
    resposta = cliente.post("/eventos", json=envelope("outro.evento", x=1), headers=interno)

    assert resposta.status_code == 200
    assert resposta.json()["ignorado"] is True


def test_e3_sem_token_responde_401(cliente) -> None:
    t = nova_tarefa()
    evento = envelope(registro_id=t["registro_id"], autor_id=t["autor_id"])

    assert cliente.post("/eventos", json=evento).status_code == 401
    assert sql("SELECT count(*) FROM tarefa") == [(1,)]


def test_e3_com_dados_invalidos_responde_422(cliente, interno) -> None:
    resposta = cliente.post("/eventos", json=envelope(registro_id="x"), headers=interno)
    assert resposta.status_code == 422


def test_evento_grande_demais_responde_413(cliente, interno) -> None:
    evento = envelope("outro.evento", sobra="x" * (70 * 1024))
    assert cliente.post("/eventos", json=evento, headers=interno).status_code == 413
