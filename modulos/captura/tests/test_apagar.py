"""Consulta completa e remoção pelo autor (plano 02-02, AC-7)."""

import urllib.request
import uuid

import imagens_teste as img
from test_consulta import CAMPOS_PRECISOS
from test_eventos import _e1


def test_consulta_traz_identificacao_e_foto_url(cliente, autores, processar, interno, linha):
    _, cab = autores()
    from test_envio import enviar

    rid = enviar(cliente, cab, foto=img.jpeg_com_gps(1200, 900)).json()["registro_id"]
    processar()
    cliente.post("/eventos", headers=interno, json=_e1(linha, rid))

    r = cliente.get(f"/registros/{rid}", headers=cab)
    assert r.status_code == 200, r.text
    corpo = r.json()
    assert corpo["status"] == "processado"
    assert corpo["identificacao"] == {
        "resultado": "identificado",
        "especie_id": 42,
        "nome_sugerido": "Handroanthus impetiginosus",
        "confianca": 0.87,
    }
    assert "X-Amz-Expires=300" in corpo["foto_url"]
    with urllib.request.urlopen(corpo["foto_url"], timeout=10) as resposta:
        assert len(img.abrir(resposta.read()).getexif()) == 0
    assert not set(CAMPOS_PRECISOS) & corpo.keys()


def test_consulta_de_rejeitado_traz_motivo(cliente, autores, processar):
    _, cab = autores()
    from test_envio import enviar

    rid = enviar(cliente, cab, foto=img.jpeg_truncado()).json()["registro_id"]
    processar()
    corpo = cliente.get(f"/registros/{rid}", headers=cab).json()
    assert corpo["status"] == "rejeitado"
    assert corpo["motivo"]
    assert corpo["foto_url"] is None  # a bruta nunca é entregue


def test_delete_apaga_registro_publica_e3_e_remove_fotos(
    saida_vazia, servidor, cliente, autores, processar, entregar, interno, linha, contar, fotos
):
    autor, cab = autores()
    from test_envio import enviar

    rid = enviar(cliente, cab, foto=img.png(400, 300)).json()["registro_id"]
    processar()
    cliente.post("/eventos", headers=interno, json=_e1(linha, rid))
    chave_final = linha("SELECT foto_chave FROM captura.registro WHERE id = %s", (rid,))[0]
    assert fotos.existe(chave_final)

    r = cliente.delete(f"/registros/{rid}", headers=cab)
    assert r.status_code == 204 and r.content == b""
    assert contar("SELECT count(*) FROM captura.registro WHERE id = %s", (rid,)) == 0
    assert (
        contar(
            "SELECT count(*) FROM captura.resultado_identificacao WHERE registro_id = %s", (rid,)
        )
        == 0
    )
    assert (
        contar("SELECT count(*) FROM captura.fila_compressao WHERE registro_id = %s", (rid,)) == 0
    )
    assert (
        contar(
            "SELECT count(*) FROM captura.saida WHERE tipo = 'evento'"
            " AND corpo->>'tipo' = 'registro.apagado' AND corpo->'dados'->>'registro_id' = %s",
            (rid,),
        )
        == 2  # identificacao e catalogo configurados no servidor falso
    )

    servidor.requisicoes.clear()
    entregar()
    e3 = [q["corpo"] for q in servidor.requisicoes if q["caminho"] == "/eventos"]
    assert len(e3) == 2
    assert e3[0]["dados"] == {"registro_id": rid, "autor_id": str(autor)}
    assert not fotos.existe(chave_final)
    assert not fotos.existe(f"brutas/{rid}")

    assert cliente.delete(f"/registros/{rid}", headers=cab).status_code == 404


def test_delete_de_outro_autor_ou_sem_token(cliente, autores):
    _, cab_a = autores()
    _, cab_b = autores()
    from test_envio import enviar

    rid = enviar(cliente, cab_a).json()["registro_id"]
    assert cliente.delete(f"/registros/{rid}", headers=cab_b).status_code == 404
    assert cliente.delete(f"/registros/{rid}").status_code == 401
    assert cliente.delete(f"/registros/{uuid.uuid4()}", headers=cab_b).status_code == 404
    assert cliente.get(f"/registros/{rid}", headers=cab_a).status_code == 200


def test_delete_antes_da_compressao_remove_a_bruta(saida_vazia, cliente, autores, entregar, fotos):
    _, cab = autores()
    from test_envio import enviar

    rid = enviar(cliente, cab).json()["registro_id"]
    assert fotos.existe(f"brutas/{rid}")
    assert cliente.delete(f"/registros/{rid}", headers=cab).status_code == 204
    entregar()
    assert not fotos.existe(f"brutas/{rid}")
