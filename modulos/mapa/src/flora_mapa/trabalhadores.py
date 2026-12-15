"""Workers do mapa: eventos E1 e E3, recálculo do agregado e cópia das espécies.

Uso: python -m flora_mapa.trabalhadores --eventos 2

N threads aplicam eventos; uma refaz o agregado a cada 60 s (o atraso de publicação vence com o
tempo) ou logo depois de um evento; outra renova a cópia das espécies a cada hora. SIGTERM ou SIGINT
param todas depois do passo em curso.
"""

import argparse
import logging
import signal
import sys
import threading

from . import banco, config, contribuicoes, especies, recalculo

log = logging.getLogger("flora_mapa.trabalhadores")

WORKERS_MAX = 8  # cabe no pool de conexões, com as threads de recálculo e de espécies
INTERVALO_RECALCULO_S = 60
JUNTAR_EVENTOS_S = 1  # eventos seguidos viram um recálculo só
INTERVALO_ESPECIES_S = 3600
ESPERA_FALHA_S = 30


def _eventos(parar: threading.Event, mudou: threading.Event, pausa: float) -> None:
    while not parar.is_set():
        try:
            trabalhou = contribuicoes.processar_um(banco.pool())
        except Exception:
            log.exception("erro inesperado")
            trabalhou = False
        if trabalhou:
            mudou.set()
        else:
            parar.wait(pausa)


def _recalculo(
    parar: threading.Event, mudou: threading.Event, intervalo: float, juntar: float
) -> None:
    while not parar.is_set():
        # Limpa antes de recalcular: evento aplicado durante o recálculo pede outro.
        mudou.clear()
        try:
            if not recalculo.recalcular(banco.pool()):
                mudou.set()  # outro processo está recalculando, talvez sem ver o último evento
        except Exception as erro:
            log.error("recálculo falhou: %s", type(erro).__name__)
            mudou.set()
        parar.wait(juntar)
        mudou.wait(intervalo)


def _especies(parar: threading.Event) -> None:
    with especies.cliente_http() as http:
        while not parar.is_set():
            try:
                especies.copiar(banco.pool(), http)
                espera = INTERVALO_ESPECIES_S
            except Exception as erro:
                log.warning("cópia das espécies falhou: %s", type(erro).__name__)
                espera = ESPERA_FALHA_S
            parar.wait(espera)


class Trabalhadores:
    def __init__(
        self,
        eventos: int,
        *,
        pausa: float = 0.5,
        intervalo: float = INTERVALO_RECALCULO_S,
        juntar: float = JUNTAR_EVENTOS_S,
        copiar_especies: bool = True,
    ):
        self.parar = threading.Event()
        self.mudou = threading.Event()
        alvos = [
            (f"eventos-{i + 1}", _eventos, (self.parar, self.mudou, pausa)) for i in range(eventos)
        ]
        alvos.append(("recalculo", _recalculo, (self.parar, self.mudou, intervalo, juntar)))
        if copiar_especies:
            alvos.append(("especies", _especies, (self.parar,)))
        self.threads = [
            threading.Thread(target=alvo, args=args, name=nome, daemon=True)
            for nome, alvo, args in alvos
        ]

    def iniciar(self) -> None:
        for t in self.threads:
            t.start()

    def pedir_parada(self) -> None:
        self.parar.set()
        self.mudou.set()  # acorda o recálculo

    def esperar(self) -> None:
        while any(t.is_alive() for t in self.threads):
            # O recálculo pode ter limpado o aviso logo antes de ver a parada.
            if self.parar.is_set():
                self.mudou.set()
            for t in self.threads:
                t.join(timeout=0.2)


def main(argv: list[str] | None = None) -> int:
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--eventos", type=int, default=2, help=f"workers (1–{WORKERS_MAX})")
    args.add_argument("--pausa", type=float, default=0.5, help="espera com a fila vazia (s)")
    opcoes = args.parse_args(argv)
    if not 1 <= opcoes.eventos <= WORKERS_MAX:
        args.error(f"--eventos precisa estar entre 1 e {WORKERS_MAX}")

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(threadName)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    try:
        atraso = config.atraso_publicacao_h()  # inválido impede a subida
    except config.ConfiguracaoAusente as erro:
        log.error("%s", erro)
        return 1
    trabalhadores = Trabalhadores(opcoes.eventos, pausa=opcoes.pausa)
    signal.signal(signal.SIGTERM, lambda *_: trabalhadores.pedir_parada())
    signal.signal(signal.SIGINT, lambda *_: trabalhadores.pedir_parada())
    trabalhadores.iniciar()
    log.info("%d workers de eventos no ar; atraso de publicação de %d h", opcoes.eventos, atraso)
    trabalhadores.esperar()
    banco.fechar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
