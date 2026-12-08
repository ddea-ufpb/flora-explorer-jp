"""Envio e consulta de registro (CONTRATOS C2).

POST /registros: valida, guarda a foto bruta no bucket privado e cria o registro e a tarefa de
compressão numa transação. A coordenada precisa entra aqui e não sai por nenhuma resposta.
"""

import json
import logging
import math
import uuid
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel

from . import armazenamento, banco, compressao, config, formato, saida
from .problemas import Problema
from .sessao import autor_atual

log = logging.getLogger(__name__)

router = APIRouter()

BLOCO = 1024 * 1024

MSG_PRECISAO = (
    "A localização está imprecisa demais (precisão acima de 100 m ou não informada). "
    "Vá para céu aberto e tente de novo."
)
MSG_FORA_JP = "O registro está fora do município de João Pessoa e não pode ser aceito."
MSG_FUTURO = "A data da foto está no futuro. Confira o relógio do aparelho."
MSG_FORMATO = "Formato de foto não aceito. Envie JPEG, PNG, WebP ou HEIC."
MSG_TAMANHO = "A foto passa de 12 MB."

_SQL_LOCAL = """
SELECT
  ST_Contains(l.geom, q.p) AS dentro,
  '31985:' || floor(ST_X(r.t) / 250)::bigint || ':' || floor(ST_Y(r.t) / 250)::bigint AS celula,
  CASE
    WHEN %(exif_lat)s::float8 IS NULL THEN false
    ELSE ST_DistanceSphere(
      q.p, ST_SetSRID(ST_MakePoint(%(exif_lon)s::float8, %(exif_lat)s::float8), 4326)
    ) > %(limite_exif)s
  END AS divergencia
FROM limite_municipal l
CROSS JOIN LATERAL (
  SELECT ST_SetSRID(ST_MakePoint(%(lon)s::float8, %(lat)s::float8), 4326) AS p
) q
CROSS JOIN LATERAL (SELECT ST_Transform(q.p, 31985) AS t) r
WHERE l.codigo_ibge = %(codigo)s
"""

_SQL_INSERIR = """
INSERT INTO registro (id, autor_id, client_uuid, foto_chave, latitude, longitude, precisao_m,
                      celula_publica, capturado_em, divergencia_exif)
VALUES (%(id)s, %(autor)s, %(client)s, %(chave)s, %(lat)s, %(lon)s, %(precisao)s,
        %(celula)s, %(capturado)s, %(divergencia)s)
ON CONFLICT (autor_id, client_uuid) DO NOTHING
RETURNING id
"""


class RegistroAceito(BaseModel):
    registro_id: uuid.UUID
    status: str


class RegistroConsulta(BaseModel):
    registro_id: uuid.UUID
    status: str
    celula_publica: str
    capturado_em: datetime
    motivo: str | None = None
    identificacao: dict | None = None
    foto_url: str | None = None


def _existente(autor: uuid.UUID, client_uuid: uuid.UUID) -> RegistroAceito | None:
    with banco.pool().connection() as conn:
        linha = conn.execute(
            "SELECT id, status FROM registro WHERE autor_id = %s AND client_uuid = %s",
            (autor, client_uuid),
        ).fetchone()
    return RegistroAceito(registro_id=linha[0], status=linha[1]) if linha else None


async def _ler_foto(foto: UploadFile) -> tuple[bytes, str]:
    """Lê em blocos e para ao passar de 12 MB; confere o formato pelos bytes iniciais."""
    partes: list[bytes] = []
    total = 0
    while bloco := await foto.read(BLOCO):
        total += len(bloco)
        if total > config.TAMANHO_MAX_FOTO:
            raise Problema(413, MSG_TAMANHO)
        partes.append(bloco)
    dados = b"".join(partes)
    tipo = formato.detectar(dados[: formato.BYTES_NECESSARIOS])
    if tipo is None:
        raise Problema(415, MSG_FORMATO)
    return dados, formato.TIPOS[tipo]


def _validar_campos(
    latitude: float,
    longitude: float,
    precisao_m: float | None,
    capturado_em: datetime,
    exif_lat: float | None,
    exif_lon: float | None,
) -> None:
    numeros = [latitude, longitude] + [v for v in (precisao_m, exif_lat, exif_lon) if v is not None]
    if not all(math.isfinite(v) for v in numeros):
        raise Problema(422, "Coordenadas e precisão precisam ser números finitos.")
    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        raise Problema(422, "Coordenada fora do intervalo válido.")
    if precisao_m is None or precisao_m < 0 or precisao_m > config.PRECISAO_MAX_M:
        raise Problema(422, MSG_PRECISAO)
    if capturado_em.tzinfo is None:
        raise Problema(422, "capturado_em precisa de fuso horário (ISO 8601 com offset).")
    limite = datetime.now(UTC) + timedelta(seconds=config.TOLERANCIA_FUTURO_S)
    if capturado_em > limite:
        raise Problema(422, MSG_FUTURO)
    if (exif_lat is None) != (exif_lon is None):
        raise Problema(422, "Envie exif_lat e exif_lon juntos, ou nenhum dos dois.")
    if exif_lat is not None and not (-90 <= exif_lat <= 90 and -180 <= exif_lon <= 180):
        raise Problema(422, "Coordenada do EXIF fora do intervalo válido.")


