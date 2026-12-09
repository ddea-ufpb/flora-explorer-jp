"""Saída (outbox): entrega pelo menos uma vez o que foi gravado na mesma transação da mudança.

Tipos (CONTRATOS §1, regra 4; C4; E3):
- `tarefa_identificacao`: POST {IDENTIFICACAO_URL}/interno/tarefas com o corpo de C4;
- `evento`: POST {URL do destino}/eventos com o envelope {evento_id, tipo, ocorrido_em, dados};
- `apagar_objeto`: remove a chave do bucket (chave ausente conta como sucesso).

2xx marca `enviado`; qualquer outro status ou erro reagenda com espera exponencial. O item é pego
com FOR UPDATE SKIP LOCKED e prazo, como a fila de compressão: dois workers não entregam o mesmo
item ao mesmo tempo.
"""

import json
import logging
import random
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

import httpx

from . import config
from .armazenamento import Armazenamento

log = logging.getLogger(__name__)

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
RETURNING s.id, s.tipo, s.destino, s.corpo, s.tentativas, s.disponivel_em
"""

PRAZO_ITEM_S = 60


@dataclass(frozen=True)
class Item:
    id: uuid.UUID
    tipo: str
    destino: str
    corpo: dict
    tentativas: int
    prazo: datetime


class DestinoSemUrl(Exception):
    pass


def cliente_http() -> httpx.Client:
    return httpx.Client(timeout=config.TIMEOUT_HTTP_S, follow_redirects=False)


def _pegar(pool) -> Item | None:
    with pool.connection() as conn:
        linha = conn.execute(_SQL_PEGAR, {"prazo": PRAZO_ITEM_S}).fetchone()
    return Item(*linha) if linha else None


def _postar(http: httpx.Client, url: str, corpo: dict) -> None:
    resposta = http.post(
        url, json=corpo, headers={"Authorization": f"Bearer {config.interno_token()}"}
    )
    if not 200 <= resposta.status_code < 300:
        raise RuntimeError(f"HTTP {resposta.status_code} de {url}")


def _entregar(item: Item, http: httpx.Client, fotos: Armazenamento) -> None:
    if item.tipo == "apagar_objeto":
        fotos.remover(item.corpo["chave"])
        return
    base = config.url_destino(item.destino)
    if base is None:
        raise DestinoSemUrl(f"{item.destino.upper()}_URL não configurada")
    if item.tipo == "tarefa_identificacao":
        _postar(http, f"{base}/interno/tarefas", item.corpo)
    elif item.tipo == "evento":
        _postar(http, f"{base}/eventos", item.corpo)
    else:
        raise ValueError(f"tipo de saída desconhecido: {item.tipo}")


def _finalizar(pool, item: Item, erro: str | None) -> None:
    with pool.connection() as conn, conn.transaction():
        atual = conn.execute(
            "SELECT estado, disponivel_em FROM saida WHERE id = %s FOR UPDATE", (item.id,)
        ).fetchone()
        if atual is None or atual[0] != "em_andamento" or atual[1] != item.prazo:
            return  # outra tomada assumiu o item depois do prazo
        if erro is None:
            conn.execute(
                "UPDATE saida SET estado = 'enviado', enviada_em = now(), ultimo_erro = NULL"
                " WHERE id = %s",
                (item.id,),
            )
            return
        espera = min(2 ** (item.tentativas + 1), config.ESPERA_SAIDA_MAX_S)
        espera += random.uniform(0, espera / 2)
        conn.execute(
            "UPDATE saida SET estado = 'pendente', tentativas = tentativas + 1,"
            " disponivel_em = now() + make_interval(secs => %s), ultimo_erro = %s"
            " WHERE id = %s",
            (espera, erro[:500], item.id),
        )


def entregar_um(pool, http: httpx.Client, fotos: Armazenamento) -> bool:
    """Entrega um item. Devolve False quando não há item disponível."""
    item = _pegar(pool)
    if item is None:
        return False
    try:
        _entregar(item, http, fotos)
        erro = None
    except Exception as exc:  # qualquer falha reagenda; o corpo da resposta não é guardado
        erro = f"{type(exc).__name__}: {exc}"
        log.warning("saída %s (%s → %s) falhou: %s", item.id, item.tipo, item.destino, erro)
    _finalizar(pool, item, erro)
    return True


def publicar_evento(conn, tipo: str, dados: dict, destinos=config.DESTINOS_EVENTO) -> int:
    """Grava o evento na saída para cada destino com URL configurada (na transação de `conn`).

    Destino sem URL não recebe o evento; isso fica no log. Devolve quantos itens foram gravados.
    """
    envelope = {
        "evento_id": str(uuid.uuid4()),
        "tipo": tipo,
        "ocorrido_em": datetime.now(UTC).isoformat(),
        "dados": dados,
    }
    gravados = 0
    for destino in destinos:
        if config.url_destino(destino) is None:
            log.warning(
                "evento %s sem destino %s: %s_URL não configurada", tipo, destino, destino.upper()
            )
            continue
        conn.execute(
            "INSERT INTO saida (tipo, destino, corpo) VALUES ('evento', %s, %s)",
            (destino, json.dumps(envelope)),
        )
        gravados += 1
    return gravados
