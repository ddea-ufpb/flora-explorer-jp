import uuid
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from conftest import SEGREDO_TESTE, emitir_token_teste


def test_sessao_emitida_pelo_servidor(cliente) -> None:
    r = cliente.post("/sessao")
    assert r.status_code == 201
    corpo = r.json()
    autor = uuid.UUID(corpo["autor_id"])
    claims = jwt.decode(corpo["token"], SEGREDO_TESTE, algorithms=["HS256"])
    assert claims["sub"] == str(autor)
    assert claims["papel"] == "explorador"
    expira = datetime.fromisoformat(corpo["expira_em"])
    assert abs(expira - (datetime.now(UTC) + timedelta(days=30))) < timedelta(minutes=1)


def test_sessao_ignora_autor_enviado_pelo_cliente(cliente) -> None:
    escolhido = str(uuid.uuid4())
    r = cliente.post("/sessao", json={"autor_id": escolhido}, params={"autor_id": escolhido})
    assert r.status_code == 201
    assert r.json()["autor_id"] != escolhido


def test_duas_sessoes_sao_autores_diferentes(cliente) -> None:
    a = cliente.post("/sessao").json()["autor_id"]
    b = cliente.post("/sessao").json()["autor_id"]
    assert a != b


def _token_none(autor) -> str:
    cabecalho = jwt.utils.base64url_encode(b'{"alg":"none","typ":"JWT"}').decode()
    agora = int(datetime.now(UTC).timestamp())
    carga = f'{{"sub":"{autor}","papel":"explorador","iat":{agora},"exp":{agora + 3600}}}'
    return f"{cabecalho}.{jwt.utils.base64url_encode(carga.encode()).decode()}."


@pytest.mark.parametrize(
    "cabecalhos",
    [
        {},
        {"Authorization": "Bearer"},
        {"Authorization": "Bearer lixo"},
        {"Authorization": "Basic dXNlcjpzZW5oYQ=="},
        "outro_segredo",
        "alg_none",
        "vencido",
        "papel_invalido",
    ],
)
def test_token_ausente_ou_invalido_da_401(cliente, cabecalhos) -> None:
    autor = uuid.uuid4()
    if cabecalhos == "outro_segredo":
        token = emitir_token_teste(autor, segredo="outro-segredo-qualquer-com-mais-de-32-bytes")
    elif cabecalhos == "alg_none":
        token = _token_none(autor)
    elif cabecalhos == "vencido":
        token = emitir_token_teste(autor, validade=timedelta(seconds=-10))
    elif cabecalhos == "papel_invalido":
        agora = datetime.now(UTC)
        token = jwt.encode(
            {"sub": str(autor), "papel": "admin", "iat": agora, "exp": agora + timedelta(hours=1)},
            SEGREDO_TESTE,
            algorithm="HS256",
        )
    else:
        token = None
    if token is not None:
        cabecalhos = {"Authorization": f"Bearer {token}"}
    for r in (
        cliente.get(f"/registros/{uuid.uuid4()}", headers=cabecalhos),
        cliente.post("/registros", headers=cabecalhos, data={"client_uuid": str(uuid.uuid4())}),
    ):
        assert r.status_code == 401, r.text
        assert r.headers["content-type"].startswith("application/problem+json")
        assert r.json()["status"] == 401


@pytest.mark.parametrize(
    "segredo",
    ["curto", "troque-me-gere-um-segredo-aleatorio-com-48-bytes", ""],
    ids=["curto", "exemplo", "vazio"],
)
def test_segredo_fraco_ou_de_exemplo_recusado(monkeypatch, segredo) -> None:
    from flora_captura import config

    monkeypatch.setenv("SESSAO_SEGREDO", segredo)
    with pytest.raises(config.ConfiguracaoAusente):
        config.segredo_sessao()
