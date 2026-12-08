"""Gera a migração 003 com o limite municipal de João Pessoa (IBGE 2507507).

Uso: python -I modulos/captura/db/gerar_limite.py

Baixa a malha do IBGE (qualidade máxima, GeoJSON em SIRGAS 2000 / lat-lon) e reescreve
modulos/captura/db/migracoes/003_limite_municipal.sql. A migração gerada é versionada; o script
só roda de novo se o IBGE publicar uma malha nova. Fonte e data em db/dados/LIMITE.md.
"""

import json
import sys
import urllib.request
from datetime import date
from pathlib import Path

CODIGO_IBGE = "2507507"
NOME = "João Pessoa"
URL = (
    f"https://servicodados.ibge.gov.br/api/v3/malhas/municipios/{CODIGO_IBGE}"
    "?formato=application/vnd.geo%2Bjson&qualidade=maxima"
)
DESTINO = Path(__file__).resolve().parent / "migracoes" / "003_limite_municipal.sql"


def baixar() -> dict:
    with urllib.request.urlopen(URL, timeout=30) as resposta:
        return json.load(resposta)


def geometria(colecao: dict) -> dict:
    feicoes = colecao.get("features") or []
    if len(feicoes) != 1:
        raise SystemExit(f"Esperava 1 feição do IBGE, vieram {len(feicoes)}")
    feicao = feicoes[0]
    if feicao.get("properties", {}).get("codarea") != CODIGO_IBGE:
        raise SystemExit("A feição não é do município 2507507")
    geom = feicao["geometry"]
    if geom["type"] not in ("Polygon", "MultiPolygon"):
        raise SystemExit(f"Geometria inesperada: {geom['type']}")
    return geom


def sql(geom: dict) -> str:
    texto = json.dumps(geom, separators=(",", ":"))
    if "'" in texto:
        raise SystemExit("GeoJSON com aspas simples: recusado")
    return f"""-- Limite municipal de {NOME} (IBGE {CODIGO_IBGE}), usado para recusar registros
-- fora do município (QUESTIONARIO 3.3).
-- GERADO por db/gerar_limite.py em {date.today().isoformat()}; fonte e licença em
-- db/dados/LIMITE.md. Não editar à mão.
CREATE TABLE limite_municipal (
  codigo_ibge char(7) PRIMARY KEY CHECK (codigo_ibge ~ '^[0-9]{{7}}$'),
  nome text NOT NULL,
  geom geometry(MultiPolygon, 4326) NOT NULL CHECK (ST_IsValid(geom))
);

CREATE INDEX limite_municipal_geom_idx ON limite_municipal USING gist (geom);

INSERT INTO limite_municipal (codigo_ibge, nome, geom)
VALUES (
  '{CODIGO_IBGE}',
  '{NOME}',
  ST_Multi(ST_SetSRID(ST_GeomFromGeoJSON('{texto}'), 4326))
);
"""


def main() -> int:
    DESTINO.write_text(sql(geometria(baixar())), encoding="utf-8")
    print(f"gravado {DESTINO}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
