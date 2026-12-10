"""Identificação: componente concorrente do módulo (QUESTIONARIO 4.7).

N workers assíncronos pegam tarefas com FOR UPDATE SKIP LOCKED e prazo. Cada chamada ao provedor
passa por dois limites:
- um semáforo compartilhado (no máximo `SIMULTANEAS` chamadas ao mesmo tempo; 10 por padrão,
  metade das 20 que o Pl@ntNet permite);
- uma reserva no orçamento diário (`orcamento_diario`), um UPDATE atômico que só passa enquanto
  `usados < limite`. Sem reserva, a tarefa espera a próxima 00:00 UTC sem gastar tentativa.

Passos de uma tarefa: pegar → foto por C3 → reservar orçamento → provedor (sob o semáforo) →
guardar o palpite na tarefa → resolver a espécie (C5/C6) e aplicar o limiar → numa transação,
identificação, tarefa concluída e E1 na saída. Com palpite já guardado (o catálogo ou o mapa
falhou na tentativa anterior), a tarefa pula direto para a resolução: sem outra chamada paga.
Nenhuma transação fica aberta durante HTTP. Só conclui quem ainda é dono da tomada
(mesmo `disponivel_em`): uma tomada vencida e retomada por outro worker não grava duas vezes.
"""

import json
import logging
import random
import uuid
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

import httpx

from . import config, resolucao
from .provedor import CotaEsgotada, FalhaTemporaria, Identificador, Palpite
from .saida import publicar_e1

log = logging.getLogger(__name__)

MOTIVO_FALHA = "O identificador de plantas não respondeu; peça para reprocessar mais tarde."
MOTIVO_INTERROMPIDO = "A identificação foi interrompida várias vezes; peça para reprocessar."
MOTIVO_RESOLUCAO = "O catálogo de espécies não respondeu; peça para reprocessar mais tarde."

_SQL_PEGAR = """
UPDATE tarefa t
SET estado = 'em_andamento',
    -- Retomar tarefa de prazo vencido conta uma tentativa: sem isso, uma tarefa que derruba o
    -- worker seria retomada para sempre.
    tentativas = tentativas + CASE WHEN t.estado = 'em_andamento' THEN 1 ELSE 0 END,
    disponivel_em = now() + make_interval(secs => %(prazo)s),
    atualizada_em = now()
WHERE t.id = (
  SELECT id FROM tarefa
  WHERE (estado = 'pendente' AND disponivel_em <= now())
     OR (estado = 'em_andamento' AND disponivel_em < now())
  ORDER BY disponivel_em
  FOR UPDATE SKIP LOCKED
  LIMIT 1
)
RETURNING t.id, t.registro_id, t.autor_id, t.celula_publica, t.capturado_em, t.tentativas,
          t.disponivel_em, t.palpite
"""

# Dia UTC, como a cota do Pl@ntNet. O limite vem da configuração a cada reserva.
_SQL_RESERVAR = """
INSERT INTO orcamento_diario AS o (dia, usados, limite)
VALUES ((now() AT TIME ZONE 'UTC')::date, 1, %(limite)s)
ON CONFLICT (dia) DO UPDATE SET usados = o.usados + 1, limite = excluded.limite
WHERE o.usados < excluded.limite
RETURNING usados
"""

_MEIA_NOITE_UTC = (
    "(date_trunc('day', now() AT TIME ZONE 'UTC') + interval '1 day') AT TIME ZONE 'UTC'"
)


@dataclass(frozen=True)
class Tarefa:
    id: uuid.UUID
    registro_id: uuid.UUID
    autor_id: uuid.UUID
    celula_publica: str
    capturado_em: datetime
    tentativas: int
    prazo: datetime  # disponivel_em gravado ao pegar: identifica esta tomada
    palpite: dict | None = None  # palpite guardado numa tentativa anterior


@dataclass(frozen=True)
class Resultado:
    resultado: str
    especie_id: int | None
    nome_sugerido: str | None
    confianca: Decimal
    candidato: bool  # nome sem correspondência no catálogo, com confiança no limiar


async def _pegar(pool) -> Tarefa | None:
    async with pool.connection() as conn:
        linha = await (await conn.execute(_SQL_PEGAR, {"prazo": config.PRAZO_TAREFA_S})).fetchone()
    return Tarefa(*linha) if linha else None


async def _ainda_minha(conn, tarefa: Tarefa) -> bool:
    linha = await (
        await conn.execute(
            "SELECT estado, disponivel_em FROM tarefa WHERE id = %s FOR UPDATE", (tarefa.id,)
        )
    ).fetchone()
    return linha is not None and linha[0] == "em_andamento" and linha[1] == tarefa.prazo


