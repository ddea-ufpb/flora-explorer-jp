"""Fotos no bucket S3 privado (QUESTIONARIO 3.4; SeaweedFS no Compose).

Só chaves de objeto circulam pelo sistema; URL, quando houver, é assinada e de curta duração
(plano 02-02). Este módulo nunca torna o bucket ou um objeto público.
"""

import io
import logging
from datetime import timedelta
from functools import lru_cache
from urllib.parse import urlsplit

import urllib3
from minio import Minio
from minio.error import S3Error

from . import config

log = logging.getLogger(__name__)


def _cliente(endpoint: str, acesso: str, segredo: str) -> Minio:
    partes = urlsplit(endpoint)
    if partes.scheme not in ("http", "https") or not partes.netloc:
        raise config.ConfiguracaoAusente("S3_ENDPOINT deve ser http(s)://host:porta")
    # Região fixa: evita a consulta de localização do bucket, que o SeaweedFS não precisa, e
    # deixa a assinatura de URL ser feita sem rede.
    return Minio(
        partes.netloc,
        access_key=acesso,
        secret_key=segredo,
        secure=partes.scheme == "https",
        region="us-east-1",
        # Prazo curto: um S3 travado não pode prender a requisição (nem o worker) por minutos.
        http_client=urllib3.PoolManager(
            timeout=urllib3.Timeout(connect=3, read=30),
            retries=urllib3.Retry(total=2, backoff_factor=0.2),
            maxsize=10,
        ),
    )


class Armazenamento:
    def __init__(
        self, endpoint: str, acesso: str, segredo: str, bucket: str, endpoint_publico: str = ""
    ):
        self.bucket = bucket
        self._cliente = _cliente(endpoint, acesso, segredo)
        # A assinatura inclui o host: a URL entregue a quem está fora da rede interna é assinada
        # com o endereço que essa pessoa alcança.
        self._assinador = (
            _cliente(endpoint_publico, acesso, segredo)
            if endpoint_publico and endpoint_publico != endpoint
            else self._cliente
        )

    def ler(self, chave: str) -> bytes:
        resposta = self._cliente.get_object(self.bucket, chave)
        try:
            return resposta.read()
        finally:
            resposta.close()
            resposta.release_conn()

    def url_assinada(
        self, chave: str, validade_s: int = config.VALIDADE_URL_FOTO_S, publica: bool = True
    ) -> str:
        """URL assinada; `publica` usa S3_ENDPOINT_PUBLICO (navegador), senão o endpoint interno
        (outro módulo na mesma rede)."""
        assinador = self._assinador if publica else self._cliente
        return assinador.presigned_get_object(
            self.bucket, chave, expires=timedelta(seconds=validade_s)
        )

    def gravar(self, chave: str, dados: bytes, tipo: str) -> None:
        self._cliente.put_object(
            self.bucket, chave, io.BytesIO(dados), len(dados), content_type=tipo
        )

    def remover(self, chave: str) -> None:
        """Remove o objeto; chave inexistente não é erro (S3 responde sucesso)."""
        self._cliente.remove_object(self.bucket, chave)

    def existe(self, chave: str) -> bool:
        try:
            self._cliente.stat_object(self.bucket, chave)
        except S3Error as erro:
            if erro.code in ("NoSuchKey", "NoSuchObject", "NotFound"):
                return False
            raise
        return True


@lru_cache(maxsize=1)
def padrao() -> Armazenamento:
    cfg = config.carregar()
    return Armazenamento(
        cfg.s3_endpoint,
        cfg.s3_acesso,
        cfg.s3_segredo,
        cfg.fotos_bucket,
        endpoint_publico=config.s3_endpoint_publico(),
    )
