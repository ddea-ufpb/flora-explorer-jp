#!/usr/bin/env python3
"""Trabalho 2 · Etapa 1 — coletor de ocorrências de plantas em João Pessoa (GBIF).

Determinístico, sem modelo. As cinco funções do esqueleto (§4.2):
  obter()       baixa a API de ocorrências do GBIF e guarda o bruto com a data no nome
  extrair()     JSON (parser json) → um registro por ocorrência
  normalizar()  uma regra nomeada por transformação; devolve registro ou Descarte(motivo)
  chave()       hash estável dos campos que identificam a ocorrência (deduplicar)
  gravar()      corpus.jsonl, descartes.jsonl e REGRAS.md — rodar duas vezes não duplica

Uso:
  python3 coletor.py                # usa o bruto mais recente em bruto/ (ou baixa, se não houver)
  python3 coletor.py --baixar       # força um novo download (novo arquivo datado em bruto/)
"""
from __future__ import annotations

import argparse
import datetime as dt
import gzip
import hashlib
import json
import time
import unicodedata
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

AQUI = Path(__file__).resolve().parent
BRUTO = AQUI / "bruto"

API = "https://api.gbif.org/v1/occurrence/search"
# Recorte declarado em ../FONTE.md. bbox = retângulo que contém o município (refinado por R04).
PARAMS = {
    "taxonKey": "6",                       # Plantae
    "decimalLatitude": "-7.25,-7.05",
    "decimalLongitude": "-34.98,-34.79",
    "hasCoordinate": "true",
    "hasGeospatialIssue": "false",
}
PAGINA = 300                               # máximo aceito pela API
INTERVALO_S = 1.0                          # sem limite documentado para este endpoint: 1 s entre chamadas
LICENCAS_OK = {"CC0_1_0", "CC_BY_4_0"}
# Campos que NÃO são copiados do bruto para o corpus: identificam pessoas (dado pessoal).
CAMPOS_PESSOAIS = ("recordedBy", "recordedByIDs", "identifiedBy", "identifiedByIDs", "rightsHolder",
                   "http://unknown.org/recordEnteredBy", "media", "extensions")  # media/extensions trazem autor de foto

# Regras: código → (tipo, descrição, item do bruto que motivou). O "afetou" é contado na execução.
REGRAS = {
    "R01": ("descarte", "Licença CC-BY-NC (ou outra fora de CC0/CC-BY 4.0) fica fora: o projeto é MIT e a carga é pública",
            "gbifID 5938201187 (bruto L1, CC_BY_NC_4_0)"),
    "R02": ("descarte", "Identificação acima de espécie (`taxonRank` GENUS, FAMILY, ORDER…) fica fora: a incidência do mapa é por espécie",
            "gbifID 6510416803 `Ocotea Aubl.` (GENUS) e 6510530257 `Lauraceae` (FAMILY)"),
    "R03": ("descarte", "Ocorrência marcada como ausente (`occurrenceStatus` = ABSENT) fica fora",
            "regra de proteção; a API pode devolver registros de ausência"),
    "R04": ("descarte", "Município declarado é outro (vizinho que o bbox pega, ou cidade distante = coordenada incoerente). "
            "Vazio, `-`, `Paraíba`, bairro de JP ou grafia quebrada de João Pessoa ficam",
            "`municipality` = `Santa Rita` (590 no bruto); gbifID 2464788161 `Taperoá` (L7015); mantidos: `Cabo Branco`, `Jo  o Pessoa`, `Municipio Joäo Pessoa`"),
    "R05": ("transformação", "`eventDate` → AAAA-MM-DD (intervalos `a/b` ficam com a data inicial; ausente → null)",
            "gbifID 6510285883 `2013-01-11T00:00`"),
    "R06": ("transformação", "Coordenadas → float com 5 casas (~1 m); datum inválido assumido WGS84 pelo GBIF é mantido e sinalizado",
            "gbifID 6510285883 `-7.134133 -34.863142`, issue GEODETIC_DATUM_ASSUMED_WGS84"),
    "R07": ("transformação", "Nome identificado = `scientificName` (a API de busca não devolve `verbatimScientificName`): espaços colapsados; "
            "binômio sem autoria extraído para a Etapa 2",
            "gbifID 6510368356: `Ziziphus platyphylla Reissek` (nome identificado) ≠ `Sarcomphalus platyphyllus` (aceito GBIF)"),
    "R08": ("transformação", "Campos pessoais (`recordedBy`, `identifiedBy`, `rightsHolder`, `recordEnteredBy`, IDs, `media`, "
            "`extensions`) são removidos já no `obter`: nem o bruto os guarda",
            "registros de herbário trazem o nome do coletor em `recordedBy`; fotos do iNaturalist trazem o autor em `media`"),
    "R09": ("dedup", "Mesma ocorrência física publicada por dois datasets (mesmo nome, coordenada de 5 casas e data) entra uma vez",
            "gbifID 2976122503 (L1006) repete gbifID 2975758911"),
}


