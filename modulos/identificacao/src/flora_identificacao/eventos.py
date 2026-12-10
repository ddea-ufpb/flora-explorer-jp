"""Consumo de eventos (CONTRATOS §4). A identificação consome E3 `registro.apagado`.

Entrega é pelo menos uma vez: o mesmo evento_id repetido não tem efeito. Tipo desconhecido
responde 200 e é ignorado, para a saída do publicador não travar.
"""

import uuid
from collections import Counter

from fastapi import APIRouter, Depends
from pydantic import AwareDatetime, BaseModel, Field, ValidationError

from . import banco
from .interno import modulo_interno
from .problemas import Problema

router = APIRouter()

E3 = "registro.apagado"


class Envelope(BaseModel):
    evento_id: uuid.UUID
    tipo: str = Field(min_length=1, max_length=100)
    ocorrido_em: AwareDatetime
    dados: dict


class DadosE3(BaseModel):
    registro_id: uuid.UUID
    autor_id: uuid.UUID


async def _aplicar_e3(envelope: Envelope, dados: DadosE3) -> str:
    pool = await banco.pool()
    async with pool.connection() as conn, conn.transaction():
        novo = await (
            await conn.execute(
                "INSERT INTO evento_recebido (evento_id, tipo) VALUES (%s, %s)"
                " ON CONFLICT DO NOTHING RETURNING evento_id",
                (envelope.evento_id, envelope.tipo),
            )
        ).fetchone()
        if novo is None:
            return "repetido"
        # Mesma ordem de travas do worker (tarefa, depois identificação e candidatos): sem deadlock.
        await conn.execute(
            "SELECT id FROM tarefa WHERE registro_id = %s FOR UPDATE", (dados.registro_id,)
        )
        apagadas = await (
            await conn.execute(
                "DELETE FROM identificacao WHERE registro_id = %s"
                " RETURNING nome_sugerido, especie_id, confianca, limiar",
                (dados.registro_id,),
            )
        ).fetchall()
        # Candidato ao catálogo só contou com nome, sem espécie e confiança no limiar (worker).
        candidatos = Counter(
            nome
            for nome, especie, confianca, limiar in apagadas
            if nome is not None and especie is None and confianca >= limiar
        )
        for nome, vezes in sorted(candidatos.items()):
            await conn.execute(
                "DELETE FROM nome_sem_correspondencia WHERE nome = %s AND vezes <= %s",
                (nome, vezes),
            )
            await conn.execute(
                "UPDATE nome_sem_correspondencia SET vezes = vezes - %s WHERE nome = %s",
                (vezes, nome),
            )
        await conn.execute("DELETE FROM tarefa WHERE registro_id = %s", (dados.registro_id,))
        # E1 do registro ainda não entregue não sai mais: catálogo e mapa já aplicaram (ou vão
        # aplicar) o E3, e um E1 atrasado traria de volta a contribuição de um registro apagado.
        await conn.execute(
            "DELETE FROM saida WHERE estado <> 'enviado'"
            " AND corpo -> 'dados' ->> 'registro_id' = %s",
            (str(dados.registro_id),),
        )
        # Lápide: um C4 que chegue depois deste E3 não recria a tarefa.
        await conn.execute(
            "INSERT INTO registro_apagado (registro_id) VALUES (%s) ON CONFLICT DO NOTHING",
            (dados.registro_id,),
        )
    return "aplicado" if apagadas else "sem_dados"


@router.post("/eventos", dependencies=[Depends(modulo_interno)])
async def receber_evento(envelope: Envelope) -> dict:
    if envelope.tipo != E3:
        return {"evento_id": str(envelope.evento_id), "ignorado": True}
    try:
        dados = DadosE3.model_validate(envelope.dados)
    except ValidationError as erro:
        detalhe = "; ".join(
            f"{'.'.join(str(p) for p in e['loc'])}: {e['msg']}" for e in erro.errors()
        )
        raise Problema(422, f"dados de {E3} inválidos: {detalhe}") from None
    situacao = await _aplicar_e3(envelope, dados)
    return {"evento_id": str(envelope.evento_id), "situacao": situacao}