async def reservar(pool, limite: int) -> bool:
    """Reserva uma chamada no orçamento do dia. False quando o orçamento acabou."""
    async with pool.connection() as conn:
        linha = await (await conn.execute(_SQL_RESERVAR, {"limite": limite})).fetchone()
    return linha is not None


def _palpite_json(palpite: Palpite) -> str:
    return json.dumps(
        {
            "nome": palpite.nome,
            "confianca": str(palpite.confianca),
            "bruta": palpite.bruta,
            "provedor": palpite.provedor,
        }
    )


def _palpite_de(guardado: dict) -> Palpite:
    return Palpite(
        guardado["nome"], Decimal(guardado["confianca"]), guardado["bruta"], guardado["provedor"]
    )


async def _guardar_palpite(pool, tarefa: Tarefa, palpite: Palpite) -> bool:
    async with pool.connection() as conn, conn.transaction():
        if not await _ainda_minha(conn, tarefa):
            return False
        await conn.execute(
            "UPDATE tarefa SET palpite = %s, atualizada_em = now() WHERE id = %s",
            (_palpite_json(palpite), tarefa.id),
        )
    return True


async def _foto(http: httpx.AsyncClient, registro_id: uuid.UUID) -> bytes:
    """C3: URL assinada da foto comprimida, pedida na hora (a da véspera teria vencido)."""
    base = config.url_obrigatoria("captura")
    try:
        resposta = await http.get(
            f"{base}/interno/registros/{registro_id}/foto",
            headers={"Authorization": f"Bearer {config.interno_token()}"},
        )
        if resposta.status_code != 200:
            raise FalhaTemporaria(f"C3 respondeu {resposta.status_code}")
        url = resposta.json()["url"]
        partes = []
        total = 0
        async with http.stream("GET", url) as download:
            if download.status_code != 200:
                raise FalhaTemporaria(f"download da foto respondeu {download.status_code}")
            async for pedaco in download.aiter_bytes():
                total += len(pedaco)
                if total > config.TAMANHO_MAX_FOTO:
                    raise FalhaTemporaria("foto acima do tamanho máximo")
                partes.append(pedaco)
    except httpx.HTTPError as erro:
        # A URL assinada tem credencial na query: só o tipo do erro vai adiante.
        raise FalhaTemporaria(f"foto indisponível ({type(erro).__name__})") from None
    except (ValueError, KeyError, TypeError):
        raise FalhaTemporaria("C3 respondeu fora do contrato") from None
    return b"".join(partes)


async def classificar(http: httpx.AsyncClient, palpite: Palpite, limiar: Decimal) -> Resultado:
    """Aplica o limiar e resolve a espécie (QUESTIONARIO 4.2, 4.3).

    Só consulta o catálogo com confiança no limiar: abaixo dele o resultado é `nao_identificado`
    de qualquer jeito, e o nome de baixa confiança não vira candidato ao catálogo.
    """
    if palpite.nome is None:
        return Resultado("nao_identificado", None, None, palpite.confianca, False)
    if palpite.confianca < limiar:
        return Resultado("nao_identificado", None, palpite.nome, palpite.confianca, False)
    especie = await resolucao.resolver(http, palpite.nome)
    if especie is None:
        return Resultado("nao_identificado", None, palpite.nome, palpite.confianca, True)
    return Resultado("identificado", especie, palpite.nome, palpite.confianca, False)


async def _concluir(pool, tarefa: Tarefa, palpite: Palpite, r: Resultado, limiar) -> bool:
    async with pool.connection() as conn, conn.transaction():
        if not await _ainda_minha(conn, tarefa):
            return False
        await conn.execute(
            "INSERT INTO identificacao (registro_id, provedor, especie_id, nome_sugerido,"
            " confianca, limiar, resultado, evidencia, tarefa_id)"
            " VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
            (
                tarefa.registro_id,
                palpite.provedor,
                r.especie_id,
                r.nome_sugerido,
                r.confianca,
                limiar,
                r.resultado,
                json.dumps(palpite.bruta),
                tarefa.id,
            ),
        )
        if r.candidato:
            await conn.execute(
                "INSERT INTO nome_sem_correspondencia (nome) VALUES (%s)"
                " ON CONFLICT (nome) DO UPDATE SET vezes = nome_sem_correspondencia.vezes + 1,"
                " ultimo_em = now()",
                (r.nome_sugerido,),
            )
        await conn.execute(
            "UPDATE tarefa SET estado = 'concluida', atualizada_em = now() WHERE id = %s",
            (tarefa.id,),
        )
        await publicar_e1(
            conn,
            tarefa,
            resultado=r.resultado,
            limiar=limiar,
            especie_id=r.especie_id,
            nome_sugerido=r.nome_sugerido,
            confianca=r.confianca,
        )
    return True


