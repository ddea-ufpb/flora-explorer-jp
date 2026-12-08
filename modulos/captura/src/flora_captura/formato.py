"""Formato da foto pelos bytes iniciais, nunca pela extensão nem pelo Content-Type.

QUESTIONARIO 3.1.
"""

TIPOS = {
    "jpeg": "image/jpeg",
    "png": "image/png",
    "webp": "image/webp",
    "heic": "image/heic",
}

# HEIC (codec HEVC). As marcas genéricas mif1/msf1 também cobrem AVIF e outros codecs: com elas,
# só vale se a lista de marcas compatíveis tiver uma marca HEVC.
_MARCAS_HEVC = {b"heic", b"heix", b"hevc", b"hevx", b"heim", b"heis"}
_MARCAS_GENERICAS = {b"mif1", b"msf1"}

BYTES_NECESSARIOS = 64


def detectar(cabecalho: bytes) -> str | None:
    """Devolve 'jpeg', 'png', 'webp' ou 'heic', ou None para qualquer outra coisa."""
    if cabecalho.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if cabecalho.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if len(cabecalho) >= 12 and cabecalho[:4] == b"RIFF" and cabecalho[8:12] == b"WEBP":
        return "webp"
    # ISO BMFF: tamanho da caixa (4 bytes), 'ftyp', marca principal (4), versão (4), compatíveis.
    if len(cabecalho) >= 12 and cabecalho[4:8] == b"ftyp":
        principal = cabecalho[8:12]
        if principal in _MARCAS_HEVC:
            return "heic"
        if principal in _MARCAS_GENERICAS:
            fim = min(int.from_bytes(cabecalho[:4], "big"), len(cabecalho))
            compativeis = {cabecalho[k : k + 4] for k in range(16, fim - 3, 4)}
            if compativeis & _MARCAS_HEVC:
                return "heic"
    return None
