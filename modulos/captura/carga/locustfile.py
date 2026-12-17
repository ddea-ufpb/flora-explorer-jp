"""Carga de envio de fotos (QUESTIONARIO 3.6 e 8.2).

Só contra o stack de medição (infra/medicao/medir.py captura): cada foto vira uma chamada ao
identificador, e num stack com o Pl@ntNet real isso gastaria a cota do dia.

As fotos são JPEG sintéticos de 2048 × 1536, o lado maior que a PWA envia, com textura para o
arquivo ter tamanho de foto de verdade. Cada usuário envia uma a cada 5 a 15 s.
"""

import io
import os
import random
import sys
import uuid
from datetime import UTC, datetime

import gevent
from locust import HttpUser, between, events, task
from PIL import Image, ImageFilter

LADOS = (2048, 1536)
LON, LAT = (-34.87, -34.84), (-7.17, -7.12)  # retângulo inteiro dentro de João Pessoa
AQUECIMENTO_S = int(os.environ.get("AQUECIMENTO_S", "60"))


if os.environ.get("MEDICAO_ISOLADA") != "1":
    sys.exit("RECUSADO: rode por infra/medicao/medir.py, que usa um stack sem o Pl@ntNet real")


def foto_sintetica(semente: int) -> bytes:
    """Verdes em manchas, com granulação: perto de 1 MB."""
    sorteio = random.Random(semente)
    manchas = Image.new("RGB", (64, 48))
    manchas.putdata(
        [
            (sorteio.randrange(20, 120), sorteio.randrange(70, 220), sorteio.randrange(10, 90))
            for _ in range(64 * 48)
        ]
    )
    base = manchas.resize(LADOS, Image.Resampling.BICUBIC)
    grao = Image.effect_noise(LADOS, 45).filter(ImageFilter.GaussianBlur(0.8)).convert("RGB")
    saida = io.BytesIO()
    Image.blend(base, grao, 0.35).save(saida, "JPEG", quality=85)
    return saida.getvalue()


def campos() -> dict[str, str]:
    return {
        "client_uuid": str(uuid.uuid4()),
        "latitude": f"{random.uniform(*LAT):.6f}",
        "longitude": f"{random.uniform(*LON):.6f}",
        "precisao_m": "10",
        "capturado_em": datetime.now(UTC).isoformat(),
    }


FOTOS = [foto_sintetica(i) for i in range(8)]


@events.test_start.add_listener
def _descartar_aquecimento(environment, **_) -> None:
    print(f"fotos de {min(map(len, FOTOS)) // 1024} a {max(map(len, FOTOS)) // 1024} KB")

    def descartar() -> None:
        gevent.sleep(AQUECIMENTO_S)
        environment.runner.stats.reset_all()
        print(f"--- {AQUECIMENTO_S} s de aquecimento descartados")

    gevent.spawn(descartar)


class Explorador(HttpUser):
    wait_time = between(5, 15)

    def on_start(self) -> None:
        token = self.client.post("/sessao").json()["token"]
        self.client.headers["Authorization"] = f"Bearer {token}"

    @task
    def enviar(self) -> None:
        foto = ("foto.jpg", random.choice(FOTOS), "image/jpeg")
        with self.client.post(
            "/registros", data=campos(), files={"foto": foto}, catch_response=True
        ) as r:
            if r.status_code != 202:
                r.failure(f"esperava 202, veio {r.status_code}")
