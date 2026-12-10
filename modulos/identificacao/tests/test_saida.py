"""AC-5: worker de saída entrega E1 com Bearer e o envelope; falha reagenda."""

import os

from apoio import adiantar, nova_tarefa, sql
from duplos import TOKEN_TESTE


def test_saida_entrega_e1_aos_tres_destinos(processar, entregar, duplos) -> None:
    t = nova_tarefa()
    processar(duplos)
    esperado = sql("SELECT corpo FROM saida LIMIT 1")[0][0]

    assert entregar(duplos) == 3

    assert sorted(host for host, _, _ in duplos.eventos) == [
        "captura.teste",
        "catalogo.teste",
        "mapa.teste",
    ]
    for _, cabecalhos, corpo in duplos.eventos:
        assert cabecalhos["authorization"] == f"Bearer {TOKEN_TESTE}"
        assert corpo == esperado
        assert corpo["dados"]["registro_id"] == str(t["registro_id"])
    assert sql("SELECT estado, count(*) FROM saida GROUP BY 1") == [("enviado", 3)]


def test_saida_reagenda_quando_o_destino_falha(processar, entregar, duplos) -> None:
    nova_tarefa()
    processar(duplos)
    duplos.respostas_eventos["catalogo.teste"].append(500)

    entregar(duplos)

    linhas = sql("SELECT destino, estado, tentativas, ultimo_erro FROM saida ORDER BY destino")
    assert [(d, e, n) for d, e, n, _ in linhas] == [
        ("captura", "enviado", 0),
        ("catalogo", "pendente", 1),
        ("mapa", "enviado", 0),
    ]
    assert "HTTP 500" in linhas[1][3]

    sql("UPDATE saida SET disponivel_em = now() WHERE estado = 'pendente'")
    adiantar()
    assert entregar(duplos) == 1
    assert sql("SELECT count(*) FROM saida WHERE estado = 'enviado'") == [(3,)]
    assert len([h for h, _, _ in duplos.eventos if h == "catalogo.teste"]) == 2


def test_destino_sem_url_guarda_e1_ate_a_url_existir(
    processar, entregar, duplos, monkeypatch
) -> None:
    nova_tarefa()
    processar(duplos)
    mapa = os.environ["MAPA_URL"]
    monkeypatch.delenv("MAPA_URL")

    entregar(duplos)

    linhas = sql("SELECT destino, estado, ultimo_erro FROM saida ORDER BY destino")
    assert [(d, e) for d, e, _ in linhas] == [
        ("captura", "enviado"),
        ("catalogo", "enviado"),
        ("mapa", "pendente"),
    ]
    assert "MAPA_URL" in linhas[2][2]

    monkeypatch.setenv("MAPA_URL", mapa)
    sql("UPDATE saida SET disponivel_em = now() WHERE estado = 'pendente'")
    assert entregar(duplos) == 1
    assert sql("SELECT count(*) FROM saida WHERE estado = 'enviado'") == [(3,)]
