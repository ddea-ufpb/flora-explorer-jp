"""Mapa público (CONTRATOS C11): registros dos exploradores e referência do GBIF, por célula.

As rotas não pedem token: são iguais para todos e não trazem autor, registro, data nem ponto. A
camada dos exploradores lê só `agregado_celula`, onde o k ≥ 3 e o atraso já foram aplicados.
"""

import math
from itertools import groupby
from typing import Annotated, Literal

from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse
from psycopg.rows import dict_row

from . import banco
from .eventos import INT4_MAX
from .problemas import Problema

router = APIRouter(prefix="/mapa")

K_MINIMO = 3  # o da view agregado_celula
ATRIBUICAO = {
    "texto": "GBIF.org, ocorrências CC0 1.0 e CC-BY 4.0",
    "url": "https://api.gbif.org/v1/occurrence/search",
    "consulta_em": "2026-11-19",
}
CONTAGEM = {"nativa": "nativas", "exotica": "exoticas", "exotica_invasora": "invasoras"}

Origem = Annotated[Literal["nativa", "exotica", "exotica_invasora"] | None, Query()]
EspecieId = Annotated[int | None, Query(ge=1, le=INT4_MAX)]
Bbox = Annotated[
    str | None, Query(max_length=200, description="lon1,lat1,lon2,lat2 em graus (4326)")
]

# Uma linha por célula e espécie. O polígono é calculado uma vez por célula.
_SQL = """
WITH linha AS ({linhas}),
celula AS MATERIALIZED (
  SELECT c.celula_publica, celula_poligono(c.celula_publica) AS poligono
  FROM (SELECT DISTINCT celula_publica FROM linha) c
)
SELECT l.celula_publica, ST_AsGeoJSON(c.poligono, 6)::json AS geometria,
  l.especie_id, l.nome, l.origem, l.sem_especie, l.registros
FROM linha l JOIN celula c USING (celula_publica)
WHERE (%(bbox)s::float8[] IS NULL OR ST_Intersects(c.poligono, ST_MakeEnvelope(
  (%(bbox)s::float8[])[1], (%(bbox)s::float8[])[2],
  (%(bbox)s::float8[])[3], (%(bbox)s::float8[])[4], 4326)))
ORDER BY l.celula_publica, l.registros DESC, l.nome
"""

_FILTRO = """
(%(origem)s::text IS NULL OR e.origem = %(origem)s)
AND (%(especie)s::int IS NULL OR {coluna} = %(especie)s)
"""

_SQL_EXPLORADORES = _SQL.format(
    linhas="""
SELECT a.celula_publica, nullif(a.especie_id, 0) AS especie_id, e.nome_cientifico AS nome,
  e.origem, a.especie_id = 0 AS sem_especie, a.registros
FROM agregado_celula a LEFT JOIN especie e ON e.id = a.especie_id
WHERE """
    + _FILTRO.format(coluna="a.especie_id")
)

# Ocorrência de espécie fora do catálogo da PB: fica o binômio do GBIF, sem id e sem origem.
_SQL_REFERENCIA = _SQL.format(
    linhas="""
SELECT o.celula_publica, o.especie_catalogo_id AS especie_id,
  coalesce(e.nome_cientifico, min(o.binomio)) AS nome, e.origem, false AS sem_especie,
  count(*)::int AS registros
FROM ocorrencia_referencia o LEFT JOIN especie e ON e.id = o.especie_catalogo_id
WHERE """
    + _FILTRO.format(coluna="o.especie_catalogo_id")
    + """
GROUP BY o.celula_publica, o.especie_catalogo_id, e.nome_cientifico, e.origem,
  CASE WHEN o.especie_catalogo_id IS NULL THEN o.binomio END
"""
)


def _ler_bbox(texto: str | None) -> list[float] | None:
    if texto is None:
        return None
    try:
        lon1, lat1, lon2, lat2 = (float(p) for p in texto.split(","))
    except ValueError:
        raise Problema(422, "bbox: use lon1,lat1,lon2,lat2") from None
    if not all(math.isfinite(v) for v in (lon1, lat1, lon2, lat2)):
        raise Problema(422, "bbox: use números finitos")
    if not (-180 <= lon1 < lon2 <= 180 and -90 <= lat1 < lat2 <= 90):
        raise Problema(422, "bbox: o primeiro ponto é o sudoeste, e o segundo, o nordeste")
    return [lon1, lat1, lon2, lat2]


def _feicao(celula: str, linhas: list[dict]) -> dict:
    totais = {
        "registros": 0,
        "especies": 0,
        "nativas": 0,
        "exoticas": 0,
        "invasoras": 0,
        "sem_origem": 0,
        "sem_especie": 0,
    }
    lista = []
    for linha in linhas:
        totais["registros"] += linha["registros"]
        if linha["sem_especie"]:
            totais["sem_especie"] += linha["registros"]
            continue
        totais["especies"] += 1
        totais[CONTAGEM.get(linha["origem"], "sem_origem")] += linha["registros"]
        lista.append(
            {
                "especie_id": linha["especie_id"],
                "nome_cientifico": linha["nome"],
                "origem": linha["origem"],
                "registros": linha["registros"],
            }
        )
    return {
        "type": "Feature",
        "id": celula,
        "geometry": linhas[0]["geometria"],
        "properties": {"celula": celula, **totais, "lista": lista},
    }


def _camada(sql: str, bbox: str | None, origem: str | None, especie_id: int | None):
    parametros = {"bbox": _ler_bbox(bbox), "origem": origem, "especie": especie_id}
    # Um comando só: a resposta vem inteira de antes ou inteira de depois de um recálculo.
    with banco.pool().connection() as conn, conn.cursor(row_factory=dict_row) as cursor:
        linhas = cursor.execute(sql, parametros).fetchall()
    feicoes = [
        _feicao(celula, list(grupo))
        for celula, grupo in groupby(linhas, key=lambda linha: linha["celula_publica"])
    ]
    return feicoes


@router.get("/celulas")
def celulas(bbox: Bbox = None, origem: Origem = None, especie_id: EspecieId = None) -> JSONResponse:
    feicoes = _camada(_SQL_EXPLORADORES, bbox, origem, especie_id)
    # Do agregado inteiro, e não do que o filtro deixou: um autor sintético escondido pelo filtro
    # ainda pode ser o que fez a célula passar no k.
    with banco.pool().connection() as conn:
        sintetico = conn.execute(
            "SELECT EXISTS (SELECT 1 FROM agregado_celula WHERE sintetico)"
        ).fetchone()[0]
    return JSONResponse(
        {
            "type": "FeatureCollection",
            "k_minimo": K_MINIMO,
            "inclui_sinteticos": sintetico,
            "features": feicoes,
        },
        headers={"Cache-Control": "public, max-age=30"},
    )


@router.get("/referencia")
def referencia(
    bbox: Bbox = None, origem: Origem = None, especie_id: EspecieId = None
) -> JSONResponse:
    feicoes = _camada(_SQL_REFERENCIA, bbox, origem, especie_id)
    return JSONResponse(
        {"type": "FeatureCollection", "atribuicao": ATRIBUICAO, "features": feicoes},
        headers={"Cache-Control": "public, max-age=3600"},
    )
