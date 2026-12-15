"""Workers do catálogo: aplicam os eventos E1 e E3 da fila (componente concorrente, 5.5).

Uso: python -m flora_catalogo.trabalhadores --eventos 2

Cada worker é uma thread em laço; com a fila vazia, dorme `--pausa` segundos. SIGTERM ou SIGINT
param todos depois do evento em curso.
"""

import argparse
import logging
import signal
import sys
import threading

from . import banco, contribuicoes

log = logging.getLogger("flora_catalogo.trabalhadores")

WORKERS_MAX = 10  # tamanho do pool de conexões


def _laco(parar: threading.Event, pausa: float) -> None:
    feitos = 0
    while not parar.is_set():
        try:
            trabalhou = contribuicoes.processar_um(banco.pool())
        except Exception:
            log.exception("erro inesperado")
            trabalhou = False
        if trabalhou:
            feitos += 1
        else:
            parar.wait(pausa)
    log.info("parou depois de %d eventos", feitos)


def iniciar(quantos: int, pausa: float = 0.5) -> tuple[threading.Event, list[threading.Thread]]:
    """Sobe as threads e devolve (evento de parada, threads)."""
    parar = threading.Event()
    threads = [
        threading.Thread(target=_laco, args=(parar, pausa), name=f"eventos-{i + 1}", daemon=True)
        for i in range(quantos)
    ]
    for t in threads:
        t.start()
    return parar, threads


def main(argv: list[str] | None = None) -> int:
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--eventos", type=int, default=2, help=f"workers (1–{WORKERS_MAX})")
    args.add_argument("--pausa", type=float, default=0.5, help="espera com a fila vazia (s)")
    opcoes = args.parse_args(argv)
    if not 1 <= opcoes.eventos <= WORKERS_MAX:
        args.error(f"--eventos precisa estar entre 1 e {WORKERS_MAX}")

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(threadName)s %(message)s")
    parar, threads = iniciar(opcoes.eventos, opcoes.pausa)
    signal.signal(signal.SIGTERM, lambda *_: parar.set())
    signal.signal(signal.SIGINT, lambda *_: parar.set())
    log.info("%d workers de eventos no ar", opcoes.eventos)
    while any(t.is_alive() for t in threads):
        for t in threads:
            t.join(timeout=0.5)
    banco.fechar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
