"""Saída (outbox): entrega pelo menos uma vez os eventos gravados na transação do resultado.

Hoje só E1 (`identificacao.concluida`) para `captura`, `catalogo` e `mapa`: POST {URL}/eventos com
o envelope {evento_id, tipo, ocorrido_em, dados} e o Bearer INTERNO_TOKEN. 2xx marca `enviado`;
qualquer outro status ou erro reagenda com espera exponencial (teto de 10 min). O item é pego com
FOR UPDATE SKIP LOCKED e prazo: dois workers não entregam o mesmo item ao mesmo tempo.
"""

import json
import logging
import random
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal

import httpx

from . import config

log = logging.getLogger(__name__)

E1 = "identificacao.concluida"
PRAZO_ITEM_S = 60

_SQL_PEGAR = """
UPDATE saida s
SET estado = 'em_andamento', disponivel_em = now() + make_interval(secs => %(prazo)s)
WHERE s.id = (
  SELECT id FROM saida
  WHERE (estado = 'pendente' AND disponivel_em <= now())
     OR (estado = 'em_andamento' AND disponivel_em < now())
  ORDER BY disponivel_em
  FOR UPDATE SKIP LOCKED
  LIMIT 1
)
RETURNING s.id, s.destino, s.corpo, s.tentativas, s.disponivel_em
"""


@dataclass(frozen=True)
class Item:
    id: uuid.UUID
    destino: str
    corpo: dict
    tentativas: int
    prazo: datetime


class DestinoSemUrl(Exception):
    pass


def cliente_http() -> httpx.AsyncClient:
    return httpx.AsyncClient(timeout=config.TIMEOUT_HTTP_S, follow_redirects=False)


async def _pegar(pool) -> Item | None:
    async with pool.connection() as conn:
        linha = await (await conn.execute(_SQL_PEGAR, {"prazo": PRAZO_ITEM_S})).fetchone()
    return Item(*linha) if linha else None


async def _entregar(item: Item, http: httpx.AsyncClient) -> None:
    base = config.url_destino(item.destino)
    if base is None:
        raise DestinoSemUrl(f"{item.destino.upper()}_URL não configurada")
    url = f"{base}/eventos"
    resposta = await http.post(
        url, json=item.corpo, headers={"Authorization": f"Bearer {config.interno_token()}"}
    )
    if not 200 <= resposta.status_code < 300:
        raise RuntimeError(f"HTTP {resposta.status_code} de {url}")


async def _finalizar(pool, item: Item, erro: str | None) -> None:
    async with pool.connection() as conn, conn.transaction():
        atual = await (
            await conn.execute(
                "SELECT estado, disponivel_em FROM saida WHERE id = %s FOR UPDATE", (item.id,)
            )
        ).fetchone()
        if atual is None or atual[0] != "em_andamento" or atual[1] != item.prazo:
            return  # outra tomada assumiu o item depois do prazo
        if erro is None:
            await conn.execute(
                "UPDATE saida SET estado = 'enviado', enviada_em = now(), ultimo_erro = NULL"
                " WHERE id = %s",
                (item.id,),
            )
            return
        espera = min(2 ** (item.tentativas + 1), config.ESPERA_SAIDA_MAX_S)
        espera += random.uniform(0, espera / 2)
        await conn.execute(
            "UPDATE saida SET estado = 'pendente', tentativas = tentativas + 1,"
            " disponivel_em = now() + make_interval(secs => %s), ultimo_erro = %s"
            " WHERE id = %s",
            (espera, erro[:500], item.id),
        )


async def entregar_um(pool, http: httpx.AsyncClient) -> bool:
    """Entrega um item. Devolve False quando não há item disponível."""
    item = await _pegar(pool)
    if item is None:
        return False
    try:
        await _entregar(item, http)
        erro = None
    except Exception as exc:  # qualquer falha reagenda; o corpo da resposta não é guardado
        erro = f"{type(exc).__name__}: {exc}"
        log.warning("saída %s (→ %s) falhou: %s", item.id, item.destino, erro)
    await _finalizar(pool, item, erro)
    return True


def _numero(valor: Decimal | None) -> float | None:
    return None if valor is None else float(valor)


async def publicar_e1(
    conn,
    tarefa,
    *,
    resultado: str,
    limiar: Decimal,
    especie_id: int | None = None,
    nome_sugerido: str | None = None,
    confianca: Decimal | None = None,
    motivo: str | None = None,
) -> int:
    """Grava E1 na saída para cada destino com URL (na transação de `conn`).

    O mesmo evento_id vai para todos os destinos. Destino sem URL fica no log. Devolve quantos
    itens foram gravados.
    """
    envelope = {
        "evento_id": str(uuid.uuid4()),
        "tipo": E1,
        "ocorrido_em": datetime.now(UTC).isoformat(),
        "dados": {
            "registro_id": str(tarefa.registro_id),
            "autor_id": str(tarefa.autor_id),
            "celula_publica": tarefa.celula_publica,
            "capturado_em": tarefa.capturado_em.isoformat(),
            "resultado": resultado,
            "especie_id": especie_id,
            "nome_sugerido": nome_sugerido,
            "confianca": _numero(confianca),
            "limiar": _numero(limiar),
            "motivo": motivo,
        },
    }
    gravados = 0
    for destino in config.DESTINOS_EVENTO:
        if config.url_destino(destino) is None:
            log.warning("E1 sem destino %s: %s_URL não configurada", destino, destino.upper())
            continue
        await conn.execute(
            "INSERT INTO saida (tipo, destino, corpo) VALUES ('evento', %s, %s)",
            (destino, json.dumps(envelope)),
        )
        gravados += 1
    return gravados
