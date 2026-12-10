"""Workers da identificação: identificação (componente concorrente, QUESTIONARIO 4.7) e saída.

Uso: python -m flora_identificacao.trabalhadores --identificacao 4 --saida 1 [--simultaneas 10]

Um laço asyncio com N tarefas de identificação, que dividem um semáforo de `--simultaneas`
chamadas ao provedor (padrão: SIMULTANEAS do ambiente, 10), e M tarefas de saída. Com a fila vazia,
cada uma dorme `--pausa` segundos. SIGTERM ou SIGINT param todas depois da tarefa em curso.
"""

import argparse
import asyncio
import logging
import signal
import sys

import httpx

from . import banco, config, identificar, provedor, saida

log = logging.getLogger("flora_identificacao.trabalhadores")


async def _laco(nome: str, passo, parar: asyncio.Event, pausa: float, contagem: dict) -> None:
    feitos = 0
    while not parar.is_set():
        try:
            trabalhou = await passo()
        except Exception:
            log.exception("%s: erro inesperado", nome)
            trabalhou = False
        if trabalhou:
            feitos += 1
            continue
        try:
            await asyncio.wait_for(parar.wait(), timeout=pausa)
        except TimeoutError:
            pass
    contagem[nome] = feitos
    log.info("%s parou depois de %d tarefas", nome, feitos)


async def rodar(
    identificadores: int,
    entregadores: int,
    *,
    simultaneas: int | None = None,
    pausa: float = 1.0,
    parar: asyncio.Event | None = None,
    http: httpx.AsyncClient | None = None,
    identificador: provedor.Identificador | None = None,
    limite_dia: int | None = None,
) -> dict[str, int]:
    """Roda os workers até `parar`; devolve quantas tarefas cada um fez.

    `http`, `identificador` e `limite_dia` existem para os testes injetarem duplos.
    """
    parar = parar or asyncio.Event()
    pool = await banco.pool()
    proprio = http is None
    http = http or saida.cliente_http()
    contagem: dict[str, int] = {}
    try:
        semaforo = asyncio.Semaphore(simultaneas or config.simultaneas())
        if identificadores:
            identificador = identificador or provedor.adaptador(http)
        tarefas = []
        for i in range(identificadores):

            def passo():
                return identificar.processar_um(
                    pool, http, identificador, semaforo, limite_dia=limite_dia
                )

            nome = f"identificacao-{i + 1}"
            tarefas.append(asyncio.create_task(_laco(nome, passo, parar, pausa, contagem)))
        for i in range(entregadores):
            nome = f"saida-{i + 1}"
            tarefas.append(
                asyncio.create_task(
                    _laco(nome, lambda: saida.entregar_um(pool, http), parar, pausa, contagem)
                )
            )
        await asyncio.gather(*tarefas)
    finally:
        if proprio:
            await http.aclose()
    return contagem


async def _principal(opcoes) -> None:
    parar = asyncio.Event()
    laco = asyncio.get_running_loop()
    laco.add_signal_handler(signal.SIGTERM, parar.set)
    laco.add_signal_handler(signal.SIGINT, parar.set)
    log.info(
        "%d de identificação (%d simultâneas no provedor) e %d de saída no ar",
        opcoes.identificacao,
        opcoes.simultaneas or config.simultaneas(),
        opcoes.saida,
    )
    try:
        await rodar(
            opcoes.identificacao,
            opcoes.saida,
            simultaneas=opcoes.simultaneas,
            pausa=opcoes.pausa,
            parar=parar,
        )
    finally:
        await banco.fechar()


def main(argv: list[str] | None = None) -> int:
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--identificacao", type=int, default=4, help="workers de identificação")
    args.add_argument("--saida", type=int, default=1, help="workers de saída")
    args.add_argument(
        "--simultaneas",
        type=int,
        default=None,
        help=f"chamadas simultâneas ao provedor (1–{config.SIMULTANEAS_MAX})",
    )
    args.add_argument("--pausa", type=float, default=1.0, help="espera com a fila vazia (s)")
    opcoes = args.parse_args(argv)
    if opcoes.identificacao < 0 or opcoes.saida < 0 or opcoes.identificacao + opcoes.saida == 0:
        args.error("informe ao menos um worker")
    if opcoes.simultaneas is not None and not 1 <= opcoes.simultaneas <= config.SIMULTANEAS_MAX:
        args.error(f"--simultaneas precisa estar entre 1 e {config.SIMULTANEAS_MAX}")

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    # Reforço: o log de requisições do httpx teria a api-key do Pl@ntNet na URL.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    asyncio.run(_principal(opcoes))
    return 0


if __name__ == "__main__":
    sys.exit(main())
