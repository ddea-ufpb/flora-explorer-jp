#!/usr/bin/env python3
"""Trabalho 2 · Etapa 2 — carga no módulo mapa.

Lê coleta/corpus.jsonl e dados.jsonl e gera, em seed/:
  schema.sql                     CREATE TABLE IF NOT EXISTS das duas tabelas (rodar uma vez, idempotente)
  ocorrencia_referencia.sql      ocorrências GBIF com celula_publica de 250 m (ADR-0003). Idempotente.
  especie_equivalencia.sql       pares "mesma espécie?" que entram sem revisão. Idempotente.
  revisao_pendente.jsonl         o que NÃO entra sem revisão humana (ver ENTRA abaixo)

Regra de entrada (decidida pela medição, ver RELATORIO.md §11): só entra sem revisão o que a regra
decidiu (os dois nomes no catálogo REFLORA da PB). Toda decisão do modelo vai para revisão: no gabarito,
a confiança "alta" só aparece junto com "sim" e acerta 20/26 (77%), perto da taxa de "sim" do próprio
gabarito (72,5%) — não serve de filtro, e uma fusão errada junta duas espécies no mapa.

Uso:
  python3 carregar.py                     # gera os .sql
  python3 carregar.py --testar-sqlite     # gera e carrega duas vezes num SQLite em memória
  psql "$DATABASE_URL" -f seed/schema.sql -f seed/ocorrencia_referencia.sql -f seed/especie_equivalencia.sql
"""
from __future__ import annotations

import argparse
import json
import math
import sqlite3
from pathlib import Path

AQUI = Path(__file__).resolve().parent
COLETA = AQUI.parent / "coleta"
CATALOGO = AQUI.parent.parent / "catalogo" / "coleta" / "especies_pb.jsonl"
SEED = AQUI / "seed"
CELULA_M = 250
SRID = 31985  # SIRGAS 2000 / UTM zona 25S (ADR-0003)


def ENTRA(d: dict) -> bool:
    return d["metodo"] == "regra" and d["mesma_especie"] in ("sim", "nao")


