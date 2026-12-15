"""Consumo de E1 e E3 (CONTRATOS §4; QUESTIONARIO-FASE3 0.4, 2.1 e 2.5)."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest

AGORA = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)
HORA = timedelta(hours=1)


@pytest.fixture
def autor() -> uuid.UUID:
    return uuid.uuid4()


def lista(corpo) -> list[tuple[int, int]]:
    return [(e["especie_id"], e["registros"]) for e in corpo["especies"]]


def quando(texto: str) -> datetime:
    return datetime.fromisoformat(texto)


def test_e1_identificado_entra_no_catalogo_pessoal(catalogo, autor) -> None:
    registro = uuid.uuid4()
    assert catalogo.e1(registro, autor, capturado_em=AGORA).status_code == 202
    assert catalogo.meu(autor)["total_especies"] == 0  # só o worker aplica
    catalogo.processar()

    corpo = catalogo.meu(autor)
    assert lista(corpo) == [(1613, 1)]
    assert quando(corpo["especies"][0]["primeira_descoberta_em"]) == AGORA
    assert corpo["especies"][0]["primeiro_registro_id"] == str(registro)
    assert catalogo.estado(catalogo.eventos[0]) == "concluido"
    # Aplicado o evento, a fila não guarda mais os dados dele.
    assert catalogo.consulta(
        "SELECT dados FROM evento WHERE evento_id = %s", catalogo.eventos[0]
    ) == [({},)]


def test_mesmo_evento_de_novo_nao_muda_nada(catalogo, autor) -> None:
    registro, evento = uuid.uuid4(), uuid.uuid4()
    assert catalogo.e1(registro, autor, evento_id=evento).status_code == 202
    catalogo.processar()
    repetido = catalogo.e1(registro, autor, 101, evento_id=evento)
    assert (repetido.status_code, repetido.json()["situacao"]) == (200, "repetido")
    catalogo.processar()
    assert lista(catalogo.meu(autor)) == [(1613, 1)]


@pytest.mark.parametrize("data", ["1970-01-01T00:00:00+00:00", "0001-01-03T00:00:00+00:00"])
def test_relogio_zerado_no_celular_nao_prende_o_evento(catalogo, autor, data) -> None:
    assert catalogo.e1(uuid.uuid4(), autor, capturado_em=quando(data)).status_code == 202
    catalogo.processar()
    assert quando(catalogo.meu(autor)["especies"][0]["primeira_descoberta_em"]) == quando(data)


def test_reidentificacao_troca_a_especie(catalogo, autor) -> None:
    registro = uuid.uuid4()
    catalogo.e1(registro, autor, 1613, ocorrido_em=AGORA)
    catalogo.e1(registro, autor, 414, ocorrido_em=AGORA + HORA)
    catalogo.processar()
    assert lista(catalogo.meu(autor)) == [(414, 1)]


def test_reidentificacao_mantem_especie_com_outro_registro(catalogo, autor) -> None:
    primeiro, segundo = uuid.uuid4(), uuid.uuid4()
    catalogo.e1(primeiro, autor, 1613, capturado_em=AGORA, ocorrido_em=AGORA)
    catalogo.e1(segundo, autor, 1613, capturado_em=AGORA + HORA, ocorrido_em=AGORA)
    catalogo.e1(primeiro, autor, 414, capturado_em=AGORA, ocorrido_em=AGORA + HORA)
    catalogo.processar()
    corpo = catalogo.meu(autor)
    assert sorted(lista(corpo)) == [(414, 1), (1613, 1)]
    opuntia = next(e for e in corpo["especies"] if e["especie_id"] == 1613)
    assert opuntia["primeiro_registro_id"] == str(segundo)
    assert quando(opuntia["primeira_descoberta_em"]) == AGORA + HORA


def test_e1_mais_antigo_e_ignorado(catalogo, autor) -> None:
    registro = uuid.uuid4()
    catalogo.e1(registro, autor, 414, ocorrido_em=AGORA + HORA)
    catalogo.processar()
    catalogo.e1(registro, autor, 1613, ocorrido_em=AGORA)
    catalogo.processar()
    assert lista(catalogo.meu(autor)) == [(414, 1)]


def test_rejeitado_nao_apaga_resultado_anterior(catalogo, autor) -> None:
    registro = uuid.uuid4()
    catalogo.e1(registro, autor, 1613, ocorrido_em=AGORA)
    catalogo.processar()
    catalogo.e1(
        registro,
        autor,
        None,
        resultado="rejeitado",
        motivo="falha do provedor",
        ocorrido_em=AGORA + HORA,
    )
    catalogo.processar()
    corpo = catalogo.meu(autor)
    assert (lista(corpo), corpo["sem_especie"]) == ([(1613, 1)], 0)


def test_nao_identificado_conta_a_parte_ate_ser_identificado(catalogo, autor) -> None:
    registro = uuid.uuid4()
    catalogo.e1(registro, autor, None, ocorrido_em=AGORA)
    catalogo.processar()
    corpo = catalogo.meu(autor)
    assert (corpo["total_especies"], corpo["sem_especie"]) == (0, 1)
    catalogo.e1(registro, autor, 1613, ocorrido_em=AGORA + HORA)
    catalogo.processar()
    corpo = catalogo.meu(autor)
    assert (corpo["total_especies"], corpo["sem_especie"]) == (1, 0)


def test_e3_recalcula_a_primeira_descoberta(catalogo, autor) -> None:
    primeiro, segundo = uuid.uuid4(), uuid.uuid4()
    catalogo.e1(primeiro, autor, capturado_em=AGORA)
    catalogo.e1(segundo, autor, capturado_em=AGORA + HORA)
    catalogo.processar()
    catalogo.e3(primeiro, autor)
    catalogo.processar()
    corpo = catalogo.meu(autor)
    assert lista(corpo) == [(1613, 1)]
    assert corpo["especies"][0]["primeiro_registro_id"] == str(segundo)
    assert quando(corpo["especies"][0]["primeira_descoberta_em"]) == AGORA + HORA

    catalogo.e3(segundo, autor)
    catalogo.processar()
    assert catalogo.meu(autor)["especies"] == []


def test_e1_depois_do_e3_nao_recria_nada(catalogo, autor) -> None:
    registro = uuid.uuid4()
    catalogo.e3(registro, autor)
    catalogo.processar()
    assert catalogo.e1(registro, autor).status_code == 202
    catalogo.processar()
    corpo = catalogo.meu(autor)
    assert (corpo["total_especies"], corpo["sem_especie"]) == (0, 0)
    assert catalogo.estado(catalogo.eventos[-1]) == "concluido"


def test_especie_fora_do_catalogo_falha_sem_repetir_e_e3_limpa_os_dados(catalogo, autor) -> None:
    registro = uuid.uuid4()
    catalogo.e1(registro, autor, 2_000_000_000)
    catalogo.processar()
    evento = catalogo.eventos[0]
    assert catalogo.consulta(
        "SELECT estado, tentativas, ultimo_erro FROM evento WHERE evento_id = %s", evento
    ) == [("falhou", 1, "ForeignKeyViolation")]
    catalogo.e3(registro, autor)
    catalogo.processar()
    assert catalogo.consulta("SELECT dados FROM evento WHERE evento_id = %s", evento) == [({},)]


def test_sintetico_e_declarado_na_resposta(catalogo, autor) -> None:
    registro = uuid.uuid4()
    catalogo.e1(registro, autor, sintetico=True)
    catalogo.processar()
    assert catalogo.meu(autor)["inclui_sinteticos"] is True
    catalogo.e3(registro, autor)
    catalogo.processar()
    assert catalogo.meu(autor)["inclui_sinteticos"] is False


@pytest.mark.parametrize("data", ["9999-12-31T23:59:59-03:00", "0001-01-01T00:00:00+14:00"])
def test_ocorrido_em_absurdo_nao_entra_na_fila(catalogo, autor, data) -> None:
    resposta = catalogo.e1(uuid.uuid4(), autor, ocorrido_em=datetime.fromisoformat(data))
    assert resposta.status_code == 422


def test_tipo_desconhecido_e_ignorado_com_200(catalogo) -> None:
    resposta = catalogo.publicar("outro.evento", {})
    assert (resposta.status_code, resposta.json()["ignorado"]) == (200, True)


@pytest.mark.parametrize(
    "mudanca",
    [
        {"registro_id": "x"},
        {"capturado_em": "2026-12-14T12:00:00"},  # sem fuso
        {"capturado_em": "9999-12-31T23:59:59-03:00"},  # o Postgres aceita, o Python não lê
        {"resultado": "identificado", "especie_id": None},
        {"resultado": "nao_identificado"},
        {"especie_id": 3_000_000_000},
    ],
)
def test_dados_fora_do_contrato_dao_422(catalogo, autor, mudanca, interno) -> None:
    dados = {
        "registro_id": str(uuid.uuid4()),
        "autor_id": str(autor),
        "capturado_em": AGORA.isoformat(),
        "resultado": "identificado",
        "especie_id": 1613,
    }
    resposta = catalogo.cliente.post(
        "/eventos",
        headers=interno,
        json={
            "evento_id": str(uuid.uuid4()),
            "tipo": "identificacao.concluida",
            "ocorrido_em": AGORA.isoformat(),
            "dados": {**dados, **mudanca},
        },
    )
    assert resposta.status_code == 422
    assert resposta.headers["content-type"] == "application/problem+json"


@pytest.mark.parametrize("token", [None, "errado", "sessao"])
def test_eventos_exige_o_token_interno(cliente, autor, token, emitir_token) -> None:
    valor = emitir_token(autor) if token == "sessao" else token
    cabecalhos = {"Authorization": f"Bearer {valor}"} if valor else {}
    corpo = {
        "evento_id": str(uuid.uuid4()),
        "tipo": "registro.apagado",
        "ocorrido_em": AGORA.isoformat(),
        "dados": {},
    }
    assert cliente.post("/eventos", json=corpo, headers=cabecalhos).status_code == 401
