"""Workers da captura: compressão (componente concorrente, QUESTIONARIO 3.6) e saída (outbox).

Uso: python -m flora_captura.trabalhadores --compressao 4 --saida 2

Cada worker é uma thread em laço; com a fila vazia, dorme `--pausa` segundos. SIGTERM ou SIGINT
param todos depois da tarefa em curso.
"""

import argparse
import logging
import signal
import sys
import threading

from . import armazenamento, banco, compressao, saida

log = logging.getLogger("flora_captura.trabalhadores")


def _laco(nome: str, passo, parar: threading.Event, pausa: float, contagem: dict) -> None:
    feitos = 0
    while not parar.is_set():
        try:
            trabalhou = passo()
        except Exception:
            log.exception("%s: erro inesperado", nome)
            trabalhou = False
        if trabalhou:
            feitos += 1
        else:
            parar.wait(pausa)
    contagem[nome] = feitos
    log.info("%s parou depois de %d tarefas", nome, feitos)


def iniciar(compressores: int, entregadores: int, pausa: float = 1.0):
    """Sobe as threads e devolve (evento de parada, threads, contagem por thread)."""
    pool = banco.pool()
    fotos = armazenamento.padrao()
    parar = threading.Event()
    contagem: dict[str, int] = {}
    threads = []
    for i in range(compressores):
        nome = f"compressao-{i + 1}"
        t = threading.Thread(
            target=_laco,
            args=(nome, lambda: compressao.processar_um(pool, fotos), parar, pausa, contagem),
            name=nome,
            daemon=True,
        )
        threads.append(t)
    for i in range(entregadores):
        nome = f"saida-{i + 1}"
        http = saida.cliente_http()
        t = threading.Thread(
            target=_laco,
            args=(nome, lambda h=http: saida.entregar_um(pool, h, fotos), parar, pausa, contagem),
            name=nome,
            daemon=True,
        )
        threads.append(t)
    for t in threads:
        t.start()
    return parar, threads, contagem


def main(argv: list[str] | None = None) -> int:
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--compressao", type=int, default=2, help="workers de compressão")
    args.add_argument("--saida", type=int, default=1, help="workers de saída")
    args.add_argument("--pausa", type=float, default=1.0, help="espera com a fila vazia (s)")
    opcoes = args.parse_args(argv)
    if opcoes.compressao < 0 or opcoes.saida < 0 or opcoes.compressao + opcoes.saida == 0:
        args.error("informe ao menos um worker")

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(threadName)s %(message)s")
    parar, threads, _ = iniciar(opcoes.compressao, opcoes.saida, opcoes.pausa)
    signal.signal(signal.SIGTERM, lambda *_: parar.set())
    signal.signal(signal.SIGINT, lambda *_: parar.set())
    log.info("%d de compressão e %d de saída no ar", opcoes.compressao, opcoes.saida)
    while any(t.is_alive() for t in threads):
        for t in threads:
            t.join(timeout=0.5)
    banco.fechar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
