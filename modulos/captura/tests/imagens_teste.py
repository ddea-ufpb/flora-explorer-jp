"""Imagens decodificáveis geradas em memória para os testes de compressão (plano 02-02)."""

import io
import struct
import zlib

import pillow_heif
from PIL import Image

pillow_heif.register_heif_opener()


def _imagem(largura, altura):
    # Gradiente simples: comprime de forma realista e deixa a orientação visível.
    img = Image.new("RGB", (largura, altura), (30, 120, 40))
    img.paste((200, 50, 50), (0, 0, largura // 4, altura // 4))
    return img


def _salvar(img, formato, **opcoes) -> bytes:
    saida = io.BytesIO()
    img.save(saida, formato, **opcoes)
    return saida.getvalue()


def jpeg_com_gps(largura=3000, altura=2000) -> bytes:
    """JPEG com EXIF de GPS, marca da câmera e Orientation=6 (girar 90° no sentido horário)."""
    img = _imagem(largura, altura)
    exif = Image.Exif()
    exif[0x0112] = 6  # Orientation
    exif[0x010F] = "CameraTeste"  # Make
    exif[0x8825] = {  # GPSInfo
        1: "S",
        2: (7.0, 7.0, 10.0),
        3: "W",
        4: (34.0, 51.0, 47.0),
    }
    return _salvar(img, "JPEG", quality=90, exif=exif, comment=b"rua tal, 123")


def png(largura=2400, altura=1200) -> bytes:
    return _salvar(_imagem(largura, altura).convert("RGBA"), "PNG")


def webp(largura=1800, altura=1800) -> bytes:
    return _salvar(_imagem(largura, altura), "WEBP", quality=80)


def heic(largura=2000, altura=1500) -> bytes:
    return _salvar(_imagem(largura, altura), "HEIF", quality=80)


def jpeg_truncado() -> bytes:
    """Cabeçalho JPEG válido (passa no envio) e corpo cortado: não decodifica."""
    return jpeg_com_gps(800, 600)[:600]


def png_gigante(lado=20_000) -> bytes:
    """PNG que declara lado × lado pixels (400 MP) sem alocar a imagem."""

    def bloco(tipo, dados):
        return (
            struct.pack(">I", len(dados))
            + tipo
            + dados
            + struct.pack(">I", zlib.crc32(tipo + dados) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", lado, lado, 8, 2, 0, 0, 0)
    idat = zlib.compress(b"\x00" * 64)
    return b"\x89PNG\r\n\x1a\n" + bloco(b"IHDR", ihdr) + bloco(b"IDAT", idat) + bloco(b"IEND", b"")


def abrir(dados: bytes) -> Image.Image:
    img = Image.open(io.BytesIO(dados))
    img.load()
    return img
