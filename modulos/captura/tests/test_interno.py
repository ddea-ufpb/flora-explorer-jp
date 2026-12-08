"""C3 (plano 02-02, AC-5): URL assinada da foto final, só para módulo interno."""

import urllib.request
import uuid

import imagens_teste as img
import pytest
from conftest import emitir_token_teste
from test_compressao import _novo


def test_c3_devolve_url_que_baixa_foto_sem_exif(cliente, autores, processar, interno):
    rid = _novo(cliente, autores, img.jpeg_com_gps(1200, 900))
    processar()
    r = cliente.get(f"/interno/registros/{rid}/foto", headers=interno)
    assert r.status_code == 200, r.text
    corpo = r.json()
    assert set(corpo) == {"url", "expira_em"}
    assert "X-Amz-Expires=300" in corpo["url"]
    with urllib.request.urlopen(corpo["url"], timeout=10) as resposta:
        foto = img.abrir(resposta.read())
    assert len(foto.getexif()) == 0


def test_c3_404_enquanto_recebido_e_inexistente(cliente, autores, interno):
    rid = _novo(cliente, autores, img.png(300, 200))
    assert cliente.get(f"/interno/registros/{rid}/foto", headers=interno).status_code == 404
    r = cliente.get(f"/interno/registros/{uuid.uuid4()}/foto", headers=interno)
    assert r.status_code == 404
    assert r.headers["content-type"].startswith("application/problem+json")


@pytest.mark.parametrize("cabecalho", [None, "Bearer errado", "Basic abc"])
def test_c3_sem_token_interno_401(cliente, cabecalho):
    headers = {"Authorization": cabecalho} if cabecalho else {}
    r = cliente.get(f"/interno/registros/{uuid.uuid4()}/foto", headers=headers)
    assert r.status_code == 401


def test_c3_recusa_token_de_sessao(cliente):
    token = emitir_token_teste(uuid.uuid4())
    r = cliente.get(
        f"/interno/registros/{uuid.uuid4()}/foto", headers={"Authorization": f"Bearer {token}"}
    )
    assert r.status_code == 401


def test_url_interna_e_publica_usam_hosts_diferentes(ambiente_app):
    import os

    from flora_captura.armazenamento import Armazenamento

    armaz = Armazenamento(
        "http://s3:8333",
        os.environ["S3_ACESSO_CAPTURA"],
        os.environ["S3_SEGREDO_CAPTURA"],
        "flora-fotos",
        endpoint_publico="https://fotos.exemplo.org",
    )
    assert armaz.url_assinada("registros/x.jpg").startswith("https://fotos.exemplo.org/")
    assert armaz.url_assinada("registros/x.jpg", publica=False).startswith("http://s3:8333/")
