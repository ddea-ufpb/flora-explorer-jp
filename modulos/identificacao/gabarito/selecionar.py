#!/usr/bin/env python3
"""Gabarito de fotos para calibrar o limiar da identificação (QUESTIONARIO 4.2).

Seleciona 40 fotos públicas de plantas de João Pessoa, com a espécie conferida pela comunidade do
iNaturalist (conjunto "iNaturalist Research-grade Observations" no GBIF) e licença que permite
reuso (CC0 ou CC-BY 4.0). As fotos não são copiadas para o repositório: o gabarito guarda a URL, a
licença, o crédito (exigido pela CC-BY) e o link da observação original.

Regras, nesta ordem:
  1. Plantas vasculares (filo Tracheophyta) identificadas até espécie, no bbox de João Pessoa.
  2. Só a primeira foto de cada observação, e só se a licença da foto for CC0 ou CC-BY 4.0
     (CC-BY-NC fica de fora, como na coleta do módulo mapa).
  3. Primeiro as espécies do catálogo REFLORA da PB (até 2 fotos por espécie, de observações
     diferentes), depois as de fora do catálogo, até completar 40.
  4. Exclusões manuais, depois de olhar as miniaturas (EXCLUIDAS abaixo, com o motivo).

O GBIF muda com o tempo: rodar de novo pode trazer observações novas. A seleção usada está
versionada em fotos.jsonl; este script documenta como ela foi feita.

Uso:  python3 selecionar.py <inat_jp.json> <especies_pb.jsonl> > fotos.jsonl
      (inat_jp.json = resultado de /v1/occurrence/search com PARAMS, todas as páginas)
"""

from __future__ import annotations

import json
import random
import sys
from collections import defaultdict

PARAMS = {
    "datasetKey": "50c9509d-22c7-4a22-a47d-8c48425ef4a7",  # iNaturalist Research-grade Observations
    "taxonKey": "6",
    "mediaType": "StillImage",
    "hasCoordinate": "true",
    "decimalLatitude": "-7.25,-7.05",
    "decimalLongitude": "-34.98,-34.79",
}
SEED = 20261206
N = 40
# gbifID -> motivo. Decididas olhando as miniaturas das 40 fotos (sem rosto nem fachada em nenhuma).
EXCLUIDAS = {
    "5889672357": "o assunto principal é um morcego comendo a fruta",
    "6550899406": "a foto mostra sobretudo uma mão segurando um aparelho; a planta aparece pequena",
    "4129735000": "preterida na troca: planta inteira ao longe, sem detalhe de flor ou fruto",
    "6498537674": "preterida na troca: planta pequena junto a um tronco",
    "6518834889": "preterida na troca: planta pequena junto a um tronco",
    "6518568167": "preterida na troca: mão em primeiro plano, inflorescência pequena",
}


def licenca(m: dict) -> str | None:
    lic = (m.get("license") or "").lower()
    if "publicdomain/zero" in lic or "cc0" in lic:
        return "CC0_1_0"
    if "/by/" in lic:
        return "CC_BY_4_0"
    return None


def binomio(nome: str) -> str:
    return " ".join(nome.split()[:2])


def candidatos(ocorrencias: list[dict], catalogo: set[str]) -> dict[str, list[dict]]:
    por_especie: dict[str, list[dict]] = defaultdict(list)
    for r in ocorrencias:
        if r.get("taxonRank") != "SPECIES" or r.get("phylum") != "Tracheophyta":
            continue
        fotos = [
            m
            for m in r.get("media", [])
            if m.get("type") == "StillImage" and licenca(m) and m.get("identifier")
        ]
        if not fotos:
            continue
        m = fotos[0]
        por_especie[r["species"]].append(
            {
                "gbif_id": str(r["gbifID"]),
                "especie": r["species"],
                "familia": r.get("family"),
                "foto_url": m["identifier"],
                "licenca": licenca(m),
                "credito": m.get("rightsHolder") or m.get("creator"),
                "observacao": r.get("occurrenceID") or r.get("references"),
                "data": (r.get("eventDate") or "")[:10],
                "no_catalogo_pb": r["species"] in catalogo,
            }
        )
    return por_especie


def selecionar(por_especie: dict[str, list[dict]], excluidas: dict[str, str]) -> list[dict]:
    rnd = random.Random(SEED)
    dentro = sorted(
        (s for s in por_especie if por_especie[s][0]["no_catalogo_pb"]),
        key=lambda s: (-len(por_especie[s]), s),
    )
    fora = sorted(
        (s for s in por_especie if not por_especie[s][0]["no_catalogo_pb"]),
        key=lambda s: (-len(por_especie[s]), s),
    )
    sel: list[dict] = []
    for s in dentro:
        sel += rnd.sample(por_especie[s], min(2, len(por_especie[s])))
    for s in fora:
        if len(sel) >= N:
            break
        sel += rnd.sample(por_especie[s], min(2, len(por_especie[s]), N - len(sel)))
    sel = sel[:N]
    # Exclusões manuais: cada foto excluída é trocada pela próxima candidata de espécie ainda
    # ausente, na ordem (catálogo primeiro, depois nome), mantendo a posição na lista.
    usados = {x["gbif_id"] for x in sel}
    presentes = {x["especie"] for x in sel}
    reservas = sorted(
        (x for v in por_especie.values() for x in v if x["gbif_id"] not in usados),
        key=lambda x: (x["especie"] in presentes, not x["no_catalogo_pb"], x["especie"]),
    )
    saida = []
    for x in sel:
        if x["gbif_id"] in excluidas:
            while reservas and (
                reservas[0]["gbif_id"] in excluidas or reservas[0]["especie"] in presentes
            ):
                reservas.pop(0)
            x = reservas.pop(0)
            presentes.add(x["especie"])
        saida.append(x)
    for i, x in enumerate(saida, 1):
        x["id"] = f"foto-{i:02d}"
    return saida


def main() -> None:
    ocorrencias = json.load(open(sys.argv[1], encoding="utf-8"))
    catalogo = {
        binomio(json.loads(linha)["nome_cientifico"])
        for linha in open(sys.argv[2], encoding="utf-8")
        if linha.strip()
    }
    for x in selecionar(candidatos(ocorrencias, catalogo), EXCLUIDAS):
        print(json.dumps(x, ensure_ascii=False))


if __name__ == "__main__":
    main()
