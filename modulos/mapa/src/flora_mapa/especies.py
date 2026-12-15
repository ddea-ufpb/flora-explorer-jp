"""Cópia das espécies do catálogo (C8), para separar nativa e exótica sem chamar o catálogo a cada
leitura do mapa (QUESTIONARIO 6.3). Resposta vazia ou inválida não apaga a cópia que já existe."""

import logging
from typing import Annotated, Literal

import httpx
from pydantic import BaseModel, Field, TypeAdapter

from . import config

log = logging.getLogger(__name__)

TIMEOUT_S = 10


class Especie(BaseModel):
    id: Annotated[int, Field(ge=1, le=2_147_483_647)]
    nome_cientifico: Annotated[str, Field(min_length=1, max_length=300)]
    origem: Literal["nativa", "exotica", "exotica_invasora"]


_lista = TypeAdapter(Annotated[list[Especie], Field(min_length=1)])


def cliente_http() -> httpx.Client:
    return httpx.Client(timeout=TIMEOUT_S, follow_redirects=False)


def copiar(pool, http: httpx.Client) -> int:
    """Busca a lista e troca a cópia numa transação. Qualquer falha levanta e não muda nada."""
    resposta = http.get(
        f"{config.catalogo_url()}/interno/especies",
        params={"campos": "id,nome_cientifico,origem"},
        headers={"Authorization": f"Bearer {config.interno_token()}"},
    )
    resposta.raise_for_status()
    especies = _lista.validate_json(resposta.content)
    with pool.connection() as conn, conn.transaction(), conn.cursor() as cursor:
        cursor.executemany(
            "INSERT INTO especie (id, nome_cientifico, origem) VALUES (%s, %s, %s)"
            " ON CONFLICT (id) DO UPDATE SET nome_cientifico = excluded.nome_cientifico,"
            " origem = excluded.origem, copiada_em = now()",
            # Em ordem de id: duas cópias ao mesmo tempo não se travam.
            [(e.id, e.nome_cientifico, e.origem) for e in sorted(especies, key=lambda e: e.id)],
        )
        cursor.execute("DELETE FROM especie WHERE id <> ALL(%s)", ([e.id for e in especies],))
    log.info("%d espécies copiadas do catálogo", len(especies))
    return len(especies)
