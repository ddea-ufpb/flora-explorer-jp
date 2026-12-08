"""Falhas de dependência e casos de borda apontados no /code-review do 02-01."""

import uuid

import pytest
from fotos_teste import JPEG
from psycopg_pool import PoolTimeout
from test_envio import campos, enviar, problema

from flora_captura import armazenamento, banco, registros


def _multipart_em_blocos(cabecalhos_campos: dict, tamanho_foto: int, fronteira: str):
    """Corpo multipart gerado aos poucos: o httpx manda chunked, sem Content-Length."""

    def gerar():
        for nome, valor in cabecalhos_campos.items():
            yield (
                f'--{fronteira}\r\nContent-Disposition: form-data; name="{nome}"\r\n\r\n{valor}\r\n'
            ).encode()
        yield (
            f'--{fronteira}\r\nContent-Disposition: form-data; name="foto";'
            ' filename="a.jpg"\r\nContent-Type: image/jpeg\r\n\r\n'
        ).encode()
        yield JPEG
        bloco = b"\x00" * (1024 * 1024)
        enviado = len(JPEG)
        while enviado < tamanho_foto:
            yield bloco
            enviado += len(bloco)
        yield f"\r\n--{fronteira}--\r\n".encode()

    return gerar()


def test_corpo_chunked_acima_do_limite_da_413(cliente, autores, contar) -> None:
    autor, cab = autores()
    fronteira = "fronteira-teste"
    r = cliente.post(
        "/registros",
        headers={**cab, "Content-Type": f"multipart/form-data; boundary={fronteira}"},
        content=_multipart_em_blocos(campos(), 14 * 1024 * 1024, fronteira),
    )
    problema(r, 413)
    assert contar("SELECT count(*) FROM captura.registro WHERE autor_id = %s", (autor,)) == 0


def test_banco_fora_do_ar_da_503_problem_json(cliente, autores, monkeypatch) -> None:
    _, cab = autores()

    def sem_banco():
        raise PoolTimeout("sem conexão")

    monkeypatch.setattr(banco, "pool", sem_banco)
    problema(enviar(cliente, cab), 503)
    problema(cliente.get(f"/registros/{uuid.uuid4()}", headers=cab), 503)


def test_s3_fora_do_ar_da_503_sem_registro(cliente, autores, contar, monkeypatch) -> None:
    autor, cab = autores()

    def falha(*_):
        raise ConnectionError("S3 fora do ar")

    monkeypatch.setattr(armazenamento.Armazenamento, "gravar", falha)
    problema(enviar(cliente, cab), 503)
    assert contar("SELECT count(*) FROM captura.registro WHERE autor_id = %s", (autor,)) == 0


def _chaves_gravadas(monkeypatch) -> list[str]:
    chaves: list[str] = []
    original = armazenamento.Armazenamento.gravar

    def gravar(self, chave, dados, tipo):
        chaves.append(chave)
        original(self, chave, dados, tipo)

    monkeypatch.setattr(armazenamento.Armazenamento, "gravar", gravar)
    return chaves


def test_falha_no_insert_remove_a_foto_quando_o_registro_nao_existe(
    cliente, autores, fotos, monkeypatch
) -> None:
    _, cab = autores()
    chaves = _chaves_gravadas(monkeypatch)
    monkeypatch.setattr(registros, "_SQL_INSERIR", "SELECT erro_proposital()")
    problema(enviar(cliente, cab), 503)
    assert len(chaves) == 1
    assert not fotos.existe(chaves[0])


def test_falha_no_commit_sem_certeza_mantem_a_foto(cliente, autores, fotos, monkeypatch) -> None:
    _, cab = autores()
    chaves = _chaves_gravadas(monkeypatch)
    monkeypatch.setattr(registros, "_SQL_INSERIR", "SELECT erro_proposital()")
    monkeypatch.setattr(registros, "_registro_existe", lambda _id: None)
    problema(enviar(cliente, cab), 503)
    assert fotos.existe(chaves[0])  # órfão aceitável; registro sem foto não
    fotos.remover(chaves[0])


def test_reenvio_concorrente_nao_deixa_foto_orfa(cliente, autores, fotos, monkeypatch) -> None:
    autor, cab = autores()
    client = uuid.uuid4()
    primeiro = enviar(cliente, cab, client_uuid=client)
    assert primeiro.status_code == 202
    chaves = _chaves_gravadas(monkeypatch)
    # Simula o perdedor da corrida: passa da checagem inicial e bate no UNIQUE.
    monkeypatch.setattr(registros, "_existente", _so_na_segunda(registros._existente))
    segundo = enviar(cliente, cab, client_uuid=client)
    assert segundo.status_code == 200
    assert segundo.json()["registro_id"] == primeiro.json()["registro_id"]
    assert len(chaves) == 1 and not fotos.existe(chaves[0])


def _so_na_segunda(funcao):
    chamadas = {"n": 0}

    def envolvida(*args):
        chamadas["n"] += 1
        return None if chamadas["n"] == 1 else funcao(*args)

    return envolvida


@pytest.mark.parametrize("variavel", ["SESSAO_SEGREDO"])
def test_configuracao_ausente_da_503_problem_json(cliente, monkeypatch, variavel) -> None:
    monkeypatch.delenv(variavel)
    problema(cliente.post("/sessao"), 503)
