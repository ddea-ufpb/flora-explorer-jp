import pytest
from fotos_teste import HEIC, JPEG, PNG, TEXTO, WEBP

from flora_captura.formato import detectar


@pytest.mark.parametrize(
    ("dados", "esperado"),
    [(JPEG, "jpeg"), (PNG, "png"), (WEBP, "webp"), (HEIC, "heic")],
    ids=["jpeg", "png", "webp", "heic"],
)
def test_formatos_aceitos(dados, esperado) -> None:
    assert detectar(dados[:16]) == esperado


@pytest.mark.parametrize(
    "dados",
    [
        TEXTO,
        b"",
        b"GIF89a" + b"\x00" * 16,
        b"%PDF-1.7" + b"\x00" * 16,
        b"RIFF\x40\x00\x00\x00WAVEfmt ",
        b"\x00\x00\x00\x18ftypisom\x00\x00\x00\x00",
        b"\xff\xd8",
    ],
)
def test_outros_bytes_recusados(dados) -> None:
    assert detectar(dados[:16]) is None
