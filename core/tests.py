from django.test import TestCase
from django.urls import reverse

from .models import Bairro, Categoria, Denuncia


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
