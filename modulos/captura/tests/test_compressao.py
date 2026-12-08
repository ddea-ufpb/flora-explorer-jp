"""Workers de compressão (plano 02-02, AC-1 a AC-3): foto final sem EXIF, exatamente uma vez."""

import threading

import imagens_teste as img
import psycopg
import pytest
from conftest import _database_url
from test_envio import enviar

from flora_captura import armazenamento, banco, compressao, config


def _registro(linha, rid):
    return linha(
        "SELECT status, foto_chave, motivo, recebido_em FROM captura.registro WHERE id = %s",
        (rid,),
    )


def _fila(linha, rid):
    return linha(
        "SELECT estado, tentativas FROM captura.fila_compressao WHERE registro_id = %s", (rid,)
    )


def _novo(cliente, autores, foto, nome="planta.jpg"):
    _, cab = autores()
    r = enviar(cliente, cab, foto=foto, nome=nome)
    assert r.status_code == 202, r.text
    return r.json()["registro_id"]


@pytest.mark.parametrize(
    ("gerar", "nome", "lado_esperado"),
    [
        (img.jpeg_com_gps, "a.jpg", (1067, 1600)),  # 3000×2000 com Orientation=6 → em pé
        (img.png, "a.png", (1600, 800)),
        (img.webp, "a.webp", (1600, 1600)),
        (img.heic, "a.heic", (1600, 1200)),
    ],
)
def test_compressao_grava_final_sem_exif(
    cliente, autores, fotos, processar, linha, contar, gerar, nome, lado_esperado
):
    rid = _novo(cliente, autores, gerar(), nome)
    assert processar() >= 1

    status, chave, motivo, recebido = _registro(linha, rid)
    assert status == "processando" and motivo is None
    assert chave == f"registros/{recebido:%Y}/{recebido:%m}/{rid}.jpg"

    final = img.abrir(fotos.ler(chave))
    assert final.format == "JPEG" and final.mode == "RGB"
    assert final.size == lado_esperado
    assert max(final.size) <= config.LADO_MAX_PX
    assert len(final.getexif()) == 0  # nem GPS, nem câmera, nem orientação
    assert not {"exif", "icc_profile", "comment", "xmp"} & final.info.keys()

    assert _fila(linha, rid) == ("concluida", 0)
    corpo = linha(
        "SELECT corpo FROM captura.saida WHERE tipo = 'tarefa_identificacao'"
        " AND corpo->>'registro_id' = %s",
        (rid,),
    )[0]
    autor, celula, capturado = linha(
        "SELECT autor_id, celula_publica, capturado_em FROM captura.registro WHERE id = %s",
        (rid,),
    )
    assert corpo == {
        "registro_id": rid,
        "autor_id": str(autor),
        "celula_publica": celula,
        "capturado_em": capturado.isoformat(),
    }
    assert (
        contar(
            "SELECT count(*) FROM captura.saida WHERE tipo = 'apagar_objeto'"
            " AND corpo->>'chave' = %s",
            (f"brutas/{rid}",),
        )
        == 1
    )


def test_bruta_some_depois_da_entrega(cliente, autores, fotos, processar, entregar, linha):
    rid = _novo(cliente, autores, img.jpeg_com_gps(1200, 900))
    processar()
    assert fotos.existe(f"brutas/{rid}")  # a remoção vai pela saída, depois do COMMIT
    entregar()
    assert not fotos.existe(f"brutas/{rid}")
    assert fotos.existe(_registro(linha, rid)[1])


def test_exatamente_uma_vez_com_quatro_workers(cliente, autores, fotos, linha, contar):
    _, cab = autores()
    ids = []
    for _ in range(20):
        r = enviar(cliente, cab, foto=img.jpeg_com_gps(900, 600))
        assert r.status_code == 202
        ids.append(r.json()["registro_id"])

    pool, armaz = banco.pool(), armazenamento.padrao()
    feitos = [0] * 4

    def worker(i):
        while compressao.processar_um(pool, armaz):
            feitos[i] += 1

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=120)

    assert sum(feitos) == 20
    assert (
        contar(
            "SELECT count(*) FROM captura.saida WHERE tipo = 'tarefa_identificacao'"
            " AND corpo->>'registro_id' = ANY(%s)",
            (ids,),
        )
        == 20
    )
    assert (
        contar(
            "SELECT count(DISTINCT foto_chave) FROM captura.registro"
            " WHERE id = ANY(%s::uuid[]) AND status = 'processando'",
            (ids,),
        )
        == 20
    )


