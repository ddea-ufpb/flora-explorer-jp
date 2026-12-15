"""Aplicação dos eventos ao catálogo: o componente concorrente do módulo (QUESTIONARIO 5.5).

Cada evento é aplicado numa transação só, junto com a marca de concluído. Travas, sempre nesta
ordem: a linha do evento, o registro e depois os pares (autor, espécie) afetados, em ordem de
chave. Com isso, workers simultâneos do mesmo autor e da mesma espécie não se cruzam, e a primeira
descoberta é recalculada sem condição de corrida.

Os pares são travados antes de mudar qualquer contribuição. A FK da descoberta espera a linha de
contribuição de outro registro, e apagá-la sem a trava do par daria deadlock.

Os totais não são guardados: saem de `contribuicao` por consulta.
"""

import logging
import random
import uuid
from dataclasses import dataclass
from datetime import datetime

from psycopg import errors

from .eventos import E1, DadosE1, DadosE3

log = logging.getLogger(__name__)

PRAZO_S = 60
ESPERA_MAX_S = 300
TENTATIVAS_ALERTA = 5  # a partir daqui a falha vai para o log como erro

_SQL_PEGAR = """
UPDATE evento e
SET estado = 'em_andamento', disponivel_em = now() + make_interval(secs => %(prazo)s)
WHERE e.evento_id = (
  SELECT evento_id FROM evento
  WHERE estado IN ('pendente', 'em_andamento') AND disponivel_em <= now()
  ORDER BY disponivel_em
  FOR UPDATE SKIP LOCKED
  LIMIT 1
)
RETURNING e.evento_id, e.tipo, e.ocorrido_em, e.dados, e.tentativas, e.disponivel_em
"""

_SQL_RECALCULAR = """
INSERT INTO descoberta_pessoal (autor_id, especie_id, registro_id, descoberta_em)
SELECT autor_id, especie_id, registro_id, capturado_em
FROM contribuicao
WHERE autor_id = %(autor)s AND especie_id = %(especie)s
ORDER BY capturado_em, registro_id
LIMIT 1
ON CONFLICT (autor_id, especie_id) DO UPDATE SET
  registro_id = excluded.registro_id,
  descoberta_em = excluded.descoberta_em
RETURNING registro_id
"""

Par = tuple[uuid.UUID, int]


@dataclass(frozen=True)
class Evento:
    id: uuid.UUID
    tipo: str
    ocorrido_em: datetime
    dados: dict
    tentativas: int
    prazo: datetime


def _pegar(pool) -> Evento | None:
    with pool.connection() as conn:
        linha = conn.execute(_SQL_PEGAR, {"prazo": PRAZO_S}).fetchone()
    return Evento(*linha) if linha else None


def _travar(conn, chave: str) -> None:
    conn.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (chave,))


def _ainda_meu(conn, evento: Evento) -> bool:
    """Falso se o prazo venceu e outro worker assumiu o evento."""
    atual = conn.execute(
        "SELECT estado, disponivel_em FROM evento WHERE evento_id = %s FOR UPDATE", (evento.id,)
    ).fetchone()
    return atual == ("em_andamento", evento.prazo)


def _travar_pares(conn, pares: set[Par]) -> None:
    for autor, especie in sorted(pares):
        _travar(conn, f"par:{autor}:{especie}")


def _recalcular(conn, pares: set[Par]) -> None:
    """Refaz a primeira descoberta de cada par, já travado, com as contribuições de agora.

    É um comando separado da trava: assim enxerga o que o dono anterior dela confirmou.
    """
    for autor, especie in sorted(pares):
        linha = conn.execute(_SQL_RECALCULAR, {"autor": autor, "especie": especie}).fetchone()
        if linha is None:
            conn.execute(
                "DELETE FROM descoberta_pessoal WHERE autor_id = %s AND especie_id = %s",
                (autor, especie),
            )


def _aplicar_e1(conn, ocorrido_em: datetime, dados: DadosE1) -> str:
    if conn.execute(
        "SELECT 1 FROM registro_apagado WHERE registro_id = %s", (dados.registro_id,)
    ).fetchone():
        return "registro_apagado"
    if dados.resultado == "rejeitado":
        return "rejeitado"  # CONTRATOS, E1: o catálogo ignora, e o resultado anterior fica
    antes = conn.execute(
        "SELECT autor_id, especie_id, ocorrido_em FROM contribuicao WHERE registro_id = %s",
        (dados.registro_id,),
    ).fetchone()
    if antes and antes[2] >= ocorrido_em:
        return "antigo"
    pares: set[Par] = set()
    if antes and antes[1] is not None:
        pares.add((antes[0], antes[1]))
    if dados.especie_id is not None:
        pares.add((dados.autor_id, dados.especie_id))
    _travar_pares(conn, pares)
    conn.execute(
        "INSERT INTO contribuicao (registro_id, autor_id, resultado, especie_id, capturado_em,"
        " ocorrido_em, sintetico) VALUES (%s, %s, %s, %s, %s, %s, %s)"
        " ON CONFLICT (registro_id) DO UPDATE SET autor_id = excluded.autor_id,"
        " resultado = excluded.resultado, especie_id = excluded.especie_id,"
        " capturado_em = excluded.capturado_em, ocorrido_em = excluded.ocorrido_em,"
        " sintetico = excluded.sintetico",
        (
            dados.registro_id,
            dados.autor_id,
            dados.resultado,
            dados.especie_id,
            dados.capturado_em,
            ocorrido_em,
            dados.sintetico,
        ),
    )
    _recalcular(conn, pares)
    return "aplicado"


