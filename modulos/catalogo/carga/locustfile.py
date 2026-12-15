"""Carga de leitura do catálogo (QUESTIONARIO 8.2; QUESTIONARIO-FASE3 5.1).

Precisa do Compose de pé e da carga conhecida (infra/demo/carga.py --volume baseline --rodada N):
  RODADA=N uv run --all-packages --group carga locust \\
    -f modulos/catalogo/carga/locustfile.py --headless -u 20 -r 20 --run-time 6m --host http://127.0.0.1:8003
"""

import os
import random
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import gevent
import jwt
from locust import HttpUser, between, events, task

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "infra" / "demo"))
import carga  # noqa: E402

RODADA = int(os.environ.get("RODADA", "1"))
SEGREDO = carga.ler_env()["SESSAO_SEGREDO"]

# Aquecimento: descarta as estatísticas do começo. Rode com --run-time 6m para medir 5 min.
AQUECIMENTO_S = int(os.environ.get("AQUECIMENTO_S", "60"))


@events.test_start.add_listener
def _descartar_aquecimento(environment, **_) -> None:
    def descartar() -> None:
        gevent.sleep(AQUECIMENTO_S)
        environment.runner.stats.reset_all()
        print(f"--- {AQUECIMENTO_S} s de aquecimento descartados")

    gevent.spawn(descartar)


class Explorador(HttpUser):
    """Um autor da carga sintética navegando pelas telas 5 e 6."""

    wait_time = between(0.5, 1.5)

    def on_start(self) -> None:
        agora = datetime.now(UTC)
        numero = random.randrange(carga.VOLUMES["baseline"].autores)
        autor = carga.autor_id("baseline", RODADA, numero)
        claims = {
            "sub": str(autor),
            "papel": "explorador",
            "iat": agora,
            "exp": agora + timedelta(hours=1),
        }
        token = jwt.encode(claims, SEGREDO, algorithm="HS256")
        self.client.headers["Authorization"] = f"Bearer {token}"
        self.especies = [
            e["especie_id"] for e in self.client.get("/catalogo/meu").json()["especies"]
        ]

    @task(4)
    def meu(self) -> None:
        self.client.get("/catalogo/meu")

    @task(2)
    def coletivo(self) -> None:
        self.client.get("/catalogo/coletivo")

    @task(3)
    def detalhe(self) -> None:
        especie = random.choice(self.especies or [1613])
        self.client.get(f"/catalogo/especies/{especie}", name="/catalogo/especies/{id}")
