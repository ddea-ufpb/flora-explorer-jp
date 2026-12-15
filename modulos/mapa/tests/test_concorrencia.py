"""Componente concorrente do mapa (QUESTIONARIO 6.4): recálculo durante leituras e eventos."""

import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor

import pytest

from flora_mapa import banco, config, recalculo, trabalhadores


def esperar(condicao, prazo_s: float = 30):
    fim = time.monotonic() + prazo_s
    while time.monotonic() < fim:
        if valor := condicao():
            return valor
        time.sleep(0.05)
    raise AssertionError("não aconteceu no prazo")


@pytest.fixture
def workers(mapa):
    w = trabalhadores.Trabalhadores(6, pausa=0.02, intervalo=60, juntar=0.05, copiar_especies=False)
    w.iniciar()
    yield w
    w.pedir_parada()
    w.esperar()


def test_leituras_durante_eventos_e_recalculos_nunca_veem_estado_parcial(mapa, workers) -> None:
    """Em toda leitura, a soma das espécies bate com o total da célula."""
    celula = mapa.celula()
    autores = [uuid.uuid4() for _ in range(5)]
    especies = [1613, 414, None]
    parar = threading.Event()
    leituras: list[int] = []

    def ler() -> None:
        while not parar.is_set():
            vista = mapa.ver(celula)
            if vista:
                soma = sum(e["registros"] for e in vista["lista"]) + vista["sem_especie"]
                assert soma == vista["registros"]
                leituras.append(vista["registros"])

    with ThreadPoolExecutor(12) as executor:
        leitores = [executor.submit(ler) for _ in range(4)]
        try:
            envios = [
                executor.submit(mapa.e1, celula, autores[i % 5], especies[i % 3]) for i in range(90)
            ]
            registros = [e.result() for e in envios]
            esperar(lambda: (v := mapa.ver(celula)) and v["registros"] == 90)
            for registro in registros[:30]:
                mapa.e3(registro)
            esperar(lambda: (v := mapa.ver(celula)) and v["registros"] == 60)
        finally:
            parar.set()
        for leitor in leitores:
            leitor.result()
    assert len(leituras) > 20
    assert len(set(leituras)) > 1  # houve recálculo enquanto se lia


def test_leitura_nao_espera_o_recalculo(mapa) -> None:
    """Com um recálculo feito e não confirmado, a leitura responde na hora, com o estado antigo."""
    celula = mapa.celula()
    for _ in range(3):
        mapa.e1(celula)
    mapa.aplicar()
    with banco.pool().connection() as conn, conn.transaction():
        conn.execute("DELETE FROM contribuicao WHERE celula_publica = %s", (celula,))
        conn.execute("REFRESH MATERIALIZED VIEW CONCURRENTLY agregado_celula")
        inicio = time.monotonic()
        assert mapa.ver(celula)["registros"] == 3
        assert time.monotonic() - inicio < 2
    assert mapa.ver(celula) is None


def test_um_recalculo_por_vez_entre_processos(mapa) -> None:
    with banco.pool().connection() as outro, outro.transaction():
        outro.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (recalculo._TRAVA,))
        assert recalculo.recalcular(banco.pool()) is False
    assert recalculo.recalcular(banco.pool()) is True


def test_atraso_vence_com_o_tempo_sem_evento_novo(mapa) -> None:
    """O recálculo periódico publica um registro que só esperava o atraso."""
    celula = mapa.celula()
    for _ in range(3):
        mapa.e1(celula, horas=24 - 2 / 3600)  # faltam 2 s para publicar
    mapa.aplicar()
    assert mapa.ver(celula) is None
    w = trabalhadores.Trabalhadores(1, intervalo=0.3, juntar=0.05, copiar_especies=False)
    w.iniciar()
    try:
        esperar(lambda: mapa.ver(celula))
    finally:
        w.pedir_parada()
        w.esperar()


@pytest.mark.parametrize("valor", ["-1", "1.5", "x", "99999999"])
def test_atraso_invalido_impede_a_subida(monkeypatch, valor) -> None:
    monkeypatch.setenv("ATRASO_PUBLICACAO_H", valor)
    with pytest.raises(config.ConfiguracaoAusente):
        config.atraso_publicacao_h()
    assert trabalhadores.main(["--eventos", "1"]) == 1