@router.post(
    "/registros",
    status_code=202,
    response_model=RegistroAceito,
    responses={200: {"model": RegistroAceito, "description": "Reenvio do mesmo client_uuid"}},
)
async def enviar_registro(
    autor: Annotated[uuid.UUID, Depends(autor_atual)],
    client_uuid: Annotated[uuid.UUID, Form()],
    foto: Annotated[UploadFile, File()],
    latitude: Annotated[float, Form()],
    longitude: Annotated[float, Form()],
    capturado_em: Annotated[datetime, Form()],
    precisao_m: Annotated[float | None, Form()] = None,
    exif_lat: Annotated[float | None, Form()] = None,
    exif_lon: Annotated[float | None, Form()] = None,
):
    # Banco e S3 são síncronos: rodam no pool de threads para não travar o laço de eventos.
    if ja := await run_in_threadpool(_existente, autor, client_uuid):
        return JSONResponse(ja.model_dump(mode="json"), status_code=200)

    _validar_campos(latitude, longitude, precisao_m, capturado_em, exif_lat, exif_lon)
    dados, tipo = await _ler_foto(foto)
    return await run_in_threadpool(
        _gravar,
        autor,
        client_uuid,
        dados,
        tipo,
        latitude,
        longitude,
        precisao_m,
        capturado_em,
        exif_lat,
        exif_lon,
    )


def _local(latitude, longitude, exif_lat, exif_lon):
    """Confere o limite municipal e calcula célula e divergência do EXIF (só leitura)."""
    with banco.pool().connection() as conn:
        local = conn.execute(
            _SQL_LOCAL,
            {
                "lat": latitude,
                "lon": longitude,
                "exif_lat": exif_lat,
                "exif_lon": exif_lon,
                "limite_exif": config.DIVERGENCIA_EXIF_M,
                "codigo": config.CODIGO_IBGE_JP,
            },
        ).fetchone()
    if local is None:
        raise Problema(503, "Limite municipal não carregado.")
    return local


def _registro_existe(registro_id: uuid.UUID) -> bool | None:
    """True/False se deu para conferir; None se o banco não respondeu."""
    try:
        with banco.pool().connection() as conn:
            return (
                conn.execute("SELECT 1 FROM registro WHERE id = %s", (registro_id,)).fetchone()
                is not None
            )
    except Exception:
        return None


def _gravar(
    autor,
    client_uuid,
    dados,
    tipo,
    latitude,
    longitude,
    precisao_m,
    capturado_em,
    exif_lat,
    exif_lon,
):
    dentro, celula, divergencia = _local(latitude, longitude, exif_lat, exif_lon)
    if not dentro:
        raise Problema(422, MSG_FORA_JP)

    registro_id = uuid.uuid4()
    chave = f"brutas/{registro_id}"
    fotos = armazenamento.padrao()

    # A foto sobe antes da transação: o S3 não segura conexão do pool nem trava de índice.
    # Registro sem foto não pode existir; objeto órfão pode (e é removido quando dá).
    try:
        fotos.gravar(chave, dados, tipo)
    except Exception:
        log.exception("falha ao gravar a foto no S3")
        _remover_orfao(fotos, chave)  # o servidor pode ter guardado mesmo com erro na resposta
        raise Problema(503, "Não foi possível guardar a foto agora; tente de novo.") from None

    try:
        with banco.pool().connection() as conn, conn.transaction():
            inserido = conn.execute(
                _SQL_INSERIR,
                {
                    "id": registro_id,
                    "autor": autor,
                    "client": client_uuid,
                    "chave": chave,
                    "lat": latitude,
                    "lon": longitude,
                    "precisao": precisao_m,
                    "celula": celula,
                    "capturado": capturado_em,
                    "divergencia": divergencia,
                },
            ).fetchone()
            if inserido is None:
                # Outro envio com o mesmo client_uuid venceu a corrida: devolve o registro dele.
                raise _Reenvio()
            conn.execute("INSERT INTO fila_compressao (registro_id) VALUES (%s)", (registro_id,))
    except _Reenvio:
        _remover_orfao(fotos, chave)
        ja = _existente(autor, client_uuid)
        if ja is None:
            raise Problema(503, "Conflito de envio; tente de novo.") from None
        return JSONResponse(ja.model_dump(mode="json"), status_code=200)
    except Exception:
        log.exception("falha ao gravar registro")
        # Erro no COMMIT não diz se ele aconteceu: só apaga a foto se o registro com certeza
        # não existe. Na dúvida, fica um objeto órfão, nunca um registro sem foto.
        if _registro_existe(registro_id) is False:
            _remover_orfao(fotos, chave)
        raise Problema(503, "Não foi possível guardar o registro agora; tente de novo.") from None
    return JSONResponse(
        RegistroAceito(registro_id=registro_id, status="recebido").model_dump(mode="json"),
        status_code=202,
    )


