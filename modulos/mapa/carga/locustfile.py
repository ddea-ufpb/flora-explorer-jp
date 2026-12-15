"""Carga de leitura do mapa (QUESTIONARIO 6.4 e 8.2; QUESTIONARIO-FASE3 5.1). Sem tiles.

Precisa do Compose de pé e da carga conhecida (infra/demo/carga.py --volume baseline --rodada N):
  uv run --all-packages --group carga locust \\
    -f modulos/mapa/carga/locustfile.py --headless -u 20 -r 20 --run-time 6m --host http://127.0.0.1:8004

Com COM_EVENTOS=1 (e DEMO_CARGA_SINTETICA=1), mais um usuário publica 5 E1 sintéticos por segundo,
e o agregado é recalculado sem parar durante a medição. No fim, ele apaga o que publicou. Use -u 21.
"""

import os
import random
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path

import gevent
from locust import HttpUser, between, constant_throughput, events, task

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "infra" / "demo"))
import carga  # noqa: E402

COM_EVENTOS = os.environ.get("COM_EVENTOS") == "1"
LON, LAT = (-34.97, -34.80), (-7.24, -7.06)  # João Pessoa

# Aquecimento: descarta as estatísticas do começo. Rode com --run-time 6m para medir 5 min.
AQUECIMENTO_S = int(os.environ.get("AQUECIMENTO_S", "60"))


@events.test_start.add_listener
def _descartar_aquecimento(environment, **_) -> None:
    def descartar() -> None:
        gevent.sleep(AQUECIMENTO_S)
        environment.runner.stats.reset_all()
        print(f"--- {AQUECIMENTO_S} s de aquecimento descartados")

    gevent.spawn(descartar)


class Visitante(HttpUser):
    """Alguém navegando pela tela 7: a cidade inteira, uma área e a camada do GBIF."""

    wait_time = between(0.5, 1.5)

    @task(3)
    def cidade(self) -> None:
        self.client.get("/mapa/celulas", name="/mapa/celulas")

    @task(5)
    def area(self) -> None:
        lon, lat = random.uniform(*LON), random.uniform(*LAT)
        bbox = f"{lon:.5f},{lat:.5f},{lon + 0.03:.5f},{lat + 0.03:.5f}"
        self.client.get("/mapa/celulas", params={"bbox": bbox}, name="/mapa/celulas?bbox")

    @task(1)
    def referencia(self) -> None:
        self.client.get("/mapa/referencia", name="/mapa/referencia")


if COM_EVENTOS:
    ENV = carga.ler_env()
    carga.exigir_permissao(ENV)

    class Publicador(HttpUser):
        fixed_count = 1
        wait_time = constant_throughput(5)

        def on_start(self) -> None:
            self.client.headers["Authorization"] = f"Bearer {ENV['INTERNO_TOKEN']}"
            self.celulas = [f["id"] for f in self.client.get("/mapa/celulas").json()["features"]]
            self.enviados: list[tuple[uuid.UUID, str]] = []

        @task
        def publicar(self) -> None:
            registro, autor = uuid.uuid4(), str(uuid.uuid4())
            dados = {
                "registro_id": str(registro),
                "autor_id": autor,
                "celula_publica": random.choice(self.celulas),
                "capturado_em": carga.CAPTURA_BASE.isoformat(),
                "resultado": "nao_identificado",
                "especie_id": None,
                "limiar": 0.75,
                "sintetico": True,
            }
            self.enviados.append((registro, autor))
            self.client.post(
                "/eventos", json=carga.envelope(carga.E1, registro, datetime.now(UTC), dados)
            )

        def on_stop(self) -> None:
            for registro, autor in self.enviados:
                self.client.post(
                    "/eventos", json=carga.remocao(registro, autor), name="/eventos (remoção)"
                )
