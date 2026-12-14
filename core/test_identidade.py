import re
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase
from django.urls import reverse


class ConfirmacaoTests(TestCase):
    dados = dict(nome='Teste Local', email='pessoa@example.com',
                 password1='Senhas-para-testes!94', password2='Senhas-para-testes!94')

    def iniciar(self):
        resposta = self.client.post(reverse('cadastro'), self.dados)
        self.assertFalse(get_user_model().objects.exists())
        self.assertRedirects(resposta, reverse('confirmar_cadastro'))
        self.assertNotIn(self.dados['password1'], str(dict(self.client.session)))
        return re.search(r'\b[0-9]{8}\b', mail.outbox[-1].body).group()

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