class Descarte(Exception):
    def __init__(self, codigo: str, motivo: str):
        super().__init__(motivo)
        self.codigo, self.motivo = codigo, motivo


# --------------------------------------------------------------------------- 1. OBTER
def obter(forcar: bool = False) -> Path:
    """Baixa todas as páginas e grava um único bruto datado. Reusa o mais recente se já existir."""
    BRUTO.mkdir(parents=True, exist_ok=True)
    existentes = sorted(BRUTO.glob("gbif-ocorrencias-jp_*.jsonl.gz"))
    if existentes and not forcar:
        return existentes[-1]
    hoje = dt.date.today().isoformat()
    destino = BRUTO / f"gbif-ocorrencias-jp_{hoje}.jsonl.gz"
    total, offset, n = None, 0, 0
    with gzip.open(destino, "wt", encoding="utf-8") as f:
        while total is None or offset < total:
            url = API + "?" + urllib.parse.urlencode({**PARAMS, "limit": PAGINA, "offset": offset})
            with urllib.request.urlopen(url, timeout=60) as r:
                pagina = json.load(r)
            total = pagina["count"]
            for reg in pagina["results"]:
                reg = {k: v for k, v in reg.items() if k not in CAMPOS_PESSOAIS}
                f.write(json.dumps(reg, ensure_ascii=False, sort_keys=True) + "\n")
                n += 1
            offset += PAGINA
            if pagina.get("endOfRecords"):
                break
            time.sleep(INTERVALO_S)
    prov = {
        "fonte": "GBIF — Global Biodiversity Information Facility, Occurrence API",
        "url": API, "parametros": PARAMS, "pagina": PAGINA, "intervalo_s": INTERVALO_S,
        "baixado_em": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "total_informado": total, "registros_gravados": n,
        "termos": "https://www.gbif.org/terms — licença por registro (campo `license`)",
        "campos_removidos_antes_de_gravar": list(CAMPOS_PESSOAIS),
    }
    destino.with_name(destino.name.replace(".jsonl.gz", ".proveniencia.json")).write_text(
        json.dumps(prov, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return destino


# --------------------------------------------------------------------------- 2. EXTRAIR
def extrair(arquivo: Path) -> list[tuple[int, dict]]:
    """Uma linha JSON por ocorrência → (número da linha, registro)."""
    with gzip.open(arquivo, "rt", encoding="utf-8") as f:
        return [(i, json.loads(l)) for i, l in enumerate(f, start=1) if l.strip()]


# --------------------------------------------------------------------------- 3. NORMALIZAR
def colapsar(s: str | None) -> str | None:
    if s is None:
        return None
    s = " ".join(str(s).split())
    return s or None


def sem_acento(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def data_iso(bruto: str | None) -> str | None:
    if not bruto:
        return None
    inicio = str(bruto).split("/")[0]
    try:
        return dt.date.fromisoformat(inicio[:10]).isoformat()
    except ValueError:
        return None


OUTROS_MUNICIPIOS = ("santa rita", "bayeux", "conde", "cabedelo", "igarassu", "lucena", "taperoa", "queimadas",
                     "campina grande", "cabaceiras", "goiana", "bonito de santa", "serra branca", "serra de texeira")


def _outro_municipio(mun: str) -> bool:
    m = sem_acento(mun).lower()
    if "pessoa" in m:          # João Pessoa em qualquer grafia (inclui `Jo  o Pessoa`, `João Pessoa/Cabedelo`)
        return False
    return any(o in m for o in OUTROS_MUNICIPIOS)


def binomio(reg: dict) -> str | None:
    """Nome sem autoria a partir dos campos atômicos do GBIF (parser, não regex sobre o nome)."""
    g, e = reg.get("genericName") or reg.get("genus"), reg.get("specificEpithet")
    if not (g and e):
        return None
    b = f"{g} {e}"
    if reg.get("infraspecificEpithet"):
        rank = {"VARIETY": "var.", "SUBSPECIES": "subsp.", "FORM": "f."}.get(reg.get("taxonRank"), "")
        b += f" {rank} {reg['infraspecificEpithet']}".replace("  ", " ")
    return b


def normalizar(reg: dict, cont: Counter) -> dict:
    lic_cod = _licenca(reg.get("license"))
    if lic_cod not in LICENCAS_OK:
        cont["R01"] += 1
        raise Descarte("R01", f"licença {lic_cod or 'ausente'}")
    if (reg.get("taxonRank") or "").upper() not in ("SPECIES", "SUBSPECIES", "VARIETY", "FORM"):
        cont["R02"] += 1
        raise Descarte("R02", f"identificado só até {reg.get('taxonRank')}: {reg.get('scientificName')}")
    if (reg.get("occurrenceStatus") or "PRESENT").upper() == "ABSENT":
        cont["R03"] += 1
        raise Descarte("R03", "occurrenceStatus ABSENT")
    mun = colapsar(reg.get("municipality"))
    if mun and _outro_municipio(mun):
        cont["R04"] += 1
        raise Descarte("R04", f"município declarado: {mun}")

    data = data_iso(reg.get("eventDate"))
    if reg.get("eventDate"):
        cont["R05"] += 1
    lat, lon = round(float(reg["decimalLatitude"]), 5), round(float(reg["decimalLongitude"]), 5)
    cont["R06"] += 1
    issues = reg.get("issues") or []
    original = reg.get("verbatimScientificName") or reg.get("scientificName")
    nome = colapsar(original)
    cont["R07"] += 1
    cont["R08"] += 1  # removidos em obter(); contado por registro processado

    return {
        "texto": nome,
        "campos": {
            "gbif_id": str(reg["gbifID"]),
            "nome_publicado": nome,
            "binomio": binomio(reg),
            "nome_gbif": colapsar(reg.get("scientificName")),
            "nome_aceito_gbif": colapsar(reg.get("acceptedScientificName")),
            "especie_gbif": colapsar(reg.get("species")),
            "taxon_rank": reg.get("taxonRank"),
            "status_taxonomico_gbif": reg.get("taxonomicStatus"),
            "familia": reg.get("family"),
            "genero": reg.get("genus"),
            "latitude": lat,
            "longitude": lon,
            "datum_assumido": "GEODETIC_DATUM_ASSUMED_WGS84" in issues,
            "data_evento": data,
            "municipio_declarado": mun,
            "tipo_registro": reg.get("basisOfRecord"),
            "dataset": reg.get("datasetKey"),
            "instituicao": reg.get("institutionCode"),
            "licenca": lic_cod,
        },
    }


def _licenca(url: str | None) -> str | None:
    if not url:
        return None
    u = url.lower()
    if "publicdomain/zero" in u or "cc0" in u:
        return "CC0_1_0"
    if "by-nc" in u:
        return "CC_BY_NC_4_0"
    if "/by/" in u:
        return "CC_BY_4_0"
    return url


# --------------------------------------------------------------------------- 4. DEDUPLICAR
def chave(*campos) -> str:
    return hashlib.sha256("|".join(str(c) for c in campos).encode("utf-8")).hexdigest()[:16]


def deduplicar(itens: list[dict], cont: Counter) -> tuple[list[dict], list[dict]]:
    vistos: dict[str, dict] = {}
    repetidos = []
    for it in sorted(itens, key=lambda x: int(x["campos"]["gbif_id"])):
        c = it["campos"]
        fisica = chave((c["nome_publicado"] or "").lower(), c["latitude"], c["longitude"], c["data_evento"])
        if fisica in vistos:
            cont["R09"] += 1
            repetidos.append({"fonte": it["fonte"], "codigo": "R09",
                              "motivo": f"mesma ocorrência física de gbifID {vistos[fisica]['campos']['gbif_id']}",
                              "gbif_id": c["gbif_id"]})
            continue
        it["chave"] = chave(c["gbif_id"])
        vistos[fisica] = it
    return list(vistos.values()), repetidos


# --------------------------------------------------------------------------- 5. GRAVAR
def _jsonl(caminho: Path, linhas: list[dict]) -> None:
    with caminho.open("w", encoding="utf-8", newline="\n") as f:
        for l in linhas:
            f.write(json.dumps(l, ensure_ascii=False, sort_keys=True) + "\n")


def gravar(corpus: list[dict], descartes: list[dict], cont: Counter, bruto: Path, n_bruto: int) -> None:
    coletado_em = bruto.name.split("_")[-1].removesuffix(".jsonl.gz")
    corpus = sorted(corpus, key=lambda x: int(x["campos"]["gbif_id"]))
    for i, it in enumerate(corpus, start=1):  # id estável: ordem por gbifID, não posição no arquivo
        it["id"] = f"mapa-2026-{i:06d}"
        it["coletado_em"] = coletado_em
    _jsonl(AQUI / "corpus.jsonl", corpus)
    _jsonl(AQUI / "descartes.jsonl", sorted(descartes, key=lambda d: d["fonte"]))
    linhas = [
        "# REGRAS.md — normalização do corpus (gerado por `coletor.py`, não editar à mão)", "",
        f"Fonte: GBIF Occurrence API, bruto `bruto/{bruto.name}` ({n_bruto} registros), coletado em {coletado_em}. "
        "Licença por registro (CC0 1.0 / CC-BY 4.0).",
        f"Resultado: **{len(corpus)} itens** no corpus · {len(descartes)} descartados (todos em `descartes.jsonl`, com motivo).", "",
        "Uma regra por linha. *Afetou* = registros do bruto em que a regra disparou.", "",
        "| Regra | Tipo | O que faz | Item do bruto que motivou | Afetou |", "|---|---|---|---|---|",
    ]
    for cod, (tipo, desc, motivo) in REGRAS.items():
        linhas.append(f"| {cod} | {tipo} | {desc} | {motivo} | {cont.get(cod, 0)} |")
    (AQUI / "REGRAS.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--baixar", action="store_true", help="força novo download")
    cfg = ap.parse_args()

    bruto = obter(forcar=cfg.baixar)
    registros = extrair(bruto)
    cont: Counter = Counter()
    itens, descartes = [], []
    for linha, reg in registros:
        fonte = f"{bruto.name}:L{linha}"
        try:
            it = normalizar(reg, cont)
        except Descarte as d:
            descartes.append({"fonte": fonte, "codigo": d.codigo, "motivo": d.motivo, "gbif_id": str(reg.get("gbifID"))})
            continue
        it["fonte"] = fonte
        itens.append(it)
    corpus, repetidos = deduplicar(itens, cont)
    gravar(corpus, descartes + repetidos, cont, bruto, len(registros))
    print(f"bruto {bruto.name}: {len(registros)} · corpus {len(corpus)} · descartes {len(descartes) + len(repetidos)}")
    print("regras:", dict(sorted(cont.items())))


if __name__ == "__main__":
    main()
