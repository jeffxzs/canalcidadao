from io import BytesIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse
from PIL import Image
from PIL.PngImagePlugin import PngInfo

from .models import Anexo, Bairro, Categoria, Denuncia


class DenunciaAnonimaTests(TestCase):
    def setUp(self):
        bairro = Bairro.objects.create(nome='Centro', descricao='Bairro central')
        categoria = Categoria.objects.create(
            nome='Iluminação', descricao='Luzes públicas', icone='luz', cor='azul',
        )
        self.envio = reverse('denuncia_anonima')
        self.consulta = reverse('denuncia_consulta')
        formulario = self.client.get(self.envio).context['form']
        self.dados = {
            'descricao': 'Poste apagado há três dias',
            'endereco': 'Rua das Flores',
            'bairro': bairro.pk,
            'categoria': categoria.pk,
            'envio': formulario['envio'].value(),
        }

    def test_envia_sem_conta_e_consulta_status_atual(self):
        comprovante = self.client.post(self.envio, {
            **self.dados, 'usuario': 1, 'anonima': 'false', 'status': 'Resolvida',
        })
        denuncia = Denuncia.objects.get()
        self.assertIsNone(denuncia.usuario_id)
        self.assertTrue(denuncia.anonima)
        self.assertEqual(denuncia.status, 'Recebida')
        self.assertContains(comprovante, denuncia.protocolo)
        self.assertIn('no-store', comprovante['Cache-Control'])

        denuncia.status = 'Em análise'
        denuncia.save(update_fields=['status'])
        resultado = self.client.post(self.consulta, {
            'protocolo': f' {str(denuncia.protocolo).upper()} ',
        })
        self.assertContains(resultado, 'Em análise')
        self.assertNotContains(resultado, self.dados['descricao'])
        self.assertNotContains(resultado, self.dados['endereco'])
        self.assertIn('no-store', resultado['Cache-Control'])

    def test_reenvio_mantem_a_mesma_denuncia(self):
        self.client.post(self.envio, self.dados)
        comprovante = self.client.post(self.envio, {**self.dados, 'descricao': 'Alterada'})
        denuncia = Denuncia.objects.get()
        self.assertEqual(denuncia.descricao, self.dados['descricao'])
        self.assertContains(comprovante, denuncia.protocolo)

    def test_envio_invalido_nao_cria_denuncia(self):
        resposta = self.client.post(self.envio, {**self.dados, 'descricao': ' '})
        self.assertTrue(resposta.context['form'].has_error('descricao'))
        assinatura_invalida = self.client.post(self.envio, {**self.dados, 'envio': 'invalido'})
        self.assertTrue(assinatura_invalida.context['form'].has_error('envio'))
        self.assertFalse(Denuncia.objects.exists())

    def test_consulta_com_protocolo_invalido_ou_desconhecido(self):
        invalido = self.client.post(self.consulta, {'protocolo': 'inválido'})
        self.assertTrue(invalido.context['form'].has_error('protocolo'))
        desconhecido = self.client.post(self.consulta, {
            'protocolo': '6489b88a-ef91-422e-92aa-9b4fbee89089',
        })
        self.assertContains(desconhecido, 'Protocolo não encontrado.')

    def foto_png(self):
        metadados = PngInfo()
        metadados.add_text('Author', 'Informação privada')
        arquivo = BytesIO()
        Image.new('RGB', (12, 12), 'blue').save(arquivo, format='PNG', pnginfo=metadados)
        return SimpleUploadedFile('nome-original.png', arquivo.getvalue(), 'image/png')

    def test_foto_e_limpa_e_reenvio_nao_duplica(self):
        self.client.post(self.envio, {**self.dados, 'foto': self.foto_png()})
        self.client.post(self.envio, {**self.dados, 'foto': self.foto_png()})
        anexo = Anexo.objects.get()
        self.assertEqual(anexo.nome_arquivo, 'foto-da-ocorrencia.png')
        with Image.open(BytesIO(anexo.conteudo)) as foto:
            self.assertEqual(foto.getpixel((0, 0)), (0, 0, 255, 255))
            self.assertNotIn('Author', foto.info)

        consulta = self.client.post(self.consulta, {'protocolo': str(anexo.denuncia.protocolo)})
        self.assertNotContains(consulta, anexo.nome_arquivo)

    def test_foto_invalida_ou_grande_nao_grava_denuncia(self):
        for arquivo in (
            SimpleUploadedFile('falsa.png', b'isto nao e uma imagem', 'image/png'),
            SimpleUploadedFile('grande.png', b'x' * (5 * 1024 * 1024 + 1), 'image/png'),
        ):
            with self.subTest(arquivo=arquivo.name):
                resposta = self.client.post(self.envio, {**self.dados, 'foto': arquivo})
                self.assertTrue(resposta.context['form'].has_error('foto'))
                self.assertFalse(Denuncia.objects.exists())

    def test_falha_ao_gravar_foto_desfaz_envio(self):
        with patch('core.models.Anexo.save', side_effect=IntegrityError):
            with self.assertRaises(IntegrityError):
                self.client.post(self.envio, {**self.dados, 'foto': self.foto_png()})
        self.assertFalse(Denuncia.objects.exists())

    def test_download_requer_acesso_administrativo_a_denuncia(self):
        self.client.post(self.envio, {**self.dados, 'foto': self.foto_png()})
        anexo = Anexo.objects.get()
        download = reverse('admin:core_denuncia_baixar_foto', args=[anexo.denuncia_id, anexo.pk])
        self.assertEqual(self.client.get(download).status_code, 302)
        equipe = get_user_model().objects.create_user(username='equipe', is_staff=True)
        self.client.force_login(equipe)
        self.assertEqual(self.client.get(download).status_code, 403)

        equipe.user_permissions.add(Permission.objects.get(
            content_type__app_label='core', codename='view_denuncia',
        ))
        painel = self.client.get(reverse('admin:core_denuncia_change', args=[anexo.denuncia_id]))
        self.assertContains(painel, download)
        resposta = self.client.get(download)
        self.assertEqual(resposta.status_code, 200)
        self.assertIn('attachment;', resposta['Content-Disposition'])
        self.assertIn('no-store', resposta['Cache-Control'])
        self.assertEqual(b''.join(resposta.streaming_content), anexo.conteudo)
