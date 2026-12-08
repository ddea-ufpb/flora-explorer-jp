import threading
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from fotos_teste import HEIC, JPEG, PNG, TEXTO, WEBP

CENTRO = (-7.1195, -34.8631)  # centro de João Pessoa
CABEDELO = (-6.9817, -34.8339)  # município vizinho
DOZE_MB = 12 * 1024 * 1024


def campos(client_uuid=None, lat=CENTRO[0], lon=CENTRO[1], precisao="10", **extra):
    dados = {
        "client_uuid": str(client_uuid or uuid.uuid4()),
        "latitude": str(lat),
        "longitude": str(lon),
        "capturado_em": (datetime.now(UTC) - timedelta(minutes=2)).isoformat(),
    }
    if precisao is not None:
        dados["precisao_m"] = precisao
    dados.update(extra)
    return dados


def enviar(cliente, cabecalhos, foto=JPEG, nome="planta.jpg", **kw):
    return cliente.post(
        "/registros", headers=cabecalhos, data=campos(**kw), files={"foto": (nome, foto)}
    )


def celula_esperada(conn, lat, lon) -> str:
    return conn.execute(
        "SELECT '31985:' || floor(ST_X(t) / 250)::bigint || ':' || floor(ST_Y(t) / 250)::bigint"
        " FROM (SELECT ST_Transform(ST_SetSRID(ST_MakePoint(%s, %s), 4326), 31985) AS t) q",
        (lon, lat),
    ).fetchone()[0]


def problema(r, status):
    assert r.status_code == status, r.text
    assert r.headers["content-type"].startswith("application/problem+json")
    corpo = r.json()
    assert {"type", "title", "status", "detail"} <= corpo.keys()
    assert corpo["status"] == status
    return corpo


# AC-2 -----------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("foto", "nome"),
    [(JPEG, "a.jpg"), (PNG, "a.png"), (WEBP, "a.webp"), (HEIC, "a.heic")],
    ids=["jpeg", "png", "webp", "heic"],
)
def test_envio_valido_aceito_persistido_e_enfileirado(
    cliente, autores, fotos, conn, contar, linha, foto, nome
) -> None:
    autor, cab = autores()
    r = enviar(cliente, cab, foto=foto, nome=nome)
    assert r.status_code == 202, r.text
    corpo = r.json()
    assert corpo["status"] == "recebido"
    registro_id = uuid.UUID(corpo["registro_id"])

    dados = linha(
        "SELECT autor_id, celula_publica, foto_chave, status, precisao_m"
        " FROM captura.registro WHERE id = %s",
        (registro_id,),
    )
    assert dados is not None
    autor_id, celula, chave, status, precisao = dados
    assert autor_id == autor
    assert celula == celula_esperada(conn, *CENTRO)
    assert chave == f"brutas/{registro_id}"
    assert (status, precisao) == ("recebido", 10)
    assert fotos.existe(chave)
    assert (
        contar(
            "SELECT count(*) FROM captura.fila_compressao"
            " WHERE registro_id = %s AND estado = 'pendente'",
            (registro_id,),
        )
        == 1
    )


# AC-3 -----------------------------------------------------------------------------------------


def test_reenvio_mesmo_client_uuid_devolve_o_mesmo_registro(cliente, autores, contar) -> None:
    autor, cab = autores()
    client = uuid.uuid4()
    primeiro = enviar(cliente, cab, client_uuid=client)
    segundo = enviar(cliente, cab, client_uuid=client)
    assert (primeiro.status_code, segundo.status_code) == (202, 200)
    assert primeiro.json()["registro_id"] == segundo.json()["registro_id"]
    assert contar("SELECT count(*) FROM captura.registro WHERE autor_id = %s", (autor,)) == 1
    assert (
        contar(
            "SELECT count(*) FROM captura.fila_compressao f JOIN captura.registro r"
            " ON r.id = f.registro_id WHERE r.autor_id = %s",
            (autor,),
        )
        == 1
    )


def test_mesmo_client_uuid_de_outro_autor_cria_registro_proprio(cliente, autores) -> None:
    client = uuid.uuid4()
    _, cab_a = autores()
    _, cab_b = autores()
    a = enviar(cliente, cab_a, client_uuid=client)
    b = enviar(cliente, cab_b, client_uuid=client)
    assert (a.status_code, b.status_code) == (202, 202)
    assert a.json()["registro_id"] != b.json()["registro_id"]


