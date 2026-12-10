"""C6: equivalência de binômios (CONTRATOS C6; QUESTIONARIO 4.3, passo 2). Consumidor:
`identificacao`.

`GET /interno/equivalencias?binomio=<binômio>` → 200 [{binomio, mesma_especie, confianca}], só os
pares `mesma_especie` de confiança `alta` (os decididos por regra no seed). Sem par, 200 [].
O par é guardado uma vez só (binomio_a < binomio_b): a busca olha os dois lados e devolve o outro.
"""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from . import banco
from .interno import modulo_interno
from .problemas import Problema

router = APIRouter(dependencies=[Depends(modulo_interno)])

_SQL = """
SELECT outro FROM (
  SELECT binomio_b AS outro FROM especie_equivalencia
  WHERE lower(binomio_a) = lower(%(b)s) AND mesma_especie AND confianca = 'alta'
  UNION
  SELECT binomio_a FROM especie_equivalencia
  WHERE lower(binomio_b) = lower(%(b)s) AND mesma_especie AND confianca = 'alta'
) pares
ORDER BY outro
"""


class Equivalente(BaseModel):
    binomio: str
    mesma_especie: Literal[True] = True
    confianca: Literal["alta"] = "alta"


@router.get("/interno/equivalencias", response_model=list[Equivalente])
def equivalencias(
    binomio: Annotated[str, Query(min_length=1, max_length=300)],
) -> list[Equivalente]:
    nome = " ".join(binomio.split())
    if not nome:
        raise Problema(422, "binomio: informe o binômio")
    with banco.pool().connection() as conn:
        linhas = conn.execute(_SQL, {"b": nome}).fetchall()
    return [Equivalente(binomio=outro) for (outro,) in linhas]
