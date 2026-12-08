"""Fotos mínimas para os testes: só os bytes iniciais que o detector de formato confere.

A compressão (plano 02-02) vai exigir imagens decodificáveis; aqui basta o cabeçalho.
"""

JPEG = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00" + b"\x00" * 64
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
WEBP = b"RIFF\x40\x00\x00\x00WEBPVP8 " + b"\x00" * 64
HEIC = b"\x00\x00\x00\x18ftypheic\x00\x00\x00\x00mif1heic" + b"\x00" * 64
TEXTO = b"isto nao e uma imagem, mas tem nome .jpg"
