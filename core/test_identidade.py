import re
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase
from django.urls import reverse

from .models import Atividade


class ConfirmacaoTests(TestCase):
    dados = dict(nome='Teste Local', email='pessoa@example.com',
                 password1='Senhas-para-testes!94', password2='Senhas-para-testes!94')

    def iniciar(self):
        resposta = self.client.post(reverse('cadastro'), self.dados)
        self.assertFalse(get_user_model().objects.exists())
        self.assertRedirects(resposta, reverse('confirmar_cadastro'))
        self.assertNotIn(self.dados['password1'], str(dict(self.client.session)))
        return re.search(r'\b[0-9]{8}\b', mail.outbox[-1].body).group()

    @patch('core.views.time', return_value=100)
    def test_reenvio_limitado_e_codigo_substituido(self, relogio):
        url = reverse('confirmar_cadastro')
        antigo = self.iniciar()
        def reenviar(instante):
            relogio.return_value = instante
            self.assertRedirects(self.client.post(url, {'acao': 'reenviar'}), url)
        self.assertContains(self.client.get(url), 'Reenviar código')
        reenviar(159)
        self.assertEqual(len(mail.outbox), 1)
        reenviar(160)
        self.assertEqual(len(mail.outbox), 2)
        self.client.post(url, {'codigo': antigo})
        self.assertFalse(get_user_model().objects.exists())
        reenviar(220)
        reenviar(280)
        self.assertContains(self.client.get(url), 'Limite de reenvios atingido')
        self.assertEqual(len(mail.outbox), 3)
        novo = re.search(r'\b[0-9]{8}\b', mail.outbox[-1].body).group()
        self.assertRedirects(self.client.post(url, {'codigo': novo}), '/')

    @patch('core.views.time', return_value=100)
    def test_reenvio_preserva_a_mesma_resposta_para_conta_existente(self, relogio):
        email = self.dados['email']
        get_user_model().objects.create_user(username=email, email=email)
        self.client.post(reverse('cadastro'), self.dados)
        url = reverse('confirmar_cadastro')
        for instante in (160, 220):
            relogio.return_value = instante
            resposta = self.client.post(url, {'acao': 'reenviar'}, follow=True)
            self.assertContains(resposta, 'Confira sua caixa de entrada')
        self.assertContains(resposta, 'Limite de reenvios atingido')
        self.assertFalse(self.client.session['cadastro_pendente']['assinatura'])
        for mensagem in mail.outbox:
            self.assertNotRegex(mensagem.body, r'\d{8}')

    def test_codigo_unico(self):
        codigo = self.iniciar()
        url = reverse('confirmar_cadastro')
        self.assertRedirects(self.client.post(url, {'codigo': codigo}), '/')
        self.assertEqual(get_user_model().objects.count(), 1)
        self.assertNotIn('cadastro_pendente', self.client.session)

    def test_limite_de_erros(self):
        codigo = self.iniciar()
        errado = '11111111' if codigo != '11111111' else '22222222'
        for _ in range(5):
            self.client.post(reverse('confirmar_cadastro'), {'codigo': errado})
        self.client.post(reverse('confirmar_cadastro'), {'codigo': codigo})
        self.assertFalse(get_user_model().objects.exists())

    def test_expiracao(self):
        codigo = self.iniciar()
        with patch('core.views.time', return_value=10**11):
            self.client.post(reverse('confirmar_cadastro'), {'codigo': codigo})
        self.assertFalse(get_user_model().objects.exists())

    def test_falha_de_envio(self):
        with patch('core.views.send_mail', side_effect=OSError):
            resposta = self.client.post(reverse('cadastro'), self.dados)
        self.assertContains(resposta, 'Não foi possível enviar')
        self.assertNotIn('cadastro_pendente', self.client.session)


class EquipeTests(TestCase):
    def setUp(self):
        self.dados = {'username': 'operador', 'password': 'Exemplo-924!Apenas'}
        self.conta = get_user_model().objects.create_user(**self.dados, is_staff=True)

    def test_senha_nao_basta(self):
        for destino in ('login', 'admin:login'):
            resposta = self.client.post(reverse(destino), self.dados)
            self.assertNotIn('_auth_user_id', self.client.session)
            self.assertContains(resposta, 'name="otp"')

    def test_sessao_antiga_nao_entra(self):
        self.client.force_login(self.conta)
        self.assertEqual(self.client.get(reverse('admin:index')).status_code, 302)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_totp_e_revogacao(self):
        from django_otp.oath import totp
        from django_otp.plugins.otp_totp.models import TOTPDevice
        for destino in ('login', 'admin:login'):
            dispositivo = TOTPDevice.objects.create(user=self.conta)
            dados = {**self.dados, 'otp': f'{totp(dispositivo.bin_key):06d}'}
            self.assertEqual(self.client.post(reverse(destino), dados).status_code, 302)
            self.assertEqual(self.client.get(reverse('admin:index')).status_code, 200)
            self.client.post(reverse('logout'))
            self.assertTrue(Atividade.objects.filter(acao='entrar', operador_id=self.conta.pk).exists())
            self.assertTrue(Atividade.objects.filter(acao='sair', operador_id=self.conta.pk).exists())
            self.client.post(reverse(destino), dados)
            self.assertNotIn('_auth_user_id', self.client.session)
            dispositivo.delete()
            dispositivo = TOTPDevice.objects.create(user=self.conta)
            dados['otp'] = f'{totp(dispositivo.bin_key):06d}'
            self.client.post(reverse(destino), dados)
            self.assertEqual(self.client.get(reverse('admin:index')).status_code, 200)
            dispositivo.delete()
            self.assertEqual(self.client.get(reverse('admin:index')).status_code, 302)

    def test_vinculo_confirmado_e_substituicao_atomica(self):
        from base64 import b32decode
        from io import StringIO

        from django.core.management import CommandError, call_command
        from django_otp.oath import totp
        from django_otp.plugins.otp_totp.models import TOTPDevice

        saida = StringIO()
        saida.isatty = lambda: True

        def codigo(_):
            chave = b32decode(saida.getvalue().splitlines()[-1])
            return f'{totp(chave):06d}'

        comando = 'core.management.commands.configurar_2fa.getpass'
        with patch(comando, side_effect=codigo):
            call_command('configurar_2fa', 'operador', stdout=saida)
        anterior = TOTPDevice.objects.get().pk
        with patch(comando, return_value='invalido'), self.assertRaises(CommandError):
            call_command('configurar_2fa', 'operador', substituir=True, stdout=saida)
        self.assertEqual(TOTPDevice.objects.get().pk, anterior)
        with patch(comando, side_effect=codigo):
            call_command('configurar_2fa', 'operador', substituir=True, stdout=saida)
        self.assertNotEqual(TOTPDevice.objects.get().pk, anterior)

    def test_permissao_revogada_durante_vinculo(self):
        from io import StringIO
        from unittest.mock import patch
        from django.core.management import CommandError, call_command

        saida = StringIO()
        saida.isatty = lambda: True

        def revogar(_):
            get_user_model().objects.filter(pk=self.conta.pk).update(is_staff=False)
            return '000000'

        with patch('core.management.commands.configurar_2fa.getpass', side_effect=revogar):
            with self.assertRaisesMessage(CommandError, 'Conta de equipe ativa não encontrada'):
                call_command('configurar_2fa', 'operador', stdout=saida)
