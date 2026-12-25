"""Gera o QR do protocolo em memória, sem endpoint de imagem."""
from base64 import b64encode
from io import BytesIO
from uuid import UUID

from django.utils.functional import lazy
from PIL import Image
from reportlab.graphics.barcode.qr import QrCodeWidget


def _qr_png(protocolo):
    matriz = QrCodeWidget(str(UUID(str(protocolo)))).qr
    matriz.make()
    lado = matriz.getModuleCount()
    # A zona livre do QR ocupa quatro módulos de cada lado.
    imagem = Image.new('L', (lado + 8, lado + 8), 255)
    for y in range(lado):
        for x in range(lado):
            if matriz.isDark(y, x):
                imagem.putpixel((x + 4, y + 4), 0)
    dados = BytesIO()
    imagem.resize((imagem.width * 8,) * 2, Image.Resampling.NEAREST).save(dados, format='PNG')
    return b64encode(dados.getvalue()).decode('ascii')


qr_png = lazy(_qr_png, str)