def _aplicar_e3(conn, dados: DadosE3) -> str:
    conn.execute(
        "INSERT INTO registro_apagado (registro_id) VALUES (%s) ON CONFLICT DO NOTHING",
        (dados.registro_id,),
    )
    # Evento que falhou de vez não guarda dado de registro apagado.
    conn.execute(
        "UPDATE evento SET dados = '{}' WHERE estado = 'falhou' AND dados ->> 'registro_id' = %s",
        (str(dados.registro_id),),
    )
    # A trava do registro garante que a contribuição não muda entre a leitura e a remoção.
    antes = conn.execute(
        "SELECT autor_id, especie_id FROM contribuicao WHERE registro_id = %s",
        (dados.registro_id,),
    ).fetchone()
    if antes is None:
        return "sem_dados"
    pares: set[Par] = {(antes[0], antes[1])} if antes[1] is not None else set()
    _travar_pares(conn, pares)
    conn.execute("DELETE FROM contribuicao WHERE registro_id = %s", (dados.registro_id,))
    _recalcular(conn, pares)
    return "aplicado"


def _aplicar(pool, evento: Evento) -> str:
    with pool.connection() as conn, conn.transaction():
        if not _ainda_meu(conn, evento):
            return "perdido"
        _travar(conn, f"registro:{evento.dados['registro_id']}")
        if evento.tipo == E1:
            situacao = _aplicar_e1(conn, evento.ocorrido_em, DadosE1.model_validate(evento.dados))
        else:
            situacao = _aplicar_e3(conn, DadosE3.model_validate(evento.dados))
        conn.execute(
            "UPDATE evento SET estado = 'concluido', dados = '{}', ultimo_erro = NULL"
            " WHERE evento_id = %s",
            (evento.id,),
        )
    return situacao


def _reagendar(pool, evento: Evento, erro: Exception) -> None:
    """Falha passageira volta à fila sem limite de tentativas, com espera de até 5 min.

    O publicador já recebeu 2xx e não reenvia: desistir perderia a espécie ou, no E3, deixaria no
    catálogo um registro que a pessoa apagou.
    """
    tentativas = evento.tentativas + 1
    espera = min(2 ** min(tentativas, 10), ESPERA_MAX_S) * random.uniform(1, 1.5)
    with pool.connection() as conn, conn.transaction():
        if not _ainda_meu(conn, evento):
            return
        conn.execute(
            "UPDATE evento SET estado = 'pendente', tentativas = %s, ultimo_erro = %s,"
            " disponivel_em = now() + make_interval(secs => %s) WHERE evento_id = %s",
            (tentativas, type(erro).__name__, espera, evento.id),
        )
    nivel = logging.ERROR if tentativas >= TENTATIVAS_ALERTA else logging.WARNING
    log.log(nivel, "evento %s: tentativa %d, %s", evento.id, tentativas, type(erro).__name__)


def _falhar(pool, evento: Evento, erro: Exception) -> None:
    """Encerra um evento que nunca vai dar certo, sem guardar dado de registro já apagado."""
    with pool.connection() as conn, conn.transaction():
        if not _ainda_meu(conn, evento):
            return
        # Mesma trava do E3: ou ele já deixou a lápide, ou vai ver este evento como `falhou`.
        _travar(conn, f"registro:{evento.dados['registro_id']}")
        conn.execute(
            "UPDATE evento SET estado = 'falhou', tentativas = tentativas + 1, ultimo_erro = %s,"
            " dados = CASE WHEN EXISTS (SELECT 1 FROM registro_apagado WHERE registro_id = %s)"
            " THEN '{}'::jsonb ELSE dados END WHERE evento_id = %s",
            (type(erro).__name__, evento.dados["registro_id"], evento.id),
        )
    log.error("evento %s falhou de vez: %s", evento.id, type(erro).__name__)


def processar_um(pool) -> bool:
    """Aplica um evento da fila. Devolve False quando não há evento disponível.

    Com o banco fora, o próprio reagendamento falha: o evento continua `em_andamento`, sem gastar
    tentativa, e volta à fila quando o prazo vence.
    """
    evento = _pegar(pool)
    if evento is None:
        return False
    try:
        _aplicar(pool, evento)
    except errors.ForeignKeyViolation as erro:
        # Espécie fora do catálogo: tentar de novo não muda o resultado.
        _falhar(pool, evento, erro)
    except Exception as erro:
        _reagendar(pool, evento, erro)
    return True
