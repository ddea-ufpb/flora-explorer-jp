#!/usr/bin/env python3
"""Trabalho 2 · Etapa 2 — itens da Etapa 2: pares de nomes que PODEM ser a mesma espécie.

A pergunta da Etapa 2 é "estas duas ocorrências são da mesma espécie apesar de nomes diferentes?".
Este script é só parser e regra (nenhum modelo):

  1. Lê o corpus da Etapa 1 e agrupa as ocorrências por binômio (campo `binomio`, sem autoria).
  2. Gera pares candidatos entre binômios distintos, por três critérios determinísticos:
       aceito_gbif  o GBIF aponta os dois para o mesmo nome aceito
       epiteto      gêneros diferentes, mesma família, epítetos parecidos (transferência de gênero?)
       grafia       mesmo gênero, epítetos parecidos (variante de grafia ou espécie vizinha?)
  3. REGRA: se os dois binômios estão no catálogo REFLORA da PB (módulo catalogo, nome aceito ou
     sinônimo), o catálogo decide: mesmo `fonte_reflora_id` → sim, diferente → nao. 100% por regra.
  4. O resto vai para o modelo (metodo = "modelo"): pelo menos um nome fora do catálogo da PB.
     Aqui não existe regra que acerte sempre — o GBIF e o REFLORA divergem em sinonímia, e o
     catálogo da PB não cobre todos os nomes coletados em JP.

Saída: itens.jsonl (uma linha por par, id estável `par-NNNN` pela ordem alfabética do par).
"""
from __future__ import annotations

import difflib
import itertools
import json
from collections import defaultdict
from pathlib import Path

AQUI = Path(__file__).resolve().parent
CORPUS = AQUI.parent / "coleta" / "corpus.jsonl"
CATALOGO = AQUI.parent.parent / "catalogo" / "coleta" / "especies_pb.jsonl"
LIMIAR_EPITETO = 0.8


def _jsonl(p: Path) -> list[dict]:
    with p.open(encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def binomio_de(nome: str) -> str:
    """Nome científico com autoria → binômio (ou trinômio com var./subsp./f.)."""
    t = nome.split()
    if len(t) >= 4 and t[2] in ("var.", "subsp.", "f."):
        return " ".join(t[:4])
    return " ".join(t[:2])


def indice_catalogo() -> dict[str, dict]:
    """binômio (aceito ou sinônimo) → espécie do catálogo REFLORA da PB."""
    idx: dict[str, dict] = {}
    for e in _jsonl(CATALOGO):
        idx[binomio_de(e["nome_cientifico"])] = e
    for e in _jsonl(CATALOGO):
        for s in e["sinonimos"]:
            idx.setdefault(binomio_de(s), e)
    return idx


def parecido(a: str, b: str) -> bool:
    return difflib.SequenceMatcher(None, a, b).ratio() >= LIMIAR_EPITETO


def main() -> None:
    corpus = _jsonl(CORPUS)
    cat = indice_catalogo()
    grupos: dict[str, dict] = {}
    for it in corpus:
        c = it["campos"]
        g = grupos.setdefault(c["binomio"], {"ocorrencias": [], "familia": c["familia"],
                                             "aceito_gbif": c["especie_gbif"], "nomes": set()})
        g["ocorrencias"].append(it["id"])
        g["nomes"].add(c["nome_publicado"])

    nomes = sorted(grupos)
    pares: dict[tuple[str, str], set[str]] = defaultdict(set)
    por_aceito = defaultdict(list)
    for n in nomes:
        por_aceito[grupos[n]["aceito_gbif"]].append(n)
    for lista in por_aceito.values():
        for a, b in itertools.combinations(sorted(lista), 2):
            pares[(a, b)].add("aceito_gbif")
    for a, b in itertools.combinations(nomes, 2):
        ga, ea = a.split()[:2]
        gb, eb = b.split()[:2]
        if ga != gb and grupos[a]["familia"] == grupos[b]["familia"] and parecido(ea, eb):
            pares[(a, b)].add("epiteto")
        elif ga == gb and ea != eb and parecido(ea, eb):
            pares[(a, b)].add("grafia")

    itens = []
    for i, ((a, b), criterios) in enumerate(sorted(pares.items()), start=1):
        ca, cb = cat.get(a), cat.get(b)
        if ca and cb:
            metodo, decisao = "regra", ("sim" if ca["fonte_reflora_id"] == cb["fonte_reflora_id"] else "nao")
        else:
            metodo, decisao = "modelo", None
        lado = lambda n, ce: {
            "binomio": n,
            "nomes_publicados": sorted(grupos[n]["nomes"]),
            "familia": grupos[n]["familia"],
            "aceito_gbif": grupos[n]["aceito_gbif"],
            "n_ocorrencias": len(grupos[n]["ocorrencias"]),
            "ocorrencias": grupos[n]["ocorrencias"][:5],
            "no_catalogo_pb": bool(ce),
        }
        itens.append({
            "id": f"par-{i:04d}",
            "texto": f"{a} × {b}",
            "campos": {"a": lado(a, ca), "b": lado(b, cb), "criterios": sorted(criterios)},
            "metodo": metodo,
            "mesma_especie_regra": decisao,
            "fonte": "coleta/corpus.jsonl (binômios) + catalogo/coleta/especies_pb.jsonl (REFLORA PB)",
        })

    with (AQUI / "itens.jsonl").open("w", encoding="utf-8", newline="\n") as f:
        for it in itens:
            f.write(json.dumps(it, ensure_ascii=False, sort_keys=True) + "\n")
    n_mod = sum(1 for it in itens if it["metodo"] == "modelo")
    print(f"{len(nomes)} binômios · {len(itens)} pares · regra {len(itens) - n_mod} · modelo {n_mod}")


if __name__ == "__main__":
    main()
