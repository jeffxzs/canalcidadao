from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from .apoio_testes import sessao_global
from .models import Usuario


@override_settings(CACHES={'default': {
    'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
    'LOCATION': 'engenharia',
}})
class EngenhariaTests(TestCase):
    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        self.addCleanup(cache.clear)

    def test_perfil_consulta_sem_cpf_e_sem_cache(self):
        equipe = get_user_model().objects.create_user('consulta', is_staff=True)
        equipe.user_permissions.add(Permission.objects.get(codename='view_usuario'))
        sessao_global(self.client, equipe)
        perfil = Usuario.objects.create(nome='Teste', cpf='11122233344')
        for url in (reverse('usuario_lista'), reverse('admin:core_usuario_change', args=[perfil.pk])):
            resposta = self.client.get(url)
            self.assertContains(resposta, perfil.nome)
            self.assertNotContains(resposta, perfil.cpf)
            self.assertIn('no-store', resposta.get('Cache-Control', ''))

    def test_envio_expirado(self):
        url = reverse('denuncia_anonima')
        with patch('django.core.signing.time.time', return_value=1000):
            token = self.client.get(url).context['form']['envio'].value()
        resposta = self.client.post(url, {'envio': token})
        self.assertTrue(resposta.context['form'].has_error('envio'))

    def test_csrf_e_navegacao(self):
        url = reverse('denuncia_anonima')
        self.assertEqual(Client(enforce_csrf_checks=True).post(url).status_code, 403)
        self.assertContains(self.client.get(url), 'href="#conteudo"')

    @override_settings(LIMITES_POST={'login': 1, 'admin:login': 1})
    @patch('core.middleware.time', return_value=1000)
    def test_limites_separados(self, relogio):
        for nome in ('login', 'admin:login'):
            url = reverse(nome)
            self.assertEqual(self.client.post(url).status_code, 200)
            bloqueio = self.client.post(url)
            self.assertEqual(bloqueio.status_code, 429)
            self.assertIn('Retry-After', bloqueio)
            self.assertEqual(self.client.get(url).status_code, 200)
            self.assertEqual(self.client.post(url, REMOTE_ADDR='192.0.2.2').status_code, 200)

    @override_settings(LIMITES_POST={'denuncia_consulta': 1})
    def test_janela_por_origem_expira(self):
        url = reverse('denuncia_consulta')
        with patch('core.middleware.time', return_value=119):
            self.assertEqual(self.client.post(url).status_code, 200)
            resposta = self.client.post(url, HTTP_X_FORWARDED_FOR='192.0.2.4')
            self.assertEqual(resposta.status_code, 429)
            self.assertEqual(resposta['Retry-After'], '1')
            self.assertIn('no-store', resposta['Cache-Control'])
        with patch('core.middleware.time', return_value=120):
            self.assertEqual(self.client.post(url).status_code, 200)
