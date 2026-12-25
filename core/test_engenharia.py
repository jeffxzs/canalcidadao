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

    @override_settings(LIMITES_POST={'login': 15, 'admin:login': 15}, LIMITE_LOGIN_CONTA=2)
    @patch('core.middleware.time', return_value=119)
    def test_conta_compartilha_limite_entre_ips_e_rotas(self, relogio):
        def enviar(ip, nome='login', conta='Ana@example.com'):
            return self.client.post(reverse(nome), {'username': conta}, REMOTE_ADDR=ip)
        self.assertEqual(enviar('192.0.2.1').status_code, 200)
        self.assertEqual(enviar('192.0.2.2', 'admin:login').status_code, 200)
        bloqueio = enviar('192.0.2.3', conta='  ANA@example.com ')
        self.assertEqual(bloqueio.status_code, 429)
        self.assertEqual(bloqueio['Retry-After'], '1')
        self.assertEqual(enviar('192.0.2.3', conta='outra').status_code, 200)
        relogio.return_value = 120
        self.assertEqual(enviar('192.0.2.3').status_code, 200)

    def test_gestao_nao_coleta_nem_sobrescreve_documentos(self):
        equipe = get_user_model().objects.create_user('gestao', is_staff=True)
        equipe.user_permissions.add(*Permission.objects.filter(
            codename__in=['add_usuario', 'change_usuario', 'view_usuario'],
        ))
        sessao_global(self.client, equipe)
        dados = dict(nome='Perfil fictício', email='teste@example.invalid',
                     tipo_usuario='Teste', ativo='on', cpf='ignorar', senha_hash='ignorar')
        for criar, editar in [('usuario_cadastro', 'usuario_editar'),
                              ('admin:core_usuario_add', 'admin:core_usuario_change')]:
            url = reverse(criar)
            self.assertNotContains(self.client.get(url), 'name="cpf"')
            self.assertEqual(self.client.post(url, dados).status_code, 302)
            perfil = Usuario.objects.latest('pk')
            self.assertEqual((perfil.cpf, perfil.senha_hash), ('', ''))
            perfil.cpf, perfil.senha_hash = 'legado', 'anterior'
            perfil.save()
            url = reverse(editar, args=[perfil.pk])
            self.assertNotContains(self.client.get(url), 'name="cpf"')
            self.assertEqual(self.client.post(url, dict(dados, nome='Alterado')).status_code, 302)
            perfil.refresh_from_db()
            self.assertEqual((perfil.nome, perfil.cpf, perfil.senha_hash), ('Alterado', 'legado', 'anterior'))

    def test_atalhos_de_gestao_respeitam_permissoes(self):
        equipe = get_user_model().objects.create_user('central', is_staff=True)
        sessao_global(self.client, equipe)
        for recurso in ('categoria', 'bairro', 'usuario'):
            permissao = Permission.objects.get(codename=f'view_{recurso}')
            painel = reverse(f'admin:core_{recurso}_changelist')
            equipe.user_permissions.add(permissao)
            inicio = self.client.get('/')
            self.assertContains(inicio, painel)
            self.assertNotContains(inicio, reverse(f'{recurso}_lista'))
            self.assertEqual(self.client.get(painel).status_code, 200)
            self.assertEqual(self.client.get(reverse(f'{recurso}_lista')).status_code, 200)
            equipe.user_permissions.remove(permissao)
            self.assertNotContains(self.client.get('/'), painel)
            self.assertEqual(self.client.get(painel).status_code, 403)

    def test_piloto_identificado_antes_do_envio(self):
        for url in ('/', reverse('cadastro'), reverse('denuncia_anonima'), reverse('login')):
            pagina = self.client.get(url)
            self.assertContains(pagina, 'CidadaOn')
            self.assertContains(pagina, 'Piloto acadêmico')
            self.assertContains(pagina, 'Use apenas dados fictícios')
        self.assertContains(self.client.get(reverse('admin:login')), 'CidadaOn')
