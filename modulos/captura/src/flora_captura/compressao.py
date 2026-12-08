"""Compressão da foto: componente concorrente da captura (QUESTIONARIO 3.6).

Cada worker pega uma tarefa de `fila_compressao` com FOR UPDATE SKIP LOCKED, comprime a foto bruta
para JPEG de lado maior 1600 px e qualidade 80 **sem EXIF** (QUESTIONARIO 2.4, 2.6), grava a
versão final e, numa transação, passa o registro a `processando` e põe na saída a tarefa da
identificação (C4) e a remoção da bruta. Nenhuma transação fica aberta durante S3 ou decodificação.

Tarefa em `em_andamento` com prazo vencido volta a ser pega: um worker que morreu não trava o
registro. O prazo é renovado a cada tomada, então dois workers não processam a mesma tarefa ao
mesmo tempo enquanto o primeiro estiver dentro do prazo.
"""

import io
import json
import logging
import random
import uuid
from dataclasses import dataclass
from datetime import datetime

import pillow_heif
from PIL import Image, ImageOps

from . import config
from .armazenamento import Armazenamento

log = logging.getLogger(__name__)

pillow_heif.register_heif_opener()
Image.MAX_IMAGE_PIXELS = config.MAX_PIXELS

MOTIVO_ILEGIVEL = "Não foi possível ler a foto; tente outra."
MOTIVO_GRANDE = "A foto tem pixels demais para ser processada; tente outra."
MOTIVO_FALHA = "Falha ao processar a foto; envie de novo."

_SQL_PEGAR = """
UPDATE fila_compressao f
SET estado = 'em_andamento',
    -- Retomar tarefa de prazo vencido conta uma tentativa: o worker anterior pode ter morrido
    -- por causa da foto (falha no decodificador); sem isso ela seria retomada para sempre.
    tentativas = tentativas + CASE WHEN f.estado = 'em_andamento' THEN 1 ELSE 0 END,
    disponivel_em = now() + make_interval(secs => %(prazo)s),
    atualizada_em = now()
WHERE f.registro_id = (
  SELECT registro_id FROM fila_compressao
  WHERE (estado = 'pendente' AND disponivel_em <= now())
     OR (estado = 'em_andamento' AND disponivel_em < now())
  ORDER BY disponivel_em
  FOR UPDATE SKIP LOCKED
  LIMIT 1
)
RETURNING f.registro_id, f.tentativas, f.disponivel_em
"""


@dataclass(frozen=True)
class Tarefa:
    registro_id: uuid.UUID
    tentativas: int
    prazo: datetime  # disponivel_em gravado ao pegar: identifica esta tomada da tarefa


class FotoIlegivel(Exception):
    def __init__(self, motivo: str):
        super().__init__(motivo)
        self.motivo = motivo


def comprimir(bruta: bytes) -> bytes:
    """JPEG RGB, lado maior ≤ 1600 px, orientação aplicada, sem EXIF nem perfil ICC."""
    try:
        # Image.open só lê o cabeçalho; o limite é conferido aqui antes de decodificar (filtro de
        # warnings não serve: é global ao processo e os workers são threads).
        with Image.open(io.BytesIO(bruta)) as imagem:
            largura, altura = imagem.size
            if largura * altura > config.MAX_PIXELS:
                raise FotoIlegivel(MOTIVO_GRANDE)
            imagem.load()
            imagem = ImageOps.exif_transpose(imagem)
            if imagem.mode != "RGB":
                imagem = imagem.convert("RGB")
            imagem.thumbnail((config.LADO_MAX_PX, config.LADO_MAX_PX), Image.Resampling.LANCZOS)
            saida = io.BytesIO()
            # Sem exif= nem icc_profile=, e sem o info original (o JPEG copiaria o comentário
            # COM): nada dos metadados da foto enviada vai para o arquivo.
            imagem.info = {}
            imagem.save(saida, "JPEG", quality=config.QUALIDADE_JPEG, optimize=True)
            return saida.getvalue()
    except FotoIlegivel:
        raise
    except Image.DecompressionBombError:
        raise FotoIlegivel(MOTIVO_GRANDE) from None
    except (OSError, SyntaxError, ValueError, Image.UnidentifiedImageError):
        raise FotoIlegivel(MOTIVO_ILEGIVEL) from None


def chave_final(registro_id: uuid.UUID, recebido_em: datetime) -> str:
    return f"registros/{recebido_em:%Y}/{recebido_em:%m}/{registro_id}.jpg"


def _pegar(pool) -> Tarefa | None:
    with pool.connection() as conn:
        linha = conn.execute(_SQL_PEGAR, {"prazo": config.PRAZO_TAREFA_S}).fetchone()
    return Tarefa(*linha) if linha else None


def _dados_registro(pool, registro_id):
    with pool.connection() as conn:
        return conn.execute(
            "SELECT foto_chave, autor_id, celula_publica, capturado_em, recebido_em"
            " FROM registro WHERE id = %s",
            (registro_id,),
        ).fetchone()