def _jsonl(p: Path) -> list[dict]:
    with p.open(encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def q(v) -> str:
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    if isinstance(v, (int, float)):
        return repr(v)
    return "'" + str(v).replace("'", "''") + "'"


def utm(lat: float, lon: float, zona: int = 25) -> tuple[float, float]:
    """Lat/lon (graus, SIRGAS 2000 ≈ WGS84) → E/N em UTM hemisfério sul. Fórmulas de Snyder (1987)."""
    a, f = 6378137.0, 1 / 298.257222101  # GRS80
    k0, e2 = 0.9996, f * (2 - f)
    ep2 = e2 / (1 - e2)
    fi, la = math.radians(lat), math.radians(lon)
    la0 = math.radians(-183 + 6 * zona)
    n = a / math.sqrt(1 - e2 * math.sin(fi) ** 2)
    t, c = math.tan(fi) ** 2, ep2 * math.cos(fi) ** 2
    A = math.cos(fi) * (la - la0)
    m = a * ((1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256) * fi
             - (3 * e2 / 8 + 3 * e2 ** 2 / 32 + 45 * e2 ** 3 / 1024) * math.sin(2 * fi)
             + (15 * e2 ** 2 / 256 + 45 * e2 ** 3 / 1024) * math.sin(4 * fi)
             - (35 * e2 ** 3 / 3072) * math.sin(6 * fi))
    E = k0 * n * (A + (1 - t + c) * A ** 3 / 6 + (5 - 18 * t + t ** 2 + 72 * c - 58 * ep2) * A ** 5 / 120) + 500000
    N = k0 * (m + n * math.tan(fi) * (A ** 2 / 2 + (5 - t + 9 * c + 4 * c ** 2) * A ** 4 / 24
                                      + (61 - 58 * t + t ** 2 + 600 * c - 330 * ep2) * A ** 6 / 720)) + 10000000
    return E, N


def celula_publica(lat: float, lon: float) -> str:
    E, N = utm(lat, lon)
    return f"{SRID}:{int(E // CELULA_M)}:{int(N // CELULA_M)}"


def bi(nome: str) -> str:
    t = nome.split()
    return " ".join(t[:4]) if len(t) >= 4 and t[2] in ("var.", "subsp.", "f.") else " ".join(t[:2])


SCHEMA = f"""-- Gerado por carregar.py. Tabelas do módulo mapa (Trabalho 2). Idempotente.
-- especie_catalogo_id é o id do especie_catalogo do módulo catalogo (= fonte_reflora_id); FK lógica,
-- sem REFERENCES, para que o módulo mapa carregue sem depender da ordem de carga do catalogo.
CREATE TABLE IF NOT EXISTS ocorrencia_referencia (
  gbif_id bigint PRIMARY KEY,
  binomio text NOT NULL,
  nome_publicado text NOT NULL,
  familia text,
  especie_catalogo_id int,
  latitude double precision NOT NULL CHECK (latitude BETWEEN -90 AND 90),
  longitude double precision NOT NULL CHECK (longitude BETWEEN -180 AND 180),
  celula_publica varchar(32) NOT NULL,
  data_evento date,
  licenca text NOT NULL CHECK (licenca IN ('CC0_1_0', 'CC_BY_4_0')),
  fonte text NOT NULL
);
CREATE TABLE IF NOT EXISTS especie_equivalencia (
  binomio_a text NOT NULL,
  binomio_b text NOT NULL,
  mesma_especie boolean NOT NULL,
  metodo text NOT NULL CHECK (metodo IN ('regra', 'modelo')),
  confianca text NOT NULL CHECK (confianca IN ('alta', 'media', 'baixa')),
  PRIMARY KEY (binomio_a, binomio_b),
  CHECK (binomio_a < binomio_b)
);
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--testar-sqlite", action="store_true")
    cfg = ap.parse_args()
    corpus = _jsonl(COLETA / "corpus.jsonl")
    dados = _jsonl(AQUI / "dados.jsonl")
    cat: dict[str, str] = {}
    for e in _jsonl(CATALOGO):
        cat[bi(e["nome_cientifico"])] = e["fonte_reflora_id"]
        for s in e["sinonimos"]:
            cat.setdefault(bi(s), e["fonte_reflora_id"])

    SEED.mkdir(exist_ok=True)
    (SEED / "schema.sql").write_text(SCHEMA, encoding="utf-8")

    oc = ["-- Gerado por carregar.py a partir de coleta/corpus.jsonl. Idempotente (ON CONFLICT).", "BEGIN;"]
    for it in sorted(corpus, key=lambda x: int(x["campos"]["gbif_id"])):
        c = it["campos"]
        fid = cat.get(c["binomio"])
        cols = {"gbif_id": int(c["gbif_id"]), "binomio": c["binomio"], "nome_publicado": c["nome_publicado"],
                "familia": c["familia"], "especie_catalogo_id": int(fid) if fid else None,
                "latitude": c["latitude"], "longitude": c["longitude"],
                "celula_publica": celula_publica(c["latitude"], c["longitude"]),
                "data_evento": c["data_evento"], "licenca": c["licenca"], "fonte": it["fonte"]}
        upd = ", ".join(f"{k} = excluded.{k}" for k in cols if k != "gbif_id")
        oc.append(f"INSERT INTO ocorrencia_referencia ({', '.join(cols)}) VALUES ({', '.join(q(v) for v in cols.values())}) "
                  f"ON CONFLICT (gbif_id) DO UPDATE SET {upd};")
    oc.append("COMMIT;")
    (SEED / "ocorrencia_referencia.sql").write_text("\n".join(oc) + "\n", encoding="utf-8")

    entram = [d for d in dados if ENTRA(d)]
    revisao = [d for d in dados if not ENTRA(d)]
    eq = ["-- Gerado por carregar.py a partir de dados.jsonl. Só decisões que passam em ENTRA(). Idempotente.", "BEGIN;"]
    for d in sorted(entram, key=lambda d: (d["binomio_a"], d["binomio_b"])):
        a, b = sorted((d["binomio_a"], d["binomio_b"]))
        eq.append("INSERT INTO especie_equivalencia (binomio_a, binomio_b, mesma_especie, metodo, confianca) VALUES "
                  f"({q(a)}, {q(b)}, {q(d['mesma_especie'] == 'sim')}, {q(d['metodo'])}, {q(d['confianca'])}) "
                  "ON CONFLICT (binomio_a, binomio_b) DO UPDATE SET mesma_especie = excluded.mesma_especie, "
                  "metodo = excluded.metodo, confianca = excluded.confianca;")
    eq.append("COMMIT;")
    (SEED / "especie_equivalencia.sql").write_text("\n".join(eq) + "\n", encoding="utf-8")
    with (SEED / "revisao_pendente.jsonl").open("w", encoding="utf-8", newline="\n") as f:
        for d in revisao:
            f.write(json.dumps(d, ensure_ascii=False, sort_keys=True) + "\n")

    n_cel = len({celula_publica(i["campos"]["latitude"], i["campos"]["longitude"]) for i in corpus})
    print(f"ocorrencia_referencia.sql: {len(corpus)} ocorrências em {n_cel} células · "
          f"especie_equivalencia.sql: {len(entram)} pares · revisao_pendente.jsonl: {len(revisao)}")

    if cfg.testar_sqlite:
        con = sqlite3.connect(":memory:")
        con.executescript(SCHEMA.replace("double precision", "real").replace("bigint", "integer"))
        for _ in range(2):  # duas cargas seguidas: a segunda não pode duplicar
            con.executescript((SEED / "ocorrencia_referencia.sql").read_text(encoding="utf-8").replace("TRUE", "1").replace("FALSE", "0"))
            con.executescript((SEED / "especie_equivalencia.sql").read_text(encoding="utf-8").replace("TRUE", "1").replace("FALSE", "0"))
        n_oc = con.execute("SELECT count(*) FROM ocorrencia_referencia").fetchone()[0]
        n_eq = con.execute("SELECT count(*) FROM especie_equivalencia").fetchone()[0]
        assert n_oc == len(corpus) and n_eq == len(entram), (n_oc, n_eq)
        print(f"[sqlite] carga dupla OK: {n_oc} ocorrências · {n_eq} equivalências")


if __name__ == "__main__":
    main()
