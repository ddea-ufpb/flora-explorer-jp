"""Componente concorrente (QUESTIONARIO 5.5; QUESTIONARIO-FASE3 2.6)."""

import random
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

from flora_catalogo import banco, contribuicoes, trabalhadores

AGORA = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)


def esvaziar(catalogo, workers: int, prazo_s: float = 60) -> None:
    """Roda os workers de verdade até os eventos deste teste saírem da fila."""
    parar, threads = trabalhadores.iniciar(workers, pausa=0.02)
    ids = [uuid.UUID(e) for e in catalogo.eventos]
    fim = time.monotonic() + prazo_s
    try:
        while time.monotonic() < fim:
            faltam = catalogo.consulta(
                "SELECT count(*) FROM evento WHERE evento_id = ANY(%s)"
                " AND estado IN ('pendente', 'em_andamento')",
                ids,
            )[0][0]
            if not faltam:
                return
            time.sleep(0.05)
        raise AssertionError(f"{faltam} eventos ainda na fila")
    finally:
        parar.set()
        for t in threads:
            t.join(timeout=10)


def sem_falha_nem_nova_tentativa(catalogo) -> None:
    """Deadlock apareceria como tentativa gasta."""
    ids = [uuid.UUID(e) for e in catalogo.eventos]
    assert catalogo.consulta(
        "SELECT DISTINCT estado, tentativas FROM evento WHERE evento_id = ANY(%s)", ids
    ) == [("concluido", 0)]


def test_50_e1_simultaneos_uma_primeira_descoberta(catalogo) -> None:
    autor = uuid.uuid4()
    registros = [uuid.uuid4() for _ in range(50)]
    momentos = [AGORA + timedelta(minutes=i) for i in range(50)]
    random.shuffle(momentos)
    with ThreadPoolExecutor(10) as executor:
        respostas = list(
            executor.map(
                lambda par: catalogo.e1(par[0], autor, capturado_em=par[1]),
                zip(registros, momentos, strict=True),
            )
        )
    assert {r.status_code for r in respostas} == {202}
    esvaziar(catalogo, workers=8)

    sem_falha_nem_nova_tentativa(catalogo)
    assert catalogo.consulta("SELECT count(*) FROM contribuicao WHERE autor_id = %s", autor) == [
        (50,)
    ]
    assert catalogo.consulta(
        "SELECT registro_id, descoberta_em FROM descoberta_pessoal WHERE autor_id = %s", autor
    ) == [(registros[momentos.index(AGORA)], AGORA)]


def test_repetidos_reidentificados_e_e3_misturados(catalogo) -> None:
    """40 registros: todos com E1 repetido, 20 reidentificados, 15 apagados, em ordem aleatória."""
    autor = uuid.uuid4()
    registros = [uuid.uuid4() for _ in range(40)]
    envios = []
    for i, registro in enumerate(registros):
        capturado = AGORA + timedelta(minutes=i)
        comum = {"capturado_em": capturado, "ocorrido_em": AGORA, "evento_id": uuid.uuid4()}
        envios += [(catalogo.e1, (registro, autor, 1613), comum)] * 2
        if i % 2:
            novo = {"capturado_em": capturado, "ocorrido_em": AGORA + timedelta(hours=1)}
            envios.append((catalogo.e1, (registro, autor, 414), novo))
        if i < 15:
            envios.append((catalogo.e3, (registro, autor), {}))
    random.shuffle(envios)
    with ThreadPoolExecutor(10) as executor:
        respostas = list(executor.map(lambda e: e[0](*e[1], **e[2]), envios))
    assert {r.status_code for r in respostas} == {200, 202}
    esvaziar(catalogo, workers=8)

    sem_falha_nem_nova_tentativa(catalogo)
    corpo = catalogo.meu(autor)
    # Sobram os registros 15 a 39: 13 ímpares (414) e 12 pares (1613).
    assert {e["especie_id"]: e["registros"] for e in corpo["especies"]} == {414: 13, 1613: 12}
    primeiros = {e["especie_id"]: e["primeiro_registro_id"] for e in corpo["especies"]}
    assert primeiros == {414: str(registros[15]), 1613: str(registros[16])}


def test_evento_de_worker_morto_volta_quando_o_prazo_vence(catalogo) -> None:
    autor = uuid.uuid4()
    catalogo.e1(uuid.uuid4(), autor)
    evento = uuid.UUID(catalogo.eventos[0])
    # Um worker pega o evento e morre antes de aplicar; o prazo dele vence.
    morto = contribuicoes._pegar(banco.pool())
    assert morto.id == evento
    catalogo.processar()
    assert catalogo.estado(evento) == "em_andamento"
    catalogo.consulta(
        "UPDATE evento SET disponivel_em = now() - interval '1 second' WHERE evento_id = %s"
        " RETURNING 1",
        evento,
    )
    catalogo.processar()
    assert catalogo.estado(evento) == "concluido"
    # O worker atrasado acorda: não é mais dono do evento e não aplica de novo.
    assert contribuicoes._aplicar(banco.pool(), morto) == "perdido"
    assert catalogo.meu(autor)["especies"][0]["registros"] == 1


def test_erro_passageiro_nunca_descarta_a_remocao(catalogo, monkeypatch) -> None:
    autor, registro = uuid.uuid4(), uuid.uuid4()
    catalogo.e1(registro, autor)
    catalogo.processar()
    catalogo.e3(registro, autor)
    evento = uuid.UUID(catalogo.eventos[-1])

    def quebra(*_):
        raise RuntimeError("passageiro")

    with monkeypatch.context() as m:
        m.setattr(contribuicoes, "_aplicar_e3", quebra)
        for _ in range(12):
            catalogo.processar()
            assert catalogo.estado(evento) == "pendente"
            catalogo.consulta(
                "UPDATE evento SET disponivel_em = now() WHERE evento_id = %s RETURNING 1", evento
            )
    catalogo.processar()
    assert catalogo.estado(evento) == "concluido"
    assert catalogo.meu(autor)["especies"] == []


def test_e1_que_falha_depois_do_e3_nao_guarda_dados(catalogo, monkeypatch) -> None:
    """O E3 é aplicado entre o erro do E1 e a marca de `falhou`."""
    autor, registro = uuid.uuid4(), uuid.uuid4()
    catalogo.e1(registro, autor, 2_000_000_000)  # espécie fora do catálogo
    e1 = catalogo.eventos[0]
    falhar = contribuicoes._falhar

    def e3_no_meio(pool, evento, erro):
        catalogo.e3(registro, autor)
        assert contribuicoes.processar_um(pool)
        falhar(pool, evento, erro)

    monkeypatch.setattr(contribuicoes, "_falhar", e3_no_meio)
    catalogo.processar()
    assert catalogo.consulta("SELECT estado, dados FROM evento WHERE evento_id = %s", e1) == [
        ("falhou", {})
    ]
