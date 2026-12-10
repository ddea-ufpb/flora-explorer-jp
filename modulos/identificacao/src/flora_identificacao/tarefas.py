"""C4: fila de identificação (CONTRATOS C4; QUESTIONARIO 4.5).

- `POST /interno/tarefas` → 202 {tarefa_id}; com tarefa aberta para o registro, 200 com a mesma
  (idempotente: a saída da captura entrega pelo menos uma vez).
- `POST /interno/tarefas/{registro_id}/reprocessar` → reabre a tarefa `rejeitada` do registro.
"""

import uuid

from fastapi import APIRouter, Depends, Response
from pydantic import AwareDatetime, BaseModel, Field

from . import banco
from .interno import modulo_interno
from .problemas import Problema

router = APIRouter(dependencies=[Depends(modulo_interno)])


class NovaTarefa(BaseModel):
    registro_id: uuid.UUID
    autor_id: uuid.UUID
    celula_publica: str = Field(pattern=r"^31985:[0-9]+:[0-9]+$", max_length=32)
    capturado_em: AwareDatetime


class TarefaCriada(BaseModel):
    tarefa_id: uuid.UUID


_SQL_CRIAR = """
INSERT INTO tarefa (registro_id, autor_id, celula_publica, capturado_em)
VALUES (%(registro)s, %(autor)s, %(celula)s, %(capturado)s)
ON CONFLICT (registro_id) WHERE estado <> 'concluida' DO NOTHING
RETURNING id
"""

_SQL_ABERTA = "SELECT id FROM tarefa WHERE registro_id = %s AND estado <> 'concluida'"


@router.post("/interno/tarefas", response_model=TarefaCriada, status_code=202)
async def criar_tarefa(corpo: NovaTarefa, resposta: Response) -> TarefaCriada:
    parametros = {
        "registro": corpo.registro_id,
        "autor": corpo.autor_id,
        "celula": corpo.celula_publica,
        "capturado": corpo.capturado_em,
    }
    pool = await banco.pool()
    # Duas voltas: a tarefa aberta pode ser concluída entre o INSERT recusado e o SELECT.
    for _ in range(2):
        async with pool.connection() as conn:
            criada = await (await conn.execute(_SQL_CRIAR, parametros)).fetchone()
            if criada is not None:
                return TarefaCriada(tarefa_id=criada[0])
            aberta = await (await conn.execute(_SQL_ABERTA, (corpo.registro_id,))).fetchone()
        if aberta is not None:
            resposta.status_code = 200
            return TarefaCriada(tarefa_id=aberta[0])
    raise Problema(409, "Tarefa do registro mudou durante o pedido; reenvie.")


@router.post("/interno/tarefas/{registro_id}/reprocessar", response_model=TarefaCriada)
async def reprocessar(registro_id: uuid.UUID) -> TarefaCriada:
    pool = await banco.pool()
    async with pool.connection() as conn:
        reaberta = await (
            await conn.execute(
                "UPDATE tarefa SET estado = 'pendente', tentativas = 0, motivo = NULL,"
                " disponivel_em = now(), atualizada_em = now()"
                " WHERE registro_id = %s AND estado = 'rejeitada' RETURNING id",
                (registro_id,),
            )
        ).fetchone()
        if reaberta is not None:
            return TarefaCriada(tarefa_id=reaberta[0])
        existe = await (
            await conn.execute(
                "SELECT 1 FROM tarefa WHERE registro_id = %s LIMIT 1", (registro_id,)
            )
        ).fetchone()
    if existe is None:
        raise Problema(404, "Registro sem tarefa de identificação.")
    raise Problema(409, "Só uma tarefa rejeitada pode ser reprocessada.")
