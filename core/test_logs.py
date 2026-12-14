from io import StringIO
import logging
from unittest.mock import patch

from django.test import RequestFactory, SimpleTestCase
from django.urls import resolve


class RegistroOperacionalTests(SimpleTestCase):
    def registrar(self, nome, **opcoes):
        logger = logging.getLogger(nome)
        self.assertFalse(logger.propagate)
        saida = StringIO()
        with patch.object(logger.handlers[0], 'stream', saida):
            logger.error('Falha em %s', '/senha/redefinir/abc/sigilo/?email=privado', **opcoes)
        valor = saida.getvalue()
        self.assertIn('ERROR', valor)
        self.assertNotIn('sigilo', valor)
        self.assertNotIn('privado', valor)
        return valor

    def test_servidor_nao_imprime_caminho_e_consulta(self):
        texto = self.registrar('django.server', extra={'status_code': 404})
        self.assertIn('404', texto)
        self.assertNotIn('redefinir', texto)

    def test_requisicao_preserva_nome_da_rota_sem_argumentos(self):
        pedido = RequestFactory().get('/senha/redefinir/abc/sigilo/?email=privado')
        pedido.resolver_match = resolve(pedido.path)
        texto = self.registrar('django.request', extra={'request': pedido, 'status_code': 500})
        self.assertIn('password_reset_confirm', texto)
        self.assertIn('500', texto)

    def test_falha_de_email_e_seguranca_sem_mensagem_da_excecao(self):
        for nome in ['django.contrib.auth', 'django.security']:
            with self.subTest(nome=nome):
                try:
                    raise OSError('sigilo')
                except OSError:
                    texto = self.registrar(nome, exc_info=True)
                self.assertIn('OSError', texto)
