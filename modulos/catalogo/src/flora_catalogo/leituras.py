"""Rotas que a PWA lê (CONTRATOS C10): meu catálogo, catálogo coletivo e detalhe da espécie.

Todas exigem o token de sessão. O coletivo não traz autor, data, registro nem lugar, e nenhuma rota
devolve foto: a do próprio usuário vem da captura (C2), pelo `primeiro_registro_id`.
"""

import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Path, Query, Response
from psycopg import Cursor
from psycopg.rows import dict_row
from pydantic import BaseModel

from . import banco
from .eventos import INT4_MAX
from .problemas import Problema
from .sessao import autor_atual

Origem = Literal["nativa", "exotica", "exotica_invasora"]
Autor = Annotated[uuid.UUID, Depends(autor_atual)]
FiltroOrigem = Annotated[Origem | None, Query()]

FONTE = "Flora e Funga do Brasil (REFLORA)"


def _sem_cache(resposta: Response) -> None:
    resposta.headers["Cache-Control"] = "private, no-store"


router = APIRouter(prefix="/catalogo", dependencies=[Depends(_sem_cache)])


class EspecieBase(BaseModel):
    especie_id: int
    nome_cientifico: str
    nome_popular: str | None
    familia: str | None
    origem: Origem


class EspecieMinha(EspecieBase):
    registros: int
    primeira_descoberta_em: datetime
    primeiro_registro_id: uuid.UUID


class MeuCatalogo(BaseModel):
    total_especies: int
    sem_especie: int
    inclui_sinteticos: bool
    especies: list[EspecieMinha]


class EspecieColetiva(EspecieBase):
    registros: int
    exploradores: int


class PorOrigem(BaseModel):
    nativa: int = 0
    exotica: int = 0
    exotica_invasora: int = 0


class CatalogoColetivo(BaseModel):
    total_especies: int
    por_origem: PorOrigem
    inclui_sinteticos: bool
    especies: list[EspecieColetiva]


class DetalheEspecie(EspecieBase):
    bioma: str | None
    registros_meus: int
    registros_todos: int
    fonte: str = FONTE


@contextmanager
def _leitura() -> Iterator[Cursor]:
    """Transação só de leitura com uma fotografia única: lista e totais sempre batem."""
    with banco.pool().connection() as conn, conn.transaction():
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        with conn.cursor(row_factory=dict_row) as cursor:
            yield cursor


_SQL_MEU = """
SELECT e.id AS especie_id, e.nome_cientifico, e.nome_popular, e.familia, e.origem,
  d.descoberta_em AS primeira_descoberta_em, d.registro_id AS primeiro_registro_id,
  (SELECT count(*) FROM contribuicao c
   WHERE c.autor_id = d.autor_id AND c.especie_id = d.especie_id) AS registros
FROM descoberta_pessoal d JOIN especie_catalogo e ON e.id = d.especie_id
WHERE d.autor_id = %s
ORDER BY d.descoberta_em DESC, e.nome_cientifico
"""

_SQL_MEU_RESUMO = """
SELECT count(*) FILTER (WHERE resultado = 'nao_identificado') AS sem_especie,
  coalesce(bool_or(sintetico), false) AS inclui_sinteticos
FROM contribuicao WHERE autor_id = %s
"""

_SQL_COLETIVO = """
SELECT e.id AS especie_id, e.nome_cientifico, e.nome_popular, e.familia, e.origem,
  c.registros, c.exploradores, c.sintetico
FROM (
  SELECT especie_id, count(*) AS registros, count(DISTINCT autor_id) AS exploradores,
    bool_or(sintetico) AS sintetico
  FROM contribuicao WHERE especie_id IS NOT NULL GROUP BY especie_id
) c JOIN especie_catalogo e ON e.id = c.especie_id
ORDER BY c.registros DESC, e.nome_cientifico
"""

_SQL_DETALHE = """
SELECT e.id AS especie_id, e.nome_cientifico, e.nome_popular, e.familia, e.origem, e.bioma,
  (SELECT count(*) FROM contribuicao WHERE especie_id = e.id AND autor_id = %(autor)s)
    AS registros_meus,
  (SELECT count(*) FROM contribuicao WHERE especie_id = e.id) AS registros_todos
FROM especie_catalogo e WHERE e.id = %(especie)s
"""


@router.get("/meu", response_model=MeuCatalogo)
def meu_catalogo(autor: Autor, origem: FiltroOrigem = None) -> dict:
    with _leitura() as cursor:
        especies = cursor.execute(_SQL_MEU, (autor,)).fetchall()
        resumo = cursor.execute(_SQL_MEU_RESUMO, (autor,)).fetchone()
    # O filtro escolhe o que aparece na lista; os totais do topo não mudam.
    return {
        "total_especies": len(especies),
        **resumo,
        "especies": [e for e in especies if origem is None or e["origem"] == origem],
    }


@router.get("/coletivo", response_model=CatalogoColetivo)
def catalogo_coletivo(_: Autor, origem: FiltroOrigem = None) -> dict:
    with _leitura() as cursor:
        especies = cursor.execute(_SQL_COLETIVO).fetchall()
    por_origem = PorOrigem().model_dump()
    for especie in especies:
        por_origem[especie["origem"]] += 1
    return {
        "total_especies": len(especies),
        "por_origem": por_origem,
        "inclui_sinteticos": any(e["sintetico"] for e in especies),
        "especies": [e for e in especies if origem is None or e["origem"] == origem],
    }


@router.get("/especies/{especie_id}", response_model=DetalheEspecie)
def detalhe_especie(autor: Autor, especie_id: Annotated[int, Path(ge=1, le=INT4_MAX)]) -> dict:
    with _leitura() as cursor:
        linha = cursor.execute(_SQL_DETALHE, {"autor": autor, "especie": especie_id}).fetchone()
    if linha is None:
        raise Problema(404, "Espécie fora do catálogo da PB.")
    return linha
