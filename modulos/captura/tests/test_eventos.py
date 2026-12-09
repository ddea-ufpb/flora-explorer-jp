"""Consumo de E1 (plano 02-02, AC-6): idempotente; vale o ocorrido_em mais recente."""

import uuid
from datetime import UTC, datetime, timedelta

import imagens_teste as img
import pytest
from test_compressao import _novo


def _e1(linha, rid, resultado="identificado", ocorrido=None, evento_id=None, **extra):
    autor, celula, capturado = linha(
        "SELECT autor_id, celula_publica, capturado_em FROM captura.registro WHERE id = %s",
        (rid,),
    )
    dados = {
        "registro_id": rid,
        "autor_id": str(autor),
        "celula_publica": celula,
        "capturado_em": capturado.isoformat(),
        "resultado": resultado,
        "especie_id": 42 if resultado == "identificado" else None,
        "nome_sugerido": "Handroanthus impetiginosus" if resultado != "rejeitado" else None,
        "confianca": 0.87 if resultado == "identificado" else 0.2,
        "limiar": 0.5,
        "motivo": "Foto sem planta." if resultado == "rejeitado" else None,
    }
    dados.update(extra)
    return {
        "evento_id": str(evento_id or uuid.uuid4()),
        "tipo": "identificacao.concluida",
        "ocorrido_em": (ocorrido or datetime.now(UTC)).isoformat(),
        "dados": dados,
    }


@pytest.fixture
def processando(cliente, autores, processar):
    rid = _novo(cliente, autores, img.png(300, 200))
    processar()
    return rid


def _estado(linha, rid):
    return linha(
        "SELECT r.status, r.motivo, i.resultado, i.especie_id FROM captura.registro r"
        " LEFT JOIN captura.resultado_identificacao i ON i.registro_id = r.id WHERE r.id = %s",
        (rid,),
    )


@pytest.mark.parametrize(
    ("resultado", "esperado"),
    [
        ("identificado", ("processado", None, "identificado", 42)),
        ("nao_identificado", ("processado", None, "nao_identificado", None)),
        ("rejeitado", ("rejeitado", "Foto sem planta.", "rejeitado", None)),
    ],
)
def test_e1_aplica_resultado(cliente, interno, linha, processando, resultado, esperado):
    r = cliente.post("/eventos", headers=interno, json=_e1(linha, processando, resultado))
    assert r.status_code == 200, r.text
    assert r.json()["situacao"] == "aplicado"
    assert _estado(linha, processando) == esperado


def test_e1_repetido_nao_tem_efeito(cliente, interno, linha, processando):
    evento = _e1(linha, processando)
    assert cliente.post("/eventos", headers=interno, json=evento).json()["situacao"] == "aplicado"
    # Mesmo evento_id, outro conteúdo: ignorado.
    evento["dados"].update(resultado="rejeitado", especie_id=None, motivo="x")
    r = cliente.post("/eventos", headers=interno, json=evento)
    assert (r.status_code, r.json()["situacao"]) == (200, "repetido")
    assert _estado(linha, processando)[0] == "processado"


def test_e1_mais_antigo_nao_sobrescreve(cliente, interno, linha, processando):
    agora = datetime.now(UTC)
    novo = _e1(linha, processando, "identificado", ocorrido=agora)
    antigo = _e1(linha, processando, "rejeitado", ocorrido=agora - timedelta(hours=1))
    cliente.post("/eventos", headers=interno, json=novo)
    r = cliente.post("/eventos", headers=interno, json=antigo)
    assert r.json()["situacao"] == "antigo"
    assert _estado(linha, processando) == ("processado", None, "identificado", 42)

    mais_novo = _e1(linha, processando, "nao_identificado", ocorrido=agora + timedelta(hours=1))
    cliente.post("/eventos", headers=interno, json=mais_novo)
    assert _estado(linha, processando)[2] == "nao_identificado"


def test_e1_de_registro_inexistente_e_ignorado(cliente, interno, linha, processando):
    evento = _e1(linha, processando)
    evento["dados"]["registro_id"] = str(uuid.uuid4())
    r = cliente.post("/eventos", headers=interno, json=evento)
    assert (r.status_code, r.json()["situacao"]) == (200, "registro_inexistente")


def test_tipo_desconhecido_e_ignorado(cliente, interno):
    evento = {
        "evento_id": str(uuid.uuid4()),
        "tipo": "catalogo.algo",
        "ocorrido_em": datetime.now(UTC).isoformat(),
        "dados": {},
    }
    r = cliente.post("/eventos", headers=interno, json=evento)
    assert r.status_code == 200 and r.json()["ignorado"] is True


@pytest.mark.parametrize(
    "estragar",
    [
        lambda e: e.pop("evento_id"),
        lambda e: e.update(ocorrido_em="2026-12-08T10:00:00"),  # sem fuso
        lambda e: e["dados"].pop("resultado"),
        lambda e: e["dados"].update(resultado="identificado", especie_id=None),
        lambda e: e["dados"].update(resultado="rejeitado", especie_id=None, motivo="  "),
        lambda e: e["dados"].update(confianca=1.5),
    ],
)
def test_e1_invalido_422(cliente, interno, linha, processando, estragar):
    evento = _e1(linha, processando)
    estragar(evento)
    r = cliente.post("/eventos", headers=interno, json=evento)
    assert r.status_code == 422
    assert r.headers["content-type"].startswith("application/problem+json")
    assert _estado(linha, processando)[0] == "processando"


def test_eventos_sem_token_interno_401(cliente, linha, processando, autores):
    evento = _e1(linha, processando)
    assert cliente.post("/eventos", json=evento).status_code == 401
    _, cab_sessao = autores()
    assert cliente.post("/eventos", headers=cab_sessao, json=evento).status_code == 401


def test_e1_antes_da_compressao_409_e_nao_consome(cliente, autores, interno, linha, processar):
    rid = _novo(cliente, autores, img.png(300, 200))
    evento = _e1(linha, rid)
    r = cliente.post("/eventos", headers=interno, json=evento)
    assert r.status_code == 409
    assert r.json()["title"] == "Conflito"
    processar()
    # O mesmo evento, reenviado depois da compressão, é aplicado (não ficou marcado como visto).
    r = cliente.post("/eventos", headers=interno, json=evento)
    assert r.json()["situacao"] == "aplicado"
    assert _estado(linha, rid)[0] == "processado"


def test_e1_de_registro_rejeitado_na_compressao_e_ignorado(
    cliente, autores, interno, linha, processar
):
    rid = _novo(cliente, autores, img.jpeg_truncado())
    processar()
    r = cliente.post("/eventos", headers=interno, json=_e1(linha, rid))
    assert (r.status_code, r.json()["situacao"]) == (200, "sem_foto_final")
    assert _estado(linha, rid)[:2] == ("rejeitado", "Não foi possível ler a foto; tente outra.")


def test_evento_grande_demais_413_antes_do_token(cliente):
    r = cliente.post(
        "/eventos",
        content=b"{" + b" " * (70 * 1024) + b"}",
        headers={"Content-Type": "application/json"},
    )
    assert r.status_code == 413