def _ainda_minha(conn, tarefa: Tarefa) -> bool:
    """Trava a linha da fila e confere que esta tomada ainda é a dona (prazo não foi renovado)."""
    linha = conn.execute(
        "SELECT estado, disponivel_em FROM fila_compressao WHERE registro_id = %s FOR UPDATE",
        (tarefa.registro_id,),
    ).fetchone()
    return linha is not None and linha[0] == "em_andamento" and linha[1] == tarefa.prazo


def _saida(conn, tipo: str, destino: str, corpo: dict) -> None:
    conn.execute(
        "INSERT INTO saida (tipo, destino, corpo) VALUES (%s, %s, %s)",
        (tipo, destino, json.dumps(corpo, default=str)),
    )


def _concluir(pool, tarefa, chave_bruta, chave_nova, autor_id, celula, capturado_em) -> bool:
    with pool.connection() as conn, conn.transaction():
        if not _ainda_minha(conn, tarefa):
            return False
        conn.execute(
            "UPDATE registro SET foto_chave = %s, status = 'processando' WHERE id = %s",
            (chave_nova, tarefa.registro_id),
        )
        conn.execute(
            "UPDATE fila_compressao SET estado = 'concluida', atualizada_em = now()"
            " WHERE registro_id = %s",
            (tarefa.registro_id,),
        )
        _saida(
            conn,
            "tarefa_identificacao",
            "identificacao",
            {
                "registro_id": str(tarefa.registro_id),
                "autor_id": str(autor_id),
                "celula_publica": celula,
                "capturado_em": capturado_em.isoformat(),
            },
        )
        _saida(conn, "apagar_objeto", "s3", {"chave": chave_bruta})
    return True


def _rejeitar(pool, tarefa, motivo: str, chave_bruta: str) -> None:
    with pool.connection() as conn, conn.transaction():
        if not _ainda_minha(conn, tarefa):
            return
        conn.execute(
            "UPDATE registro SET status = 'rejeitado', motivo = %s WHERE id = %s",
            (motivo, tarefa.registro_id),
        )
        conn.execute(
            "UPDATE fila_compressao SET estado = 'falhou', atualizada_em = now()"
            " WHERE registro_id = %s",
            (tarefa.registro_id,),
        )
        _saida(conn, "apagar_objeto", "s3", {"chave": chave_bruta})


def _reagendar(pool, tarefa) -> None:
    espera = config.ESPERAS_S[min(tarefa.tentativas, len(config.ESPERAS_S) - 1)]
    espera += random.uniform(0, espera / 2)
    with pool.connection() as conn, conn.transaction():
        if not _ainda_minha(conn, tarefa):
            return
        conn.execute(
            "UPDATE fila_compressao SET estado = 'pendente', tentativas = tentativas + 1,"
            " disponivel_em = now() + make_interval(secs => %s), atualizada_em = now()"
            " WHERE registro_id = %s",
            (espera, tarefa.registro_id),
        )


def processar_um(pool, fotos: Armazenamento) -> bool:
    """Processa uma tarefa. Devolve False quando a fila não tem tarefa disponível."""
    tarefa = _pegar(pool)
    if tarefa is None:
        return False
    dados = _dados_registro(pool, tarefa.registro_id)
    if dados is None:  # registro apagado entre a tomada e a leitura: a cascata leva a tarefa
        return True
    chave_bruta, autor_id, celula, capturado_em, recebido_em = dados
    if tarefa.tentativas >= config.TENTATIVAS_MAX:
        log.warning("registro %s esgotou as tentativas (worker interrompido)", tarefa.registro_id)
        _rejeitar(pool, tarefa, MOTIVO_FALHA, chave_bruta)
        return True
    try:
        bruta = fotos.ler(chave_bruta)
        final = comprimir(bruta)
        chave_nova = chave_final(tarefa.registro_id, recebido_em)
        fotos.gravar(chave_nova, final, "image/jpeg")
    except FotoIlegivel as erro:
        log.info("foto ilegível no registro %s", tarefa.registro_id)
        _rejeitar(pool, tarefa, erro.motivo, chave_bruta)
        return True
    except Exception:
        log.exception("falha temporária ao comprimir o registro %s", tarefa.registro_id)
        if tarefa.tentativas + 1 >= config.TENTATIVAS_MAX:
            _rejeitar(pool, tarefa, MOTIVO_FALHA, chave_bruta)
        else:
            _reagendar(pool, tarefa)
        return True

    try:
        aplicado = _concluir(pool, tarefa, chave_bruta, chave_nova, autor_id, celula, capturado_em)
    except Exception:
        log.exception("falha ao concluir o registro %s", tarefa.registro_id)
        aplicado = False
    if not aplicado:
        # Outra tomada assumiu a tarefa: ela grava a mesma chave, então o objeto fica.
        # Só com o registro apagado a versão gravada aqui sobra e é removida.
        try:
            if _dados_registro(pool, tarefa.registro_id) is None:
                fotos.remover(chave_nova)
        except Exception:
            log.warning("versão final não removida: %s", chave_nova)
    return True
