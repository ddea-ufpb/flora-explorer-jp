"""Worker de saída (plano 02-02, AC-4): entrega pelo menos uma vez, sem duplicar na mesma rodada."""

import json
import threading
import uuid

import psycopg
from conftest import INTERNO_TESTE, _database_url

from flora_captura import armazenamento, banco, saida


def _inserir(tipo, destino, corpo):
    with psycopg.connect(_database_url(), autocommit=True) as c:
        return c.execute(
            "INSERT INTO captura.saida (tipo, destino, corpo) VALUES (%s, %s, %s) RETURNING id",
            (tipo, destino, json.dumps(corpo)),
        ).fetchone()[0]


def _item(linha, iid):
    return linha(
        "SELECT estado, tentativas, enviada_em IS NOT NULL, ultimo_erro,"
        " disponivel_em > now() FROM captura.saida WHERE id = %s",
        (iid,),
    )


def _liberar(iid):
    with psycopg.connect(_database_url(), autocommit=True) as c:
        c.execute("UPDATE captura.saida SET disponivel_em = now() WHERE id = %s", (iid,))


def _c4():
    return {
        "registro_id": str(uuid.uuid4()),
        "autor_id": str(uuid.uuid4()),
        "celula_publica": "31985:1:2",
        "capturado_em": "2026-12-08T10:00:00+00:00",
    }


def test_c4_reagenda_em_erro_e_marca_enviado_em_2xx(saida_vazia, servidor, entregar, linha):
    corpo = _c4()
    iid = _inserir("tarefa_identificacao", "identificacao", corpo)
    servidor.respostas = [500]

    assert entregar() == 1
    estado, tentativas, enviada, erro, futuro = _item(linha, iid)
    assert (estado, tentativas, enviada, futuro) == ("pendente", 1, False, True)
    assert "500" in erro

    _liberar(iid)
    assert entregar() == 1
    assert _item(linha, iid)[:3] == ("enviado", 1, True)

    assert len(servidor.requisicoes) == 2
    for req in servidor.requisicoes:
        assert req["caminho"] == "/interno/tarefas"
        assert req["cabecalhos"]["authorization"] == f"Bearer {INTERNO_TESTE}"
        assert req["corpo"] == corpo


def test_erro_de_rede_reagenda(saida_vazia, ambiente_app, monkeypatch, entregar, linha):
    monkeypatch.setenv("IDENTIFICACAO_URL", "http://127.0.0.1:9")  # porta fechada
    iid = _inserir("tarefa_identificacao", "identificacao", _c4())
    entregar()
    assert _item(linha, iid)[:2] == ("pendente", 1)


def test_destino_sem_url_reagenda(saida_vazia, ambiente_app, entregar, linha):
    iid = _inserir("tarefa_identificacao", "identificacao", _c4())
    entregar()
    estado, tentativas, _, erro, _ = _item(linha, iid)
    assert (estado, tentativas) == ("pendente", 1)
    assert "IDENTIFICACAO_URL" in erro


def test_evento_vai_no_envelope_para_eventos(saida_vazia, servidor, entregar):
    with banco.pool().connection() as conn, conn.transaction():
        gravados = saida.publicar_evento(
            conn, "registro.apagado", {"registro_id": "r", "autor_id": "a"}
        )
    assert gravados == 2  # identificacao e catalogo têm URL; mapa não
    entregar()
    assert sorted(r["caminho"] for r in servidor.requisicoes) == ["/eventos", "/eventos"]
    envelopes = [r["corpo"] for r in servidor.requisicoes]
    assert envelopes[0] == envelopes[1]  # mesmo evento_id para todos os consumidores
    env = envelopes[0]
    assert set(env) == {"evento_id", "tipo", "ocorrido_em", "dados"}
    assert env["tipo"] == "registro.apagado"
    assert env["dados"] == {"registro_id": "r", "autor_id": "a"}
    uuid.UUID(env["evento_id"])


def test_apagar_objeto_remove_e_aceita_chave_ausente(saida_vazia, ambiente_app, entregar, linha):
    fotos = armazenamento.padrao()
    chave = f"brutas/{uuid.uuid4()}"
    fotos.gravar(chave, b"x", "application/octet-stream")
    presente = _inserir("apagar_objeto", "s3", {"chave": chave})
    ausente = _inserir("apagar_objeto", "s3", {"chave": f"brutas/{uuid.uuid4()}"})
    entregar()
    assert not fotos.existe(chave)
    assert _item(linha, presente)[0] == "enviado"
    assert _item(linha, ausente)[0] == "enviado"


def test_dois_workers_nao_duplicam(saida_vazia, servidor):
    corpos = [_c4() for _ in range(10)]
    for corpo in corpos:
        _inserir("tarefa_identificacao", "identificacao", corpo)

    pool, fotos = banco.pool(), armazenamento.padrao()

    def worker():
        with saida.cliente_http() as http:
            while saida.entregar_um(pool, http, fotos):
                pass

    threads = [threading.Thread(target=worker) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=60)

    recebidos = [r["corpo"]["registro_id"] for r in servidor.requisicoes]
    assert sorted(recebidos) == sorted(c["registro_id"] for c in corpos)
