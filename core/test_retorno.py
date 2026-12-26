from io import BytesIO
from unittest.mock import patch
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from PIL import Image

from .apoio_testes import sessao_equipe
from .models import Bairro, Categoria, Denuncia, Usuario


class RetornoTests(TestCase):
    def setUp(self):
        self.conta = get_user_model().objects.create_user('ana')
        self.titular = Usuario.objects.create(conta=self.conta, nome='Ana', tipo_usuario='Cidadão')
        self.d = Denuncia.objects.create(
            usuario=self.titular, protocolo=uuid4(), status='Resolvida', prioridade='Normal',
            bairro=Bairro.objects.get(nome='Tirol', municipio='Natal'),
            categoria=Categoria.objects.create(nome='Obras'), descricao='Sigilo', endereco='Via reservada')
        self.detalhe = reverse('minha_denuncia', args=[self.d.pk])
        self.client.force_login(self.conta)

    def test_retomada_apos_expiracao_sem_expor_o_relato(self):
        with patch('django.core.signing.time.time', return_value=1000):
            chave = self.client.get(self.detalhe).context['chave_retorno']
        resposta = self.client.post(reverse('retorno'), {'chave': chave, 'acao': 'avaliar', 'nota': 5})
        self.assertContains(resposta, reverse('denuncia_consulta'), status_code=400)
        self.assertContains(resposta, reverse('minhas_denuncias'), status_code=400)
        self.assertIn('no-store', resposta['Cache-Control'])
        for valor in (chave, str(self.d.protocolo), self.d.descricao, self.d.endereco):
            self.assertNotContains(resposta, valor, status_code=400)
        self.assertFalse(self.d.avaliacoes.exists())

    def test_retomada_apos_avaliacao_duplicada(self):
        chave = self.client.get(self.detalhe).context['chave_retorno']
        dados = {'chave': chave, 'acao': 'avaliar', 'nota': 4}
        self.client.post(reverse('retorno'), dados)
        resposta = self.client.post(reverse('retorno'), dados)
        self.assertContains(resposta, self.detalhe, status_code=409)
        self.assertEqual(self.d.avaliacoes.count(), 1)

    def test_retomada_anonima_nao_revela_identificadores(self):
        Denuncia.objects.filter(pk=self.d.pk).update(anonima=True, usuario=None)
        consulta = reverse('denuncia_consulta')
        chave = self.client.post(consulta, {'protocolo': self.d.protocolo}).context['chave_retorno']
        Denuncia.objects.filter(pk=self.d.pk).update(status='Em análise')
        resposta = self.client.post(reverse('retorno'), {'chave': chave, 'acao': 'avaliar', 'nota': 5})
        self.assertContains(resposta, consulta, status_code=409)
        for valor in (self.detalhe, str(self.d.protocolo), chave, self.d.descricao):
            self.assertNotContains(resposta, valor, status_code=409)

    def test_nota_unica_e_reabertura(self):
        acao = reverse('retorno')
        chave = self.client.get(self.detalhe).context['chave_retorno']
        for nota in [9, 4, 1]:
            self.client.post(acao, {'chave': chave, 'acao': 'avaliar', 'nota': nota})
        self.d.refresh_from_db()
        self.assertEqual(self.d.avaliacao, 4)
        self.assertEqual(self.d.avaliacoes.get().nota, 4)
        self.client.post(acao, {'chave': chave, 'acao': 'reabrir', 'motivo': 'persiste'})
        self.d.refresh_from_db()
        self.assertEqual(self.d.status, 'Em análise')
        self.assertIsNone(self.d.avaliacao)
        self.assertEqual(self.d.historicos.get().usuario_alteracao, self.titular)
        self.assertEqual(self.client.post(acao, {'chave': chave, 'acao': 'reabrir', 'motivo': 'persiste'}).status_code, 409)

    def test_outra_conta_nao_pode_avaliar(self):
        chave = self.client.get(self.detalhe).context['chave_retorno']
        self.client.force_login(get_user_model().objects.create_user('bia'))
        self.assertEqual(self.client.post(reverse('retorno'), {
            'chave': chave, 'acao': 'avaliar', 'nota': 5}).status_code, 404)

    def test_protocolo_anonimo(self):
        Denuncia.objects.filter(pk=self.d.pk).update(anonima=True, usuario=None)
        resposta = self.client.post(reverse('denuncia_consulta'), {'protocolo': self.d.protocolo})
        self.assertNotContains(resposta, 'Sigilo')
        self.assertNotContains(resposta, str(self.d.protocolo))
        chave = resposta.context['chave_retorno']
        self.client.post(reverse('retorno'), {'chave': chave, 'acao': 'reabrir', 'motivo': 'voltou'})
        self.assertIsNone(self.d.historicos.get().usuario_alteracao)

    def test_foto_apenas_na_resolucao_e_do_titular(self):
        equipe = get_user_model().objects.create_superuser('gestor')
        sessao_equipe(self.client, equipe)
        self.d.status = 'Em análise'
        self.d.save()
        url = reverse('admin:core_denuncia_status', args=[self.d.pk])
        dados = dict(anterior='Em análise', status='Resolvida', justificativa='Interno')
        self.client.post(url, {**dados, 'foto': SimpleUploadedFile('x.png', b'invalida')})
        self.assertFalse(self.d.historicos.exists())
        imagem = BytesIO()
        Image.new('RGB', (5, 5)).save(imagem, format='PNG')
        self.client.post(url, {**dados, 'foto': SimpleUploadedFile('pessoal.png', imagem.getvalue())})
        foto = self.d.anexos.get()
        self.assertNotIn('pessoal', foto.nome_arquivo)
        baixar = reverse('foto_resolucao', args=[self.d.pk, foto.pk])
        self.client.force_login(self.conta)
        self.assertContains(self.client.get(self.detalhe), baixar)
        self.assertEqual(self.client.get(baixar).status_code, 200)
        self.client.force_login(get_user_model().objects.create_user('bia'))
        self.assertEqual(self.client.get(baixar).status_code, 404)

    def test_transparencia_suprime_grupos_pequenos(self):
        url = reverse('transparencia')
        self.client.logout()
        self.assertNotContains(self.client.get(url), 'Natal')
        for _ in range(9):
            Denuncia.objects.create(bairro=self.d.bairro, categoria=self.d.categoria,
                                    status='Recebida', anonima=True)
        resposta = self.client.get(url)
        self.assertContains(resposta, 'Natal')
        self.assertNotContains(resposta, 'Sigilo')
        self.assertNotContains(resposta, 'Tirol')
        self.assertNotContains(resposta, '10%')

    def test_nova_resolucao_permite_nova_nota_mas_recusa_formulario_antigo(self):
        url = reverse('retorno')
        chave = self.client.get(self.detalhe).context['chave_retorno']
        self.client.post(url, {'chave': chave, 'acao': 'avaliar', 'nota': 2})
        self.client.post(url, {'chave': chave, 'acao': 'reabrir', 'motivo': 'parcial'})
        sessao_equipe(self.client, get_user_model().objects.create_superuser('central'))
        self.client.post(reverse('admin:core_denuncia_status', args=[self.d.pk]), {
            'anterior': 'Em análise', 'status': 'Resolvida', 'justificativa': 'Concluída'})
        self.client.force_login(self.conta)
        self.assertEqual(self.client.post(url, {'chave': chave, 'acao': 'avaliar', 'nota': 3}).status_code, 409)
        nova = self.client.get(self.detalhe).context['chave_retorno']
        self.client.post(url, {'chave': nova, 'acao': 'avaliar', 'nota': 5})
        self.assertCountEqual(self.d.avaliacoes.values_list('nota', flat=True), [2, 5])

    def test_avaliacoes_publicas_exigem_amostra(self):
        url = reverse('transparencia')
        for i in range(15):
            Denuncia.objects.create(bairro=self.d.bairro, categoria=self.d.categoria,
                                    anonima=True, status='Resolvida' if i < 10 else 'Recebida',
                                    avaliacao=4 if i < 9 else None)
        self.assertIsNone(self.client.get(url).context['municipios'][0]['media'])
        Denuncia.objects.filter(pk=self.d.pk).update(avaliacao=5)
        self.assertEqual(self.client.get(url).context['municipios'][0]['media'], 4.1)
