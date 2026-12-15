"""Aplicação dos eventos E1 e E3 ao mapa.

Cada evento é aplicado numa transação só, junto com a marca de concluído, com trava na linha do
evento e depois no registro. Aqui só muda `contribuicao`; o agregado público é refeito pelo
recálculo (recalculo.py).
"""

import logging
import random
import uuid
from dataclasses import dataclass
from datetime import datetime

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
  WHERE estado <> 'concluido' AND disponivel_em <= now()
  ORDER BY disponivel_em
  FOR UPDATE SKIP LOCKED
  LIMIT 1
)
RETURNING e.evento_id, e.tipo, e.ocorrido_em, e.dados, e.tentativas, e.disponivel_em
"""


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


def _aplicar_e1(conn, ocorrido_em: datetime, dados: DadosE1) -> str:
    if conn.execute(
        "SELECT 1 FROM registro_apagado WHERE registro_id = %s", (dados.registro_id,)
    ).fetchone():
        return "registro_apagado"
    if dados.resultado == "rejeitado":
        return "rejeitado"  # sem efeito; o resultado anterior fica (QUESTIONARIO-FASE3 3.2)
    aplicado = conn.execute(
        "INSERT INTO contribuicao (registro_id, autor_id, celula_publica, resultado, especie_id,"
        " capturado_em, ocorrido_em, sintetico) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)"
        " ON CONFLICT (registro_id) DO UPDATE SET autor_id = excluded.autor_id,"
        " celula_publica = excluded.celula_publica, resultado = excluded.resultado,"
        " especie_id = excluded.especie_id, capturado_em = excluded.capturado_em,"
        " ocorrido_em = excluded.ocorrido_em, sintetico = excluded.sintetico"
        " WHERE excluded.ocorrido_em > contribuicao.ocorrido_em"
        " RETURNING registro_id",
        (
            dados.registro_id,
            dados.autor_id,
            dados.celula_publica,
            dados.resultado,
            dados.especie_id,
            dados.capturado_em,
            ocorrido_em,
            dados.sintetico,
        ),
    ).fetchone()
    return "aplicado" if aplicado else "antigo"


def _aplicar_e3(conn, dados: DadosE3) -> str:
    conn.execute(
        "INSERT INTO registro_apagado (registro_id) VALUES (%s) ON CONFLICT DO NOTHING",
        (dados.registro_id,),
    )
    apagada = conn.execute(
        "DELETE FROM contribuicao WHERE registro_id = %s", (dados.registro_id,)
    ).rowcount
    return "aplicado" if apagada else "sem_dados"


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

    O publicador já recebeu 2xx e não reenvia: desistir perderia a ocorrência ou, no E3, deixaria
    no mapa um registro que a pessoa apagou.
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
    except Exception as erro:
        _reagendar(pool, evento, erro)
    return True
