#!/usr/bin/env python3
"""Trabalho 2 · Etapa 2 — medição das execuções contra o gabarito humano.

Cinco medidas por execução (§5.4): formato válido, acurácia, tempo total, passos por item, não
resolvidos. Mais: matriz de confusão, chamadas inválidas, uso de cada ferramenta e o baseline
"responder sempre o rótulo mais frequente" (para ler a acurácia contra ele, não contra zero).

Uso:  python3 medir.py exec1-pobre exec2-boa [exec3-…]
Saída: execucoes/<rodada>/metricas.json e execucoes/MEDICOES.md
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ROTULOS = ("sim", "nao", "indeterminado")


def _jsonl(p: Path) -> list[dict]:
    with p.open(encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def medir(rodada: str, gab: dict[str, str]) -> dict:
    pasta = AQUI / "execucoes" / rodada
    saida = {s["id"]: s for s in _jsonl(pasta / "saida.jsonl")}
    meta = json.loads((pasta / "meta.json").read_text(encoding="utf-8"))
    ids = [i for i in gab if i in saida]
    matriz = {g: Counter() for g in ROTULOS}
    acertos, erros = 0, []
    uso = Counter()
    for i in ids:
        s = saida[i]
        previsto = s["mesma_especie"] if s["resolvido"] else "nao_resolvido"
        matriz[gab[i]][previsto] += 1
        if previsto == gab[i]:
            acertos += 1
        else:
            erros.append({"id": i, "texto": s["texto"], "gabarito": gab[i], "modelo": previsto,
                          "confianca": s["confianca"], "justificativa": s["justificativa"]})
        for f in {c["ferramenta"] for c in s["chamadas"]}:
            uso[f] += 1
    n = len(ids)
    return {
        "rodada": rodada, "spec": meta["spec"], "modelo": meta["modelo"], "digest_modelo": meta["digest_modelo"],
        "n_itens": n,
        "formato_valido": sum(1 for i in ids if saida[i]["formato_valido"]),
        "acuracia": round(acertos / n, 4) if n else None, "acertos": acertos,
        "tempo_total_s": meta.get("tempo_total_s"),
        "passos_por_item": round(sum(saida[i]["passos"] for i in ids) / n, 2) if n else None,
        "nao_resolvidos": sum(1 for i in ids if not saida[i]["resolvido"]),
        "chamadas_invalidas": sum(saida[i]["chamadas_invalidas"] for i in ids),
        "itens_que_usaram": dict(sorted(uso.items())),
        "confianca_declarada": dict(Counter(saida[i]["confianca"] for i in ids)),
        "matriz": {g: dict(matriz[g]) for g in ROTULOS},
        "erros": erros,
    }


def tabela(ms: list[dict], gab: dict[str, str]) -> str:
    freq = Counter(gab.values())
    maj, n_maj = freq.most_common(1)[0]
    lin = ["# Medições (gerado por `medir.py`)", "",
           f"Gabarito: {len(gab)} pares rotulados à mão · distribuição {dict(freq)}.",
           f"Baseline sem modelo: responder sempre `{maj}` acerta {n_maj}/{len(gab)} = {n_maj / len(gab):.1%}.", "",
           "| Medida | " + " | ".join(m["rodada"] for m in ms) + " |", "|---|" + "---|" * len(ms)]

    def row(nome, f):
        lin.append(f"| {nome} | " + " | ".join(f(m) for m in ms) + " |")

    row("Modelo", lambda m: f"`{m['modelo']}`")
    row("Especificação", lambda m: m["spec"])
    row("Formato válido", lambda m: f"{m['formato_valido']}/{m['n_itens']}")
    row("Acurácia", lambda m: f"{m['acertos']}/{m['n_itens']} = {m['acuracia']:.1%}")
    row("Tempo total", lambda m: f"{m['tempo_total_s'] / 60:.1f} min")
    row("Passos por item", lambda m: f"{m['passos_por_item']}")
    row("Não resolvidos", lambda m: str(m["nao_resolvidos"]))
    row("Chamadas inválidas", lambda m: str(m["chamadas_invalidas"]))
    row("Itens que chamaram consultar_gbif", lambda m: str(m["itens_que_usaram"].get("consultar_gbif", 0)))
    row("Itens que chamaram buscar_semelhante", lambda m: str(m["itens_que_usaram"].get("buscar_semelhante", 0)))
    row("Confiança declarada", lambda m: ", ".join(f"{k}: {v}" for k, v in sorted(m["confianca_declarada"].items(), key=str)))
    for m in ms:
        lin += ["", f"## Matriz de confusão · {m['rodada']} (linhas = gabarito, colunas = modelo)", "",
                "| gabarito \\ modelo | sim | nao | indeterminado | não resolvido |", "|---|---|---|---|---|"]
        for g in ROTULOS:
            c = m["matriz"][g]
            lin.append(f"| **{g}** | {c.get('sim', 0)} | {c.get('nao', 0)} | {c.get('indeterminado', 0)} | {c.get('nao_resolvido', 0)} |")
    return "\n".join(lin) + "\n"


def main() -> None:
    rodadas = sys.argv[1:] or ["exec1-pobre", "exec2-boa"]
    gab = {g["id"]: g["mesma_especie"] for g in _jsonl(AQUI / "gabarito.jsonl")}
    ms = []
    for r in rodadas:
        m = medir(r, gab)
        (AQUI / "execucoes" / r / "metricas.json").write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        ms.append(m)
    texto = tabela(ms, gab)
    (AQUI / "execucoes" / "MEDICOES.md").write_text(texto, encoding="utf-8")
    print(texto)


if __name__ == "__main__":
    main()
