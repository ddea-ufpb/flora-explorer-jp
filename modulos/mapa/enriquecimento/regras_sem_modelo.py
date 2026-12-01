#!/usr/bin/env python3
"""Trabalho 2 · análise posterior às execuções — as regras de desempate aplicadas por código, sem modelo.

Pergunta: quanto um agente que seguisse especificacoes/regras_desempate.md à risca acertaria, usando
exatamente as mesmas ferramentas (catálogo REFLORA da PB e opinião do GBIF) que o modelo recebeu?
Separa o que é limite da informação disponível do que é falta de aderência do modelo ao procedimento.

As regras são as de regras_desempate.md, na mesma ordem. Nada aqui foi ajustado ao gabarito: o script só
mede depois. Uso:  python3 regras_sem_modelo.py
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from enriquecedor import Referencia, binomio_de

AQUI = Path(__file__).resolve().parent


def _jsonl(p: Path) -> list[dict]:
    with p.open(encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def decidir(a: str, b: str, ref: Referencia) -> tuple[str, str]:
    if a.split()[:2] == b.split()[:2]:
        return "sim", "R1 variedade/subespécie da mesma espécie"
    ca, cb = ref.consultar_catalogo(a), ref.consultar_catalogo(b)
    if ca["no_catalogo_pb"] and cb["no_catalogo_pb"]:
        if ca["fonte_reflora_id"] == cb["fonte_reflora_id"]:
            return "sim", "R2 REFLORA liga"
        return "nao", "R3 REFLORA separa"
    for x, cy in ((a, cb), (b, ca)):
        if cy["no_catalogo_pb"] and any(binomio_de(s) == binomio_de(x) for s in cy["sinonimos"]):
            return "sim", "R4 sinônimo do nome presente no catálogo"
    ga, gb = ref.consultar_gbif(a), ref.consultar_gbif(b)
    if "erro" in ga or "erro" in gb:
        return "indeterminado", "R8 nenhuma fonte decide"
    if ga["especie_aceita_gbif"] == gb["especie_aceita_gbif"]:
        return "sim", "R5/R6 só o GBIF liga"
    return "nao", "R7 só o GBIF separa"


def main() -> None:
    ref = Referencia(None)
    itens = {it["id"]: it for it in _jsonl(AQUI / "itens.jsonl")}
    gab = _jsonl(AQUI / "gabarito.jsonl")
    acertos, por_regra, erros = 0, Counter(), []
    for g in gab:
        c = itens[g["id"]]["campos"]
        pred, regra = decidir(c["a"]["binomio"], c["b"]["binomio"], ref)
        ok = pred == g["mesma_especie"]
        acertos += ok
        por_regra[(regra, ok)] += 1
        if not ok:
            erros.append(f"| `{g['id']}` | {g['texto']} | {g['mesma_especie']} | {pred} | {regra} |")
    linhas = ["# Regras de desempate aplicadas por código, sem modelo (gerado por `regras_sem_modelo.py`)", "",
              f"Acurácia no gabarito: **{acertos}/{len(gab)} = {acertos / len(gab):.1%}**.", "",
              "| Regra que decidiu | acertos | erros |", "|---|---|---|"]
    for r in sorted({r for r, _ in por_regra}):
        linhas.append(f"| {r} | {por_regra[(r, True)]} | {por_regra[(r, False)]} |")
    linhas += ["", "| Par | Nomes | Gabarito | Regra | Regra que decidiu |", "|---|---|---|---|---|", *erros]
    (AQUI / "execucoes" / "REGRAS_SEM_MODELO.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print("\n".join(linhas))


if __name__ == "__main__":
    main()
