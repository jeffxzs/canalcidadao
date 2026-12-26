from io import BytesIO
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase
from PIL import Image

from .forms import RegistroDenunciaForm, limpar_foto


class FotosTests(SimpleTestCase):
    def arquivo(self, formato='PNG', **opcoes):
        saida = BytesIO()
        Image.new('RGB', (12, 8), 'green').save(saida, formato, **opcoes)
        return SimpleUploadedFile('origem', saida.getvalue())

    def test_png_sem_fim_nao_e_aceito(self):
        dados = self.arquivo().read()[:-12]
        for nome in ('foto-da-ocorrencia', 'foto-da-resolucao'):
            with self.subTest(nome=nome), self.assertRaises(ValidationError):
                limpar_foto(SimpleUploadedFile('incompleta.png', dados), nome)

    def test_orientacao_jpeg_sem_preservar_dados_da_camera(self):
        exif = Image.Exif()
        exif[274] = 6
        exif[315] = 'Autor de exemplo'
        resultado = limpar_foto(self.arquivo('JPEG', exif=exif), 'foto')
        with Image.open(BytesIO(resultado['conteudo'])) as foto:
            self.assertEqual(foto.size, (8, 12))
            self.assertFalse(foto.getexif())

    def test_interrompe_escrita_no_limite(self):
        foto = self.arquivo()
        gravacoes = []

        def gravar(imagem, destino, **kwargs):
            destino.write(b'x' * 100)
            destino.write(b'y')
            gravacoes.append('ultrapassou')

        with patch.object(RegistroDenunciaForm, 'LIMITE_FOTO_BYTES', 100), patch.object(
            Image.Image, 'save', gravar
        ), self.assertRaises(ValidationError):
            limpar_foto(foto, 'foto')
        self.assertEqual(gravacoes, [])

    def test_dimensoes_antes_da_decodificacao(self):
        foto = self.arquivo()
        with patch.object(RegistroDenunciaForm, 'LIMITE_FOTO_PIXELS', 95), patch(
            'core.forms.ImageOps.exif_transpose'
        ) as orientar, self.assertRaises(ValidationError):
            limpar_foto(foto, 'foto')
        orientar.assert_not_called()

    def test_png_animado_rejeitado(self):
        quadro = Image.new('RGB', (12, 8), 'blue')
        foto = self.arquivo(save_all=True, append_images=[quadro])
        with self.assertRaisesMessage(ValidationError, 'estática'):
            limpar_foto(foto, 'foto')
