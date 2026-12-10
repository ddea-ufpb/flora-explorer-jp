"""C5: resolver nome científico (CONTRATOS C5; QUESTIONARIO 4.3). Consumidor: `identificacao`.

`GET /interno/especies/resolver?nome_cientifico=<binômio>` → 200 {especie_id, nome_cientifico,
origem, via} ou 404 quando a espécie não está no catálogo da PB. O nome é comparado sem o autor e
sem diferença de maiúsculas. `via` é sempre "exato": os sinônimos do REFLORA ainda não foram
carregados (4.3, passo 3).
"""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from . import banco
from .interno import modulo_interno
from .problemas import Problema

router = APIRouter(dependencies=[Depends(modulo_interno)])


class EspecieResolvida(BaseModel):
    especie_id: int
    nome_cientifico: str
    origem: Literal["nativa", "exotica", "exotica_invasora"]
    via: Literal["exato", "sinonimo_reflora"]


def binomio(nome: str) -> str:
    """Gênero + epíteto: espaços colapsados e o autor (o que vem depois) descartado."""
    return " ".join(nome.split()[:2])


@router.get("/interno/especies/resolver", response_model=EspecieResolvida)
def resolver(
    nome_cientifico: Annotated[str, Query(min_length=1, max_length=300)],
) -> EspecieResolvida:
    nome = binomio(nome_cientifico)
    if not nome:
        raise Problema(422, "nome_cientifico: informe o binômio")
    with banco.pool().connection() as conn:
        linha = conn.execute(
            "SELECT id, nome_cientifico, origem FROM especie_catalogo"
            " WHERE lower(nome_cientifico) = lower(%s)",
            (nome,),
        ).fetchone()
    if linha is None:
        raise Problema(404, "Espécie fora do catálogo da PB.")
    return EspecieResolvida(
        especie_id=linha[0], nome_cientifico=linha[1], origem=linha[2], via="exato"
    )
