import re
from urllib.parse import urlsplit

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from .models import Usuario


class SenhasTests(TestCase):
    anterior = 'Caderno-teste-6382!'
    nova = 'Farol-das-pedras-947!'

    def setUp(self):
        self.email = 'teste@example.com'
        self.conta = get_user_model().objects.create_user(
            username=self.email, email=self.email, password=self.anterior,
        )
        Usuario.objects.create(conta=self.conta, email=self.email, nome='Teste')
        self.url = reverse('password_reset')

    def solicitar(self):
        resposta = self.client.post(self.url, {'email': self.email.upper()})
        self.assertRedirects(resposta, reverse('password_reset_done'))
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.email])
        return urlsplit(re.search(r'https?://\S+', mail.outbox[0].body).group()).path

    def test_redefinicao_unica_e_revogacao(self):
        outro = Client()
        outro.force_login(self.conta)
        link = self.solicitar()
        destino = self.client.get(link).url
        self.assertNotEqual(link, destino)
        resposta = self.client.post(destino, {'new_password1': self.nova, 'new_password2': self.nova})
        self.assertRedirects(resposta, reverse('password_reset_complete'))
        self.assertFalse(self.client.get(link).context['validlink'])
        self.assertEqual(outro.get(reverse('minhas_denuncias')).status_code, 302)
        self.assertNotIn('_auth_user_id', self.client.session)
        self.assertTrue(self.client.login(username=self.email, password=self.nova))

    def test_resposta_uniforme(self):
        for campo in ('is_staff', 'is_superuser', 'is_active'):
            setattr(self.conta, campo, campo != 'is_active')
            self.conta.save()
            resposta = self.client.post(self.url, {'email': self.email})
            self.assertRedirects(resposta, reverse('password_reset_done'))
            self.conta.refresh_from_db()
            setattr(self.conta, campo, campo == 'is_active')
        self.assertRedirects(self.client.post(self.url, {'email': 'outra@example.com'}),
                             reverse('password_reset_done'))
        self.assertEqual(len(mail.outbox), 0)

    def test_promocao_invalida_link(self):
        link = self.solicitar()
        self.conta.is_staff = True
        self.conta.save()
        self.assertFalse(self.client.get(link).context['validlink'])

    def test_expiracao(self):
        link = self.solicitar()
        with override_settings(PASSWORD_RESET_TIMEOUT=-1):
            self.assertFalse(self.client.get(link).context['validlink'])

    def test_sem_cache_e_com_csrf(self):
        self.assertIn('no-store', self.client.get(self.url)['Cache-Control'])
        self.assertEqual(Client(enforce_csrf_checks=True).post(self.url).status_code, 403)

    def test_troca_preserva_apenas_sessao_atual(self):
        url = reverse('password_change')
        self.assertEqual(self.client.get(url).status_code, 302)
        outro = Client()
        outro.force_login(self.conta)
        self.client.force_login(self.conta)
        dados = {'old_password': 'incorreta', 'new_password1': self.nova, 'new_password2': self.nova}
        self.assertTrue(self.client.post(url, dados).context['form'].has_error('old_password'))
        dados['old_password'] = self.anterior
        self.assertRedirects(self.client.post(url, dados), reverse('password_change_done'))
        self.assertEqual(self.client.get(reverse('minhas_denuncias')).status_code, 200)
        self.assertEqual(outro.get(reverse('minhas_denuncias')).status_code, 302)
