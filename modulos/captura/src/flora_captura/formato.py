"""Formato da foto pelos bytes iniciais, nunca pela extensão nem pelo Content-Type.

QUESTIONARIO 3.1.
"""

TIPOS = {
    "jpeg": "image/jpeg",
    "png": "image/png",
    "webp": "image/webp",
    "heic": "image/heic",
}

_MARCAS_HEIF = {b"heic", b"heix", b"hevc", b"hevx", b"heim", b"heis", b"mif1", b"msf1"}

BYTES_NECESSARIOS = 16


def detectar(cabecalho: bytes) -> str | None:
    """Devolve 'jpeg', 'png', 'webp' ou 'heic', ou None para qualquer outra coisa."""
    if cabecalho.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if cabecalho.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if len(cabecalho) >= 12 and cabecalho[:4] == b"RIFF" and cabecalho[8:12] == b"WEBP":
        return "webp"
    # ISO BMFF: tamanho da caixa (4 bytes), 'ftyp', marca principal (4 bytes).
    if len(cabecalho) >= 12 and cabecalho[4:8] == b"ftyp" and cabecalho[8:12] in _MARCAS_HEIF:
        return "heic"
    return None
