#!/usr/bin/env python3
"""Trabalho 2 · Etapa 2 — sorteia os 40 itens do gabarito entre os pares que vão para o modelo.

Seed fixa: rodar de novo sorteia os mesmos itens. Grava gabarito_sorteio.jsonl (sem rótulos);
os rótulos são escritos por uma pessoa com rotular.py, que gera gabarito.jsonl.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

AQUI = Path(__file__).resolve().parent
SEED = 20261201
N = 40


def main() -> None:
    itens = [json.loads(l) for l in (AQUI / "itens.jsonl").open(encoding="utf-8") if l.strip()]
    candidatos = sorted((it for it in itens if it["metodo"] == "modelo"), key=lambda it: it["id"])
    sorteio = sorted(random.Random(SEED).sample(candidatos, N), key=lambda it: it["id"])
    with (AQUI / "gabarito_sorteio.jsonl").open("w", encoding="utf-8", newline="\n") as f:
        for it in sorteio:
            f.write(json.dumps({"id": it["id"], "texto": it["texto"]}, ensure_ascii=False) + "\n")
    print(f"{N} sorteados de {len(candidatos)} pares do modelo (seed {SEED})")


if __name__ == "__main__":
    main()