async def _rejeitar(pool, tarefa: Tarefa, motivo: str, limiar: Decimal) -> None:
    async with pool.connection() as conn, conn.transaction():
        if not await _ainda_minha(conn, tarefa):
            return
        await conn.execute(
            "UPDATE tarefa SET estado = 'rejeitada', motivo = %s, atualizada_em = now()"
            " WHERE id = %s",
            (motivo, tarefa.id),
        )
        await publicar_e1(conn, tarefa, resultado="rejeitado", limiar=limiar, motivo=motivo)


async def _reagendar(pool, tarefa: Tarefa, *, gasta_tentativa: bool) -> None:
    """Volta a tarefa para a fila: com espera crescente (falha) ou para depois da 00:00 UTC."""
    async with pool.connection() as conn, conn.transaction():
        if not await _ainda_minha(conn, tarefa):
            return
        if gasta_tentativa:
            espera = config.ESPERAS_S[min(tarefa.tentativas, len(config.ESPERAS_S) - 1)]
            espera += random.uniform(0, espera / 2)
            await conn.execute(
                "UPDATE tarefa SET estado = 'pendente', tentativas = tentativas + 1,"
                " disponivel_em = now() + make_interval(secs => %s), atualizada_em = now()"
                " WHERE id = %s",
                (espera, tarefa.id),
            )
        else:
            variacao = random.uniform(0, config.VARIACAO_MEIA_NOITE_S)
            await conn.execute(
                "UPDATE tarefa SET estado = 'pendente',"
                f" disponivel_em = {_MEIA_NOITE_UTC} + make_interval(secs => %s),"
                " atualizada_em = now() WHERE id = %s",
                (variacao, tarefa.id),
            )


def _checar_configuracao() -> None:
    """Configuração que a tarefa vai precisar, conferida antes de pegá-la.

    Sem isso, uma URL ausente só apareceria depois da chamada paga ao provedor, e cada retomada
    da tarefa pagaria de novo. Levanta ConfiguracaoAusente.
    """
    config.interno_token()
    for modulo in ("captura", "catalogo", "mapa"):
        config.url_obrigatoria(modulo)


async def _falhou(pool, tarefa: Tarefa, motivo: str, limiar: Decimal) -> None:
    if tarefa.tentativas + 1 >= config.TENTATIVAS_MAX:
        await _rejeitar(pool, tarefa, motivo, limiar)
    else:
        await _reagendar(pool, tarefa, gasta_tentativa=True)


async def processar_um(
    pool,
    http: httpx.AsyncClient,
    provedor: Identificador,
    semaforo,
    *,
    limite_dia: int | None = None,
    limiar: Decimal | None = None,
) -> bool:
    """Processa uma tarefa. Devolve False quando a fila não tem tarefa disponível."""
    limiar = config.limiar() if limiar is None else limiar
    _checar_configuracao()
    tarefa = await _pegar(pool)
    if tarefa is None:
        return False
    if tarefa.tentativas >= config.TENTATIVAS_MAX:
        log.warning("tarefa %s esgotou as tentativas (worker interrompido)", tarefa.id)
        await _rejeitar(pool, tarefa, MOTIVO_INTERROMPIDO, limiar)
        return True

    if tarefa.palpite is not None:
        palpite = _palpite_de(tarefa.palpite)
    else:
        try:
            foto = await _foto(http, tarefa.registro_id)
            limite = config.orcamento_dia() if limite_dia is None else limite_dia
            if not await reservar(pool, limite):
                log.info("orçamento do dia esgotado; tarefa %s espera a 00:00 UTC", tarefa.id)
                await _reagendar(pool, tarefa, gasta_tentativa=False)
                return True
            async with semaforo:
                palpite = await provedor.identificar(foto, f"{tarefa.registro_id}.jpg")
        except CotaEsgotada:
            # A reserva não é devolvida: o provedor já contou a chamada (ou a cota acabou antes).
            log.warning("provedor recusou por cota; tarefa %s espera a 00:00 UTC", tarefa.id)
            await _reagendar(pool, tarefa, gasta_tentativa=False)
            return True
        except FalhaTemporaria as erro:
            log.warning("tarefa %s: falha temporária: %s", tarefa.id, erro)
            await _falhou(pool, tarefa, MOTIVO_FALHA, limiar)
            return True
        if not await _guardar_palpite(pool, tarefa, palpite):
            log.info("tarefa %s mudou de dono ou foi apagada; palpite descartado", tarefa.id)
            return True

    try:
        resultado = await classificar(http, palpite, limiar)
    except FalhaTemporaria as erro:
        log.warning("tarefa %s: resolução falhou: %s", tarefa.id, erro)
        await _falhou(pool, tarefa, MOTIVO_RESOLUCAO, limiar)
        return True

    if not await _concluir(pool, tarefa, palpite, resultado, limiar):
        log.info("tarefa %s mudou de dono ou foi apagada; resultado descartado", tarefa.id)
    return True
