#!/usr/bin/env python3
"""Trabalho 2 · Etapa 2 — junta regra + modelo em dados.jsonl (um par por linha, nenhum some).

  metodo "regra"   → decidido em pares.py pelo catálogo REFLORA da PB (confianca "alta")
  metodo "modelo"  → saída da rodada de produção (spec boa); não resolvido entra com campo vazio e motivo

Uso:  python3 gerar_dados.py [--rodada producao-boa]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

AQUI = Path(__file__).resolve().parent


def _jsonl(p: Path) -> list[dict]:
    with p.open(encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rodada", default="producao-boa")
    cfg = ap.parse_args()
    itens = _jsonl(AQUI / "itens.jsonl")
    pasta = AQUI / "execucoes" / cfg.rodada
    saida = {s["id"]: s for s in _jsonl(pasta / "saida.jsonl")}
    meta = json.loads((pasta / "meta.json").read_text(encoding="utf-8"))
    linhas = []
    for it in itens:
        a, b = it["campos"]["a"], it["campos"]["b"]
        base = {"id": it["id"], "binomio_a": a["binomio"], "binomio_b": b["binomio"], "familia_a": a["familia"],
                "familia_b": b["familia"], "ocorrencias_a": a["n_ocorrencias"], "ocorrencias_b": b["n_ocorrencias"],
                "criterios_par": it["campos"]["criterios"], "metodo": it["metodo"]}
        if it["metodo"] == "regra":
            base.update(mesma_especie=it["mesma_especie_regra"], confianca="alta",
                        justificativa="os dois nomes estão no catálogo REFLORA da PB (aceito ou sinônimo)",
                        motivo_nao_resolvido=None, modelo=None)
        else:
            s = saida.get(it["id"])
            if s is None:
                base.update(mesma_especie=None, confianca=None, justificativa=None,
                            motivo_nao_resolvido=f"par não processado na rodada {cfg.rodada}", modelo=meta["modelo"])
            else:
                base.update(mesma_especie=s["mesma_especie"], confianca=s["confianca"], justificativa=s["justificativa"],
                            motivo_nao_resolvido=s["motivo_nao_resolvido"], modelo=meta["modelo"])
        linhas.append(base)
    with (AQUI / "dados.jsonl").open("w", encoding="utf-8", newline="\n") as f:
        for l in linhas:
            f.write(json.dumps(l, ensure_ascii=False, sort_keys=True) + "\n")
    vazios = sum(1 for l in linhas if l["mesma_especie"] is None)
    print(f"dados.jsonl: {len(linhas)} pares · {vazios} sem decisão (com motivo)")


if __name__ == "__main__":
    main()
