"""Consumo de E1 e E3 pelo mapa (CONTRATOS §4; QUESTIONARIO-FASE3 0.4 e 3.2)."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest

from flora_mapa import banco, contribuicoes

AGORA = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)
HORA = timedelta(hours=1)


def linhas(mapa, registro):
    return mapa.consulta(
        "SELECT resultado, especie_id FROM contribuicao WHERE registro_id = %s", registro
    )


def test_repetido_reidentificado_e_antigo(mapa) -> None:
    celula, registro, evento = mapa.celula(), uuid.uuid4(), uuid.uuid4()
    mapa.e1(celula, registro=registro, evento_id=evento, ocorrido_em=AGORA)
    mapa.e1(celula, especie=414, registro=registro, evento_id=evento, ocorrido_em=AGORA)
    mapa.aplicar()
    assert linhas(mapa, registro) == [("identificado", 1613)]
    mapa.e1(celula, especie=414, registro=registro, ocorrido_em=AGORA + HORA)
    mapa.aplicar()
    assert linhas(mapa, registro) == [("identificado", 414)]
    mapa.e1(celula, especie=None, registro=registro, ocorrido_em=AGORA - HORA)
    mapa.aplicar()
    assert linhas(mapa, registro) == [("identificado", 414)]


@pytest.mark.parametrize("data", ["1970-01-01T00:00:00+00:00", "0001-01-03T00:00:00+00:00"])
def test_relogio_zerado_no_celular_nao_prende_o_evento(mapa, data) -> None:
    registro = mapa.e1(mapa.celula(), capturado_em=data)
    mapa.aplicar()
    assert linhas(mapa, registro) == [("identificado", 1613)]


def test_rejeitado_e_ignorado(mapa) -> None:
    registro = mapa.e1(mapa.celula(), especie=None, resultado="rejeitado", motivo="falha")
    mapa.aplicar()
    assert linhas(mapa, registro) == []


def test_e1_depois_do_e3_nao_recria(mapa) -> None:
    registro = uuid.uuid4()
    mapa.e3(registro)
    mapa.aplicar()
    mapa.e1(mapa.celula(), registro=registro)
    mapa.aplicar()
    assert linhas(mapa, registro) == []
    # Aplicado o evento, a fila não guarda mais os dados dele.
    assert mapa.consulta(
        "SELECT DISTINCT estado, dados FROM evento WHERE evento_id = ANY(%s)", mapa.eventos
    ) == [("concluido", {})]


def test_falha_passageira_nunca_descarta_a_remocao(mapa, monkeypatch) -> None:
    registro = mapa.e1(mapa.celula())
    mapa.aplicar()
    mapa.e3(registro)

    def quebra(*_):
        raise RuntimeError("passageiro")

    with monkeypatch.context() as m:
        m.setattr(contribuicoes, "_aplicar_e3", quebra)
        for _ in range(12):
            assert contribuicoes.processar_um(banco.pool())
            mapa.db.execute(
                "UPDATE evento SET disponivel_em = now() WHERE evento_id = %s", (mapa.eventos[-1],)
            )
    mapa.aplicar()
    assert linhas(mapa, registro) == []


@pytest.mark.parametrize(
    "mudanca",
    [
        {"celula_publica": "x"},
        {"celula_publica": "4326:1:1"},
        {"celula_publica": "31985:99999:36800"},  # fora da zona: quebraria a conversão
        {"celula_publica": "31985:1172:40000"},
        {"capturado_em": "9999-12-31T23:59:59-03:00"},
        {"resultado": "nao_identificado"},
        {"especie_id": 0},
    ],
)
def test_dados_invalidos_dao_422(cliente, interno, mudanca) -> None:
    dados = {
        "registro_id": str(uuid.uuid4()),
        "autor_id": str(uuid.uuid4()),
        "celula_publica": "31985:1172:36557",
        "capturado_em": AGORA.isoformat(),
        "resultado": "identificado",
        "especie_id": 1613,
        **mudanca,
    }
    corpo = {
        "evento_id": str(uuid.uuid4()),
        "tipo": "identificacao.concluida",
        "ocorrido_em": AGORA.isoformat(),
        "dados": dados,
    }
    assert cliente.post("/eventos", json=corpo, headers=interno).status_code == 422


def test_eventos_exige_o_token_interno(cliente) -> None:
    corpo = {
        "evento_id": str(uuid.uuid4()),
        "tipo": "outro",
        "ocorrido_em": AGORA.isoformat(),
        "dados": {},
    }
    assert cliente.post("/eventos", json=corpo).status_code == 401
    errado = {"Authorization": "Bearer errado"}
    assert cliente.post("/eventos", json=corpo, headers=errado).status_code == 401
