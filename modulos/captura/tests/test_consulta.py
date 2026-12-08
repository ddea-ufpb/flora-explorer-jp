import urllib.error
import urllib.request
import uuid

from test_envio import enviar

CAMPOS_PRECISOS = ("latitude", "longitude", "precisao_m", "exif_lat", "exif_lon", "geom")


def test_autor_consulta_o_proprio_registro_sem_coordenada(cliente, autores) -> None:
    _, cab = autores()
    registro_id = enviar(cliente, cab).json()["registro_id"]
    r = cliente.get(f"/registros/{registro_id}", headers=cab)
    assert r.status_code == 200, r.text
    corpo = r.json()
    assert corpo["registro_id"] == registro_id
    assert corpo["status"] == "recebido"
    assert corpo["celula_publica"].startswith("31985:")
    assert corpo["identificacao"] is None
    assert corpo["foto_url"] is None
    assert not set(CAMPOS_PRECISOS) & corpo.keys()
    assert "-7.11" not in r.text and "-34.86" not in r.text


def test_envio_tambem_nao_devolve_coordenada(cliente, autores) -> None:
    _, cab = autores()
    r = enviar(cliente, cab)
    assert set(r.json()) == {"registro_id", "status"}


def test_outro_autor_recebe_404(cliente, autores) -> None:
    _, cab_a = autores()
    _, cab_b = autores()
    registro_id = enviar(cliente, cab_a).json()["registro_id"]
    r = cliente.get(f"/registros/{registro_id}", headers=cab_b)
    assert r.status_code == 404
    assert r.headers["content-type"].startswith("application/problem+json")
    inexistente = cliente.get(f"/registros/{uuid.uuid4()}", headers=cab_b)
    assert inexistente.json() == r.json()


def test_sem_token_recebe_401(cliente, autores) -> None:
    _, cab = autores()
    registro_id = enviar(cliente, cab).json()["registro_id"]
    assert cliente.get(f"/registros/{registro_id}").status_code == 401


def test_bucket_recusa_leitura_anonima(cliente, autores, fotos) -> None:
    import os

    _, cab = autores()
    registro_id = enviar(cliente, cab).json()["registro_id"]
    chave = f"brutas/{registro_id}"
    assert fotos.existe(chave)
    base = os.environ["S3_ENDPOINT"].rstrip("/")
    for url in (f"{base}/{fotos.bucket}/{chave}", f"{base}/{fotos.bucket}"):
        try:
            urllib.request.urlopen(url, timeout=5)
            raise AssertionError(f"leitura anônima aceita: {url}")
        except urllib.error.HTTPError as erro:
            assert erro.code == 403
