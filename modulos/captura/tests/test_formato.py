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


def _ftyp(principal: bytes, *compativeis: bytes) -> bytes:
    corpo = principal + b"\x00\x00\x00\x00" + b"".join(compativeis)
    return (8 + len(corpo)).to_bytes(4, "big") + b"ftyp" + corpo + b"\x00" * 32


def test_heif_generico_com_marca_hevc_aceito_como_heic() -> None:
    assert detectar(_ftyp(b"mif1", b"mif1", b"heic")[:64]) == "heic"


@pytest.mark.parametrize(
    "dados",
    [_ftyp(b"mif1", b"mif1", b"avif", b"miaf"), _ftyp(b"avif", b"avif", b"mif1"), _ftyp(b"msf1")],
    ids=["mif1-avif", "avif", "msf1-sem-compativeis"],
)
def test_heif_sem_hevc_recusado(dados) -> None:
    assert detectar(dados[:64]) is None