def test_reenvios_simultaneos_criam_um_registro_so(cliente, autores, contar) -> None:
    autor, cab = autores()
    client = uuid.uuid4()
    respostas = []
    barreira = threading.Barrier(4)

    def disparar():
        barreira.wait()
        respostas.append(enviar(cliente, cab, client_uuid=client))

    threads = [threading.Thread(target=disparar) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    codigos = sorted(r.status_code for r in respostas)
    assert codigos.count(202) == 1 and codigos.count(200) == 3, codigos
    assert len({r.json()["registro_id"] for r in respostas}) == 1
    assert contar("SELECT count(*) FROM captura.registro WHERE autor_id = %s", (autor,)) == 1


# AC-4 -----------------------------------------------------------------------------------------


def _nada_gravado(contar, autor):
    assert contar("SELECT count(*) FROM captura.registro WHERE autor_id = %s", (autor,)) == 0


def test_foto_acima_de_12_mb_da_413(cliente, autores, contar) -> None:
    autor, cab = autores()
    problema(enviar(cliente, cab, foto=JPEG + b"\x00" * (DOZE_MB + 1 - len(JPEG))), 413)
    _nada_gravado(contar, autor)


def test_foto_com_exatos_12_mb_aceita(cliente, autores) -> None:
    _, cab = autores()
    r = enviar(cliente, cab, foto=JPEG + b"\x00" * (DOZE_MB - len(JPEG)))
    assert r.status_code == 202, r.text


def test_corpo_muito_maior_que_o_limite_cortado_antes_da_rota(cliente, autores, contar) -> None:
    autor, cab = autores()
    problema(enviar(cliente, cab, foto=JPEG + b"\x00" * (20 * 1024 * 1024)), 413)
    _nada_gravado(contar, autor)


def test_bytes_que_nao_sao_imagem_dao_415_mesmo_com_nome_jpg(cliente, autores, contar) -> None:
    autor, cab = autores()
    problema(enviar(cliente, cab, foto=TEXTO, nome="planta.jpg"), 202)  # PROVA DE VERMELHO
    _nada_gravado(contar, autor)


@pytest.mark.parametrize("precisao", [None, "100.5", "101", "-1", "nan", "inf"])
def test_precisao_ausente_ou_acima_de_100_da_422(cliente, autores, contar, precisao) -> None:
    autor, cab = autores()
    corpo = problema(enviar(cliente, cab, precisao=precisao), 422)
    if precisao in (None, "100.5", "101"):
        assert "céu aberto" in corpo["detail"]
    _nada_gravado(contar, autor)


def test_fora_de_joao_pessoa_da_422(cliente, autores, contar) -> None:
    autor, cab = autores()
    corpo = problema(enviar(cliente, cab, lat=CABEDELO[0], lon=CABEDELO[1]), 422)
    assert "João Pessoa" in corpo["detail"]
    _nada_gravado(contar, autor)


def test_data_no_futuro_da_422(cliente, autores, contar) -> None:
    autor, cab = autores()
    futuro = (datetime.now(UTC) + timedelta(minutes=10)).isoformat()
    problema(enviar(cliente, cab, capturado_em=futuro), 422)
    _nada_gravado(contar, autor)


def test_data_sem_fuso_da_422(cliente, autores, contar) -> None:
    autor, cab = autores()
    problema(enviar(cliente, cab, capturado_em="2026-12-08T10:00:00"), 422)
    _nada_gravado(contar, autor)


def test_coordenada_fora_do_intervalo_da_422(cliente, autores, contar) -> None:
    autor, cab = autores()
    problema(enviar(cliente, cab, lat="95"), 422)
    _nada_gravado(contar, autor)


def test_erro_de_validacao_nao_devolve_o_valor_enviado(cliente, autores) -> None:
    _, cab = autores()
    r = enviar(cliente, cab, lat="-7.123456789abc")
    problema(r, 422)
    assert "-7.123456789abc" not in r.text


# AC-6 -----------------------------------------------------------------------------------------


def _divergencia(linha, registro_id) -> bool:
    return linha("SELECT divergencia_exif FROM captura.registro WHERE id = %s", (registro_id,))[0]


@pytest.mark.parametrize(
    ("exif", "esperado"),
    [
        ((CENTRO[0] + 0.0045, CENTRO[1]), True),  # ~500 m ao norte
        ((CENTRO[0] + 0.00045, CENTRO[1]), False),  # ~50 m
        (None, False),
    ],
)
def test_divergencia_do_exif_marcada_sem_recusar(cliente, autores, linha, exif, esperado) -> None:
    _, cab = autores()
    extra = {} if exif is None else {"exif_lat": str(exif[0]), "exif_lon": str(exif[1])}
    r = enviar(cliente, cab, **extra)
    assert r.status_code == 202, r.text
    assert _divergencia(linha, r.json()["registro_id"]) is esperado


def test_exif_pela_metade_da_422(cliente, autores) -> None:
    _, cab = autores()
    problema(enviar(cliente, cab, exif_lat=str(CENTRO[0])), 422)
