from unittest.mock import patch

from django.db import OperationalError
from django.test import TestCase


class SaudeTests(TestCase):
    def test_processo_sem_acessar_banco(self):
        with self.assertNumQueries(0):
            resposta = self.client.get('/saude/')
        self.assertEqual(resposta.json(), {'estado': 'ok'})
        self.assertIn('no-store', resposta['Cache-Control'])
        self.assertFalse(resposta.cookies)

    def test_prontidao_sem_dados_pessoais(self):
        with self.assertNumQueries(1):
            resposta = self.client.get('/saude/prontidao/')
        self.assertEqual(resposta.json(), {'estado': 'ok'})
        self.assertIn('no-store', resposta['Cache-Control'])
        self.assertEqual(self.client.head('/saude/prontidao/').status_code, 200)
        self.assertEqual(self.client.post('/saude/prontidao/').status_code, 405)

    def test_indisponibilidade_sem_detalhes_internos(self):
        with patch('django.db.backends.utils.CursorWrapper.execute',
                   side_effect=OperationalError('arquivo privado')), self.assertLogs('core.saude', 'ERROR') as log:
            resposta = self.client.get('/saude/prontidao/')
        self.assertEqual(resposta.status_code, 503)
        self.assertEqual(resposta.json(), {'estado': 'indisponivel'})
        self.assertIn('no-store', resposta['Cache-Control'])
        self.assertNotIn('arquivo privado', str(log.output))
        self.assertEqual(self.client.get('/saude/').status_code, 200)
