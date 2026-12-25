import re
from django.core import mail
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse

from .apoio_testes import sessao_global
from .models import Bairro, Categoria, Denuncia, Usuario


class ContasTests(TestCase):
    dados = {
        'nome': 'Ana Silva', 'email': 'Ana@Example.com',
        'password1': 'Vento-de-abril!946', 'password2': 'Vento-de-abril!946',
    }

    def confirmar(self):
        codigo = re.search(r'\b[0-9]{8}\b', mail.outbox[-1].body).group()
        return self.client.post(reverse('confirmar_cadastro'), {'codigo': codigo})

    def test_cadastro_login_e_saida(self):
        resposta = self.client.post(reverse('cadastro'), {
            **self.dados, 'is_staff': 'on', 'is_superuser': 'on', 'tipo_usuario': 'Administrador',
        })
        self.assertRedirects(resposta, reverse('confirmar_cadastro'))
        self.assertRedirects(self.confirmar(), reverse('inicial'))
        conta = get_user_model().objects.get()
        perfil = Usuario.objects.get(conta=conta)
        self.assertEqual(perfil.tipo_usuario, 'Cidadão')
        self.assertFalse(perfil.senha_hash)
        self.assertFalse(conta.is_staff or conta.is_superuser)
        self.assertTrue(conta.check_password(self.dados['password1']))
        self.assertContains(self.client.get('/'), 'Ana Silva')
        self.assertEqual(self.client.get(reverse('logout')).status_code, 405)
        self.client.post(reverse('logout'))
        self.assertNotIn('_auth_user_id', self.client.session)
        resposta = self.client.post(reverse('login'), {
            'username': 'ANA@example.com', 'password': self.dados['password1'],
            'next': 'https://example.org/',
        })
        self.assertRedirects(resposta, reverse('inicial'))
        self.assertEqual(self.client.session['_auth_user_id'], str(conta.pk))
        self.assertEqual(self.client.session.get_expire_at_browser_close(), True)

    def test_denuncia_anonima_nao_vincula_conta_conectada(self):
        self.client.post(reverse('cadastro'), self.dados)
        self.confirmar()
        url = reverse('denuncia_anonima')
        pagina = self.client.get(url)
        self.assertNotContains(pagina, self.dados['nome'])
        formulario = pagina.context['form']
        recibo = self.client.post(url, {
            'envio': formulario['envio'].value(),
            'usuario': Usuario.objects.get().pk,
            'bairro': Bairro.objects.create(municipio='Goianinha', nome='Centro').pk,
            'categoria': Categoria.objects.create(nome='Limpeza').pk,
            'descricao': 'Lixeira cheia', 'endereco': 'Rua Central',
        })
        denuncia = Denuncia.objects.get()
        self.assertNotContains(recibo, self.dados['nome'])
        self.assertTrue(denuncia.anonima)
        self.assertIsNone(denuncia.usuario_id)

    def test_desativar_conta_atualiza_perfil_e_bloqueia_sessao(self):
        self.client.post(reverse('cadastro'), self.dados)
        self.confirmar()
        conta = get_user_model().objects.get()
        conta.is_active = False
        conta.first_name = 'Ana Souza'
        conta.save()
        perfil = Usuario.objects.get()
        self.assertFalse(perfil.ativo)
        self.assertEqual(perfil.nome, 'Ana Souza')
        self.assertNotContains(self.client.get('/'), 'Sair')

    def test_validacao_e_duplicidade(self):
        for senha in ['123', '1234567890']:
            self.client.post(reverse('cadastro'), {**self.dados, 'password1': senha, 'password2': senha})
        self.assertFalse(get_user_model().objects.exists())
        self.client.post(reverse('cadastro'), self.dados)
        self.confirmar()
        self.client.logout()
        resposta = self.client.post(reverse('cadastro'), {**self.dados, 'email': 'ana@example.com'})
        self.assertRedirects(resposta, reverse('confirmar_cadastro'))
        self.assertEqual(mail.outbox[-1].to, ['ana@example.com'])
        self.assertIn('Já existe', mail.outbox[-1].body)
        self.assertNotRegex(mail.outbox[-1].body, r'\d{8}')
        self.client.post(reverse('confirmar_cadastro'), {'codigo': '12345678'})
        self.assertNotIn('_auth_user_id', self.client.session)
        self.assertEqual(get_user_model().objects.count(), 1)
        self.assertEqual(Usuario.objects.count(), 1)

    def test_login_equipe_e_conta_inativa(self):
        conta = get_user_model().objects.create_user('equipe', password=self.dados['password1'], is_staff=True)
        from django_otp.oath import totp
        from django_otp.plugins.otp_totp.models import TOTPDevice

        dispositivo = TOTPDevice.objects.create(user=conta)
        dados = {'username': 'equipe', 'password': self.dados['password1'], 'lembrar': 'on',
                 'otp': f'{totp(dispositivo.bin_key):06d}'}
        self.client.post(reverse('login'), dados)
        self.assertEqual(self.client.session['_auth_user_id'], str(conta.pk))
        self.assertFalse(self.client.session.get_expire_at_browser_close())
        self.client.logout()
        conta.is_active = False
        conta.save()
        self.client.post(reverse('login'), dados)
        self.assertNotIn('_auth_user_id', self.client.session)


class PermissoesTests(TestCase):
    def test_rotas_de_gestao(self):
        conta = get_user_model().objects.create_user('cidadao')
        for recurso in ('bairro', 'categoria', 'usuario'):
            for acao in ('lista', 'cadastro', 'editar', 'remover'):
                args = [1] if acao in ('editar', 'remover') else []
                url = reverse(f'{recurso}_{acao}', args=args)
                self.client.logout()
                self.assertRedirects(self.client.get(url), reverse('login') + '?next=' + url)
                self.client.force_login(conta)
                self.assertEqual(self.client.get(url).status_code, 403)
                self.assertEqual(self.client.post(url).status_code, 403)
        self.assertNotContains(self.client.get('/'), reverse('usuario_lista'))
        self.assertNotContains(self.client.get('/'), reverse('admin:core_denuncia_changelist'))

    def test_permissao_de_leitura_nao_autoriza_escrita(self):
        equipe = get_user_model().objects.create_user('leitura', is_staff=True)
        sessao_global(self.client, equipe)
        self.assertEqual(self.client.get(reverse('bairro_lista')).status_code, 403)
        equipe.user_permissions.add(Permission.objects.get(codename='view_bairro'))
        resposta = self.client.get(reverse('bairro_lista'))
        self.assertEqual(resposta.status_code, 200)
        self.assertNotContains(resposta, reverse('bairro_cadastro'))
        self.assertEqual(self.client.post(reverse('bairro_cadastro'), {'nome': 'Centro'}).status_code, 403)
        self.assertFalse(Bairro.objects.filter(nome='Centro', municipio='').exists())