class _Reenvio(Exception):
    pass


def _remover_orfao(fotos: armazenamento.Armazenamento, chave: str) -> None:
    try:
        fotos.remover(chave)
    except Exception:
        log.warning("objeto órfão não removido: %s", chave)


class Identificacao(BaseModel):
    resultado: str
    especie_id: int | None
    nome_sugerido: str | None
    confianca: float | None


_SQL_CONSULTA = """
SELECT r.id, r.status, r.celula_publica, r.capturado_em, r.foto_chave, r.motivo,
       i.resultado, i.especie_id, i.nome_sugerido, i.confianca
FROM registro r
LEFT JOIN resultado_identificacao i ON i.registro_id = r.id
WHERE r.id = %s AND r.autor_id = %s
"""


@router.get("/registros/{registro_id}", response_model=RegistroConsulta)
def consultar_registro(
    registro_id: uuid.UUID,
    autor: Annotated[uuid.UUID, Depends(autor_atual)],
) -> RegistroConsulta:
    with banco.pool().connection() as conn:
        linha = conn.execute(_SQL_CONSULTA, (registro_id, autor)).fetchone()
    if linha is None:
        # 404 também para registro de outro autor: não revela que ele existe.
        raise Problema(404, "Registro não encontrado.")
    rid, status, celula, capturado, chave, motivo, resultado, especie, nome, confianca = linha
    identificacao = None
    if resultado is not None:
        identificacao = Identificacao(
            resultado=resultado,
            especie_id=especie,
            nome_sugerido=nome,
            confianca=float(confianca) if confianca is not None else None,
        ).model_dump()
    # Só a versão comprimida e sem EXIF é entregue; a bruta nunca sai do bucket.
    foto_url = (
        armazenamento.padrao().url_assinada(chave) if chave.startswith("registros/") else None
    )
    return RegistroConsulta(
        registro_id=rid,
        status=status,
        celula_publica=celula,
        capturado_em=capturado,
        motivo=motivo,
        identificacao=identificacao,
        foto_url=foto_url,
    )


def _apagar(registro_id: uuid.UUID, autor: uuid.UUID) -> bool:
    with banco.pool().connection() as conn, conn.transaction():
        # Mesma ordem de travas dos workers de compressão (fila, depois registro): sem ela, o
        # DELETE em cascata e a conclusão da compressão podem entrar em deadlock.
        conn.execute(
            "SELECT 1 FROM fila_compressao WHERE registro_id = %s FOR UPDATE", (registro_id,)
        )
        linha = conn.execute(
            "SELECT foto_chave, recebido_em FROM registro"
            " WHERE id = %s AND autor_id = %s FOR UPDATE",
            (registro_id, autor),
        ).fetchone()
        if linha is None:
            return False
        chave, recebido_em = linha
        # A bruta pode ainda existir (remoção pendente na saída) e a final pode já ter sido
        # gravada por um worker em curso: as duas chaves são removidas. Remover chave ausente
        # não é erro.
        chaves = {chave, f"brutas/{registro_id}", compressao.chave_final(registro_id, recebido_em)}
        for c in sorted(chaves):
            conn.execute(
                "INSERT INTO saida (tipo, destino, corpo) VALUES ('apagar_objeto', 's3', %s)",
                (json.dumps({"chave": c}),),
            )
        saida.publicar_evento(
            conn, "registro.apagado", {"registro_id": str(registro_id), "autor_id": str(autor)}
        )
        conn.execute("DELETE FROM registro WHERE id = %s", (registro_id,))
    return True


@router.delete("/registros/{registro_id}", status_code=204)
async def apagar_registro(
    registro_id: uuid.UUID,
    autor: Annotated[uuid.UUID, Depends(autor_atual)],
) -> Response:
    """Apaga registro, coordenada, resultado e fotos (QUESTIONARIO 2.6) e publica E3."""
    if not await run_in_threadpool(_apagar, registro_id, autor):
        raise Problema(404, "Registro não encontrado.")
    return Response(status_code=204)
