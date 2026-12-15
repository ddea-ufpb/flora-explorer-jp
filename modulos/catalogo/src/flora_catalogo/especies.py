"""C5 e C8: consultas de espécie para os outros módulos.

C5: resolver nome científico (CONTRATOS C5; QUESTIONARIO 4.3). Consumidor: `identificacao`.

`GET /interno/especies/resolver?nome_cientifico=<binômio>` → 200 {especie_id, nome_cientifico,
origem, via} ou 404 quando a espécie não está no catálogo da PB. O nome é comparado sem o autor e
sem diferença de maiúsculas; o sinal de híbrido segue o seed ("Citrus ×limon").
`via` é sempre "exato": os sinônimos do REFLORA ainda não foram
carregados (4.3, passo 3).

C8: `GET /interno/especies?campos=id,nome_cientifico,origem` → a lista completa. Consumidor: `mapa`.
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


_SINAIS_HIBRIDO = {"×", "x", "X"}


def normalizar(nome: str) -> str:
    """Espaços colapsados e o sinal de híbrido colado ao epíteto, como no seed ("Citrus ×limon").

    "Citrus × limon", "Citrus x limon" e "Citrus ×limon" viram "Citrus ×limon".
    """
    tokens = nome.split()
    if len(tokens) >= 3 and tokens[1] in _SINAIS_HIBRIDO:
        tokens = [tokens[0], "×" + tokens[2], *tokens[3:]]
    return " ".join(tokens)


def binomio(nome: str) -> str:
    """Gênero + epíteto (com o sinal de híbrido); sem autor nem categoria infraespecífica."""
    return " ".join(normalizar(nome).split()[:2])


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


# C8: só estes campos saem, e o nome da coluna vem daqui, nunca do parâmetro.
CAMPOS_C8 = ("id", "nome_cientifico", "origem")


@router.get("/interno/especies")
def listar(
    campos: Annotated[str, Query(min_length=1, max_length=100)] = ",".join(CAMPOS_C8),
) -> list[dict]:
    pedidos = {c.strip() for c in campos.split(",")}
    if not pedidos <= set(CAMPOS_C8):
        raise Problema(422, f"campos: use só {', '.join(CAMPOS_C8)}")
    with banco.pool().connection() as conn:
        linhas = conn.execute(
            "SELECT id, nome_cientifico, origem FROM especie_catalogo ORDER BY id"
        ).fetchall()
    return [
        {c: v for c, v in zip(CAMPOS_C8, linha, strict=True) if c in pedidos} for linha in linhas
    ]
