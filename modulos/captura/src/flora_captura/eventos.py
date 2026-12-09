"""Consumo de eventos (CONTRATOS §4). A captura consome E1 `identificacao.concluida`.

Entrega é pelo menos uma vez: o mesmo evento_id repetido não tem efeito. Vale o E1 de
`ocorrido_em` mais recente: um evento atrasado não desfaz uma reidentificação mais nova.
"""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from fastapi.concurrency import run_in_threadpool
from pydantic import AwareDatetime, BaseModel, Field, ValidationError, model_validator

from . import banco
from .interno import modulo_interno
from .problemas import Problema

router = APIRouter()

E1 = "identificacao.concluida"


class Envelope(BaseModel):
    evento_id: uuid.UUID
    tipo: str = Field(min_length=1, max_length=100)
    ocorrido_em: AwareDatetime
    dados: dict


class DadosE1(BaseModel):
    registro_id: uuid.UUID
    autor_id: uuid.UUID
    celula_publica: str
    capturado_em: datetime
    resultado: Literal["identificado", "nao_identificado", "rejeitado"]
    especie_id: int | None = None
    nome_sugerido: str | None = Field(default=None, max_length=300)
    confianca: Annotated[Decimal, Field(ge=0, le=1)] | None = None
    limiar: Annotated[Decimal, Field(ge=0, le=1)]
    motivo: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def _coerente(self):
        if (self.resultado == "identificado") != (self.especie_id is not None):
            raise ValueError("especie_id existe se, e só se, resultado = identificado")
        if self.resultado == "rejeitado" and not (self.motivo or "").strip():
            raise ValueError("resultado rejeitado exige motivo")
        return self


_SQL_RESULTADO = """
INSERT INTO resultado_identificacao
  (registro_id, resultado, especie_id, nome_sugerido, confianca, ocorrido_em)
VALUES (%(registro)s, %(resultado)s, %(especie)s, %(nome)s, %(confianca)s, %(ocorrido)s)
ON CONFLICT (registro_id) DO UPDATE SET
  resultado = excluded.resultado,
  especie_id = excluded.especie_id,
  nome_sugerido = excluded.nome_sugerido,
  confianca = excluded.confianca,
  ocorrido_em = excluded.ocorrido_em
WHERE excluded.ocorrido_em > resultado_identificacao.ocorrido_em
RETURNING registro_id
"""


class _ForaDeOrdem(Exception):
    pass


def _aplicar_e1(envelope: Envelope, dados: DadosE1) -> str:
    with banco.pool().connection() as conn, conn.transaction():
        novo = conn.execute(
            "INSERT INTO evento_recebido (evento_id, tipo) VALUES (%s, %s)"
            " ON CONFLICT DO NOTHING RETURNING evento_id",
            (envelope.evento_id, envelope.tipo),
        ).fetchone()
        if novo is None:
            return "repetido"
        registro = conn.execute(
            "SELECT status, foto_chave FROM registro WHERE id = %s FOR UPDATE",
            (dados.registro_id,),
        ).fetchone()
        if registro is None:
            return "registro_inexistente"  # apagado: 2xx para a saída do publicador não travar
        if registro[0] == "recebido":
            # Ainda sem foto final: não deveria acontecer (a tarefa só sai depois da compressão).
            # Exceção desfaz a transação, inclusive o evento_recebido: o publicador reenvia depois.
            raise _ForaDeOrdem
        if not registro[1].startswith("registros/"):
            return "sem_foto_final"  # rejeitado na compressão: nada a identificar
        aplicado = conn.execute(
            _SQL_RESULTADO,
            {
                "registro": dados.registro_id,
                "resultado": dados.resultado,
                "especie": dados.especie_id,
                "nome": dados.nome_sugerido,
                "confianca": dados.confianca,
                "ocorrido": envelope.ocorrido_em,
            },
        ).fetchone()
        if aplicado is None:
            return "antigo"
        if dados.resultado == "rejeitado":
            conn.execute(
                "UPDATE registro SET status = 'rejeitado', motivo = %s WHERE id = %s",
                (dados.motivo.strip(), dados.registro_id),
            )
        else:
            conn.execute(
                "UPDATE registro SET status = 'processado', motivo = NULL WHERE id = %s",
                (dados.registro_id,),
            )
    return "aplicado"


@router.post("/eventos", dependencies=[Depends(modulo_interno)])
async def receber_evento(envelope: Envelope) -> dict:
    if envelope.tipo != E1:
        return {"evento_id": str(envelope.evento_id), "ignorado": True}
    try:
        dados = DadosE1.model_validate(envelope.dados)
    except ValidationError as erro:
        detalhe = "; ".join(
            f"{'.'.join(str(p) for p in e['loc'])}: {e['msg']}" for e in erro.errors()
        )
        raise Problema(422, f"dados de {E1} inválidos: {detalhe}") from None
    try:
        situacao = await run_in_threadpool(_aplicar_e1, envelope, dados)
    except _ForaDeOrdem:
        raise Problema(409, "Registro ainda sem foto processada; reenvie mais tarde.") from None
    return {"evento_id": str(envelope.evento_id), "situacao": situacao}