def test_tarefa_presa_volta_a_ser_pega(cliente, autores, processar, linha):
    rid = _novo(cliente, autores, img.png(400, 300))
    with psycopg.connect(_database_url(), autocommit=True) as c:
        # Worker que morreu: em_andamento com prazo vencido.
        c.execute(
            "UPDATE captura.fila_compressao SET estado = 'em_andamento',"
            " disponivel_em = now() - interval '1 minute' WHERE registro_id = %s",
            (rid,),
        )
    processar()
    assert _registro(linha, rid)[0] == "processando"


def test_tarefa_em_andamento_no_prazo_nao_e_pega(cliente, autores, processar, linha):
    rid = _novo(cliente, autores, img.png(400, 300))
    with psycopg.connect(_database_url(), autocommit=True) as c:
        c.execute(
            "UPDATE captura.fila_compressao SET estado = 'em_andamento',"
            " disponivel_em = now() + interval '1 minute' WHERE registro_id = %s",
            (rid,),
        )
    processar()
    assert _registro(linha, rid)[0] == "recebido"


@pytest.mark.parametrize(
    ("gerar", "nome", "motivo"),
    [
        (img.jpeg_truncado, "a.jpg", compressao.MOTIVO_ILEGIVEL),
        (img.png_gigante, "a.png", compressao.MOTIVO_GRANDE),
        # Entre 1× e 2× o limite o Pillow só avisa; a checagem própria recusa.
        (lambda: img.png_gigante(8000), "a.png", compressao.MOTIVO_GRANDE),
    ],
)
def test_foto_ilegivel_rejeita_sem_nova_tentativa(
    cliente, autores, processar, linha, gerar, nome, motivo
):
    rid = _novo(cliente, autores, gerar(), nome)
    processar()
    status, chave, motivo_gravado, _ = _registro(linha, rid)
    assert (status, motivo_gravado) == ("rejeitado", motivo)
    assert chave == f"brutas/{rid}"
    assert _fila(linha, rid) == ("falhou", 0)


def test_falha_temporaria_reagenda_e_rejeita_na_terceira(
    cliente, autores, processar, linha, monkeypatch
):
    rid = _novo(cliente, autores, img.png(400, 300))

    def s3_fora(*_a, **_k):
        raise ConnectionError("S3 fora do ar")

    monkeypatch.setattr(armazenamento.Armazenamento, "ler", s3_fora)
    for tentativa in (1, 2):
        processar()
        assert _fila(linha, rid) == ("pendente", tentativa)
        espera = linha(
            "SELECT disponivel_em > now() FROM captura.fila_compressao WHERE registro_id = %s",
            (rid,),
        )[0]
        assert espera  # reagendada para o futuro
        with psycopg.connect(_database_url(), autocommit=True) as c:
            c.execute(
                "UPDATE captura.fila_compressao SET disponivel_em = now() WHERE registro_id = %s",
                (rid,),
            )
    processar()
    status, _, motivo, _ = _registro(linha, rid)
    assert (status, motivo) == ("rejeitado", compressao.MOTIVO_FALHA)
    assert _fila(linha, rid)[0] == "falhou"


def test_registro_apagado_durante_a_compressao_descarta_a_final(
    cliente, autores, fotos, linha, monkeypatch
):
    rid = _novo(cliente, autores, img.png(400, 300))
    gravar = armazenamento.Armazenamento.gravar
    gravadas = []

    def gravar_e_apagar(self, chave, dados, tipo):
        gravar(self, chave, dados, tipo)
        gravadas.append(chave)
        with psycopg.connect(_database_url(), autocommit=True) as c:
            c.execute("DELETE FROM captura.registro WHERE id = %s", (rid,))

    monkeypatch.setattr(armazenamento.Armazenamento, "gravar", gravar_e_apagar)
    assert compressao.processar_um(banco.pool(), fotos)
    assert gravadas and not fotos.existe(gravadas[0])


def test_tarefa_retomada_conta_tentativa_e_rejeita_no_limite(cliente, autores, processar, linha):
    """Worker que morre a cada tentativa (foto que derruba o decodificador) não prende a fila."""
    rid = _novo(cliente, autores, img.png(400, 300))
    with psycopg.connect(_database_url(), autocommit=True) as c:
        c.execute(
            "UPDATE captura.fila_compressao SET estado = 'em_andamento', tentativas = %s,"
            " disponivel_em = now() - interval '1 minute' WHERE registro_id = %s",
            (config.TENTATIVAS_MAX - 1, rid),
        )
    processar()
    status, _, motivo, _ = _registro(linha, rid)
    assert (status, motivo) == ("rejeitado", compressao.MOTIVO_FALHA)
    assert _fila(linha, rid) == ("falhou", config.TENTATIVAS_MAX)
