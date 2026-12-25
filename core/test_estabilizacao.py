from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse


class PrivacidadeTests(TestCase):
    def test_aviso_e_acesso_antes_do_envio(self):
        url = reverse('privacidade')
        for nome in ('cadastro', 'denuncia_anonima'):
            self.assertContains(self.client.get(reverse(nome)), url)
        aviso = self.client.get(url)
        for texto in ('protocolo', 'OpenStreetMap', 'BrasilAPI', 'retenção'):
            self.assertContains(aviso, texto)


@override_settings(LIMITES_POST={'denuncia_consulta': 1}, TRUST_CADDY=True)
@patch('core.middleware.time', return_value=120)
class OrigemTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    def enviar(self, ip, par='127.0.0.1'):
        return self.client.post(reverse('denuncia_consulta'), REMOTE_ADDR=par,
                                HTTP_X_CIDADAON_IP=ip).status_code

    def test_separa_clientes_do_caddy(self, _):
        self.assertEqual(self.enviar('192.0.2.1'), 200)
        self.assertEqual(self.enviar('192.0.2.2'), 200)
        self.assertEqual(self.enviar('192.0.2.1'), 429)
        self.assertEqual(self.enviar('2001:db8::1'), 200)
        self.assertEqual(self.enviar('2001:db8:0::1'), 429)

    def test_ignora_par_externo_e_valores_invalidos(self, _):
        self.assertEqual(self.enviar('192.0.2.1', '192.0.2.3'), 200)
        self.assertEqual(self.enviar('192.0.2.2', '192.0.2.3'), 429)
        self.assertEqual(self.enviar('192.0.2.1, 192.0.2.2'), 200)
        self.assertEqual(self.enviar(''), 429)

    @override_settings(TRUST_CADDY=False)
    def test_sem_proxy(self, _):
        self.assertEqual(self.enviar('192.0.2.1'), 200)
        self.assertEqual(self.enviar('192.0.2.2'), 429)


@override_settings(DEBUG=False)
class TelasTests(TestCase):
    def test_erro_sem_repetir_caminho(self):
        resposta = self.client.get('/nao-existe/identificador-privado')
        self.assertContains(resposta, 'Voltar ao início', status_code=404)
        self.assertNotContains(resposta, 'identificador-privado', status_code=404)

    @override_settings(PRIVACIDADE={'contato': 'dados@example.org', 'responsavel': 'Município',
                                   'retencao': 'Prazo definido pelo órgão.'})
    def test_aviso_configurado(self):
        resposta = self.client.get(reverse('privacidade'))
        self.assertContains(resposta, 'mailto:dados@example.org')
        self.assertContains(resposta, 'Prazo definido pelo órgão.')
        self.assertNotContains(resposta, 'Ambiente de testes')

    def test_erros_sem_detalhes_internos(self):
        from django.template.loader import render_to_string
        for pagina in ('403', '403_csrf', '500'):
            conteudo = render_to_string(pagina + '.html', {'exception': 'falha interna', 'reason': 'falha interna'})
            self.assertNotIn('falha interna', conteudo)
            self.assertIn('Voltar ao início', conteudo)
