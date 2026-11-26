#!/usr/bin/env python3
"""Trabalho 2 · Etapa 2 — rotulagem HUMANA do gabarito, no terminal.

Mostra cada par sorteado com a evidência (catálogo REFLORA da PB, nome aceito pelo GBIF, links)
e pede o rótulo: s = sim · n = nao · i = indeterminado. Pode parar e continuar depois: o que já foi
rotulado fica em gabarito.jsonl e é pulado na próxima vez. Critérios: CRITERIOS_ROTULAGEM.md.

Uso:  python3 rotular.py
"""
from __future__ import annotations

import json
import urllib.parse
from pathlib import Path

AQUI = Path(__file__).resolve().parent
CATALOGO = AQUI.parent.parent / "catalogo" / "coleta" / "especies_pb.jsonl"
SAIDA = AQUI / "gabarito.jsonl"
ROTULOS = {"s": "sim", "n": "nao", "i": "indeterminado"}


def _jsonl(p: Path) -> list[dict]:
    if not p.exists():
        return []
    with p.open(encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def bi(nome: str) -> str:
    t = nome.split()
    return " ".join(t[:4]) if len(t) >= 4 and t[2] in ("var.", "subsp.", "f.") else " ".join(t[:2])


def main() -> None:
    itens = {it["id"]: it for it in _jsonl(AQUI / "itens.jsonl")}
    sorteio = _jsonl(AQUI / "gabarito_sorteio.jsonl")
    feitos = {g["id"] for g in _jsonl(SAIDA)}
    cat: dict[str, dict] = {}
    for e in _jsonl(CATALOGO):
        cat[bi(e["nome_cientifico"])] = e
        for s in e["sinonimos"]:
            cat.setdefault(bi(s), e)

    pendentes = [s for s in sorteio if s["id"] not in feitos]
    print(f"Gabarito: {len(feitos)} rotulados, {len(pendentes)} pendentes. Critérios em CRITERIOS_ROTULAGEM.md.")
    print("Responda s (sim), n (nao), i (indeterminado) ou q para parar e continuar depois.\n")
    for k, s in enumerate(pendentes, start=1):
        it = itens[s["id"]]
        print("=" * 78)
        print(f"[{len(feitos) + k}/{len(sorteio)}] {it['id']}   {it['texto']}")
        for lado in ("a", "b"):
            c = it["campos"][lado]
            e = cat.get(c["binomio"])
            print(f"  {lado.upper()}: {c['binomio']}  ·  família {c['familia']}  ·  {c['n_ocorrencias']} ocorrência(s) em JP")
            print(f"     publicado como: {'; '.join(c['nomes_publicados'])}")
            print(f"     GBIF considera aceito: {c['aceito_gbif']}")
            if e:
                status = "nome aceito" if bi(e["nome_cientifico"]) == c["binomio"] else f"sinônimo de {e['nome_cientifico']}"
                print(f"     REFLORA (catálogo PB): {status}  ·  {e['referencia']}")
            else:
                print("     REFLORA (catálogo PB): não está no catálogo da PB → buscar em https://floradobrasil.jbrj.gov.br/consulta/")
            print(f"     GBIF: https://www.gbif.org/species/search?q={urllib.parse.quote(c['binomio'])}")
        while True:
            r = input("  rótulo [s/n/i/q]: ").strip().lower()
            if r == "q":
                print("Parado. Rode de novo para continuar.")
                return
            if r in ROTULOS:
                break
        nota = input("  nota (opcional, Enter para pular): ").strip()
        with SAIDA.open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps({"id": it["id"], "texto": it["texto"], "mesma_especie": ROTULOS[r],
                                "nota": nota or None}, ensure_ascii=False) + "\n")
    print(f"\nPronto: {len(_jsonl(SAIDA))} itens em gabarito.jsonl.")


if __name__ == "__main__":
    main()
