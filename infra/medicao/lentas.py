"""Plugin do Locust: imprime a hora de cada resposta acima de LENTA_MS (padrão 1000)."""

import os
from datetime import UTC, datetime

from locust import events

LENTA_MS = float(os.environ.get("LENTA_MS", "1000"))


@events.request.add_listener
def _lenta(name, response_time, **_) -> None:
    if response_time >= LENTA_MS:
        print(f"LENTA {datetime.now(UTC).isoformat()} {response_time:.0f} ms {name}")
