"""Recebimento de eventos (CONTRATOS §4): E1 `identificacao.concluida` e E3 `registro.apagado`.

A rota só valida e grava na fila `evento`; quem aplica são os workers (trabalhadores.py). O mesmo
evento_id repetido não entra de novo. Tipo desconhecido responde 200 e é ignorado, para a saída do
publicador não travar.
"""

import uuid
from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Response
from psycopg.types.json import Jsonb
from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    Field,
    ValidationError,
    model_validator,
)

from . import banco
from .interno import modulo_interno
from .problemas import Problema

router = APIRouter()

E1 = "identificacao.concluida"
E3 = "registro.apagado"
INT4_MAX = 2_147_483_647

# Data fora do que o Python representa entra no Postgres, mas não sai: o evento travaria a fila. O
# mínimo fica no limite do Python porque a captura aceita qualquer data passada (relógio do celular
# zerado), e um 422 aqui faria a identificação reenviar o E1 para sempre.
Momento = Annotated[
    AwareDatetime,
    Field(ge=datetime(1, 1, 3, tzinfo=UTC), lt=datetime(2100, 1, 1, tzinfo=UTC)),
]

# Faixa válida da zona UTM 25S em células de 250 m. Uma célula absurda faria a conversão para 4326
# falhar e derrubaria o mapa inteiro.
CELULA_E = range(400, 3600)
CELULA_N = range(0, 40000)


def _celula_valida(celula: str) -> str:
    _, leste, norte = celula.split(":")
    if int(leste) not in CELULA_E or int(norte) not in CELULA_N:
        raise ValueError("célula fora da zona UTM 25S")
    return celula


Celula = Annotated[
    str, Field(pattern=r"^31985:[0-9]{1,5}:[0-9]{1,5}$"), AfterValidator(_celula_valida)
]


class Envelope(BaseModel):
    evento_id: uuid.UUID
    tipo: str = Field(min_length=1, max_length=100)
    ocorrido_em: Momento
    dados: dict


class DadosE1(BaseModel):
    """Só os campos de E1 que o mapa usa; os outros são ignorados e não são guardados."""

    registro_id: uuid.UUID
    autor_id: uuid.UUID
    celula_publica: Celula
    capturado_em: Momento
    resultado: Literal["identificado", "nao_identificado", "rejeitado"]
    especie_id: Annotated[int, Field(ge=1, le=INT4_MAX)] | None = None
    sintetico: bool = False

    @model_validator(mode="after")
    def _coerente(self):
        if (self.resultado == "identificado") != (self.especie_id is not None):
            raise ValueError("especie_id existe se, e só se, resultado = identificado")
        return self


class DadosE3(BaseModel):
    registro_id: uuid.UUID
    autor_id: uuid.UUID


MODELOS: dict[str, type[BaseModel]] = {E1: DadosE1, E3: DadosE3}


@router.post("/eventos", dependencies=[Depends(modulo_interno)])
def receber_evento(envelope: Envelope, resposta: Response) -> dict:
    modelo = MODELOS.get(envelope.tipo)
    if modelo is None:
        return {"evento_id": str(envelope.evento_id), "ignorado": True}
    try:
        dados = modelo.model_validate(envelope.dados)
    except ValidationError as erro:
        detalhe = "; ".join(
            f"{'.'.join(str(p) for p in e['loc'])}: {e['msg']}" for e in erro.errors()
        )
        raise Problema(422, f"dados de {envelope.tipo} inválidos: {detalhe}") from None
    with banco.pool().connection() as conn:
        novo = conn.execute(
            "INSERT INTO evento (evento_id, tipo, ocorrido_em, dados) VALUES (%s, %s, %s, %s)"
            " ON CONFLICT DO NOTHING RETURNING evento_id",
            (
                envelope.evento_id,
                envelope.tipo,
                envelope.ocorrido_em,
                Jsonb(dados.model_dump(mode="json")),
            ),
        ).fetchone()
    if novo is None:
        return {"evento_id": str(envelope.evento_id), "situacao": "repetido"}
    resposta.status_code = 202
    return {"evento_id": str(envelope.evento_id), "situacao": "recebido"}
