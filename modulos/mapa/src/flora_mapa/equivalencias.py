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

# O nome como veio (normalizado) e o binômio dele: o seed tem pares com categoria infraespecífica
# ("Catharanthus roseus var. albus") e pares só de binômios.
_SQL = """
SELECT outro FROM (
  SELECT binomio_b AS outro FROM especie_equivalencia
  WHERE lower(binomio_a) IN (lower(%(nome)s), lower(%(binomio)s))
    AND mesma_especie AND confianca = 'alta'
  UNION
  SELECT binomio_a FROM especie_equivalencia
  WHERE lower(binomio_b) IN (lower(%(nome)s), lower(%(binomio)s))
    AND mesma_especie AND confianca = 'alta'
) pares
WHERE lower(outro) <> lower(%(nome)s)
ORDER BY outro
"""


_SINAIS_HIBRIDO = {"×", "x", "X"}


def normalizar(nome: str) -> str:
    """Espaços colapsados e o sinal de híbrido colado ao epíteto, como no seed ("Citrus ×limon").

    "Citrus × limon", "Citrus x limon" e "Citrus ×limon" viram "Citrus ×limon".
    """
    tokens = nome.split()
    if len(tokens) >= 3 and tokens[1] in _SINAIS_HIBRIDO:
        tokens = [tokens[0], "×" + tokens[2], *tokens[3:]]
    return " ".join(tokens)


def so_binomio(nome: str) -> str:
    """Gênero + epíteto (com o sinal de híbrido); sem autor nem categoria infraespecífica."""
    return " ".join(normalizar(nome).split()[:2])


class Equivalente(BaseModel):
    binomio: str
    mesma_especie: Literal[True] = True
    confianca: Literal["alta"] = "alta"


@router.get("/interno/equivalencias", response_model=list[Equivalente])
def equivalencias(
    binomio: Annotated[str, Query(min_length=1, max_length=300)],
) -> list[Equivalente]:
    nome = normalizar(binomio)
    if not nome:
        raise Problema(422, "binomio: informe o binômio")
    with banco.pool().connection() as conn:
        linhas = conn.execute(_SQL, {"nome": nome, "binomio": so_binomio(nome)}).fetchall()
    return [Equivalente(binomio=outro) for (outro,) in linhas]
