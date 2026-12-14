from io import StringIO
from smtplib import SMTPAuthenticationError
from unittest.mock import patch

from django.core.management import call_command, CommandError
from django.test import SimpleTestCase, override_settings


def configuracao(tls=True):
    return {'default': {
        'BACKEND': 'django.core.mail.backends.smtp.EmailBackend',
        'OPTIONS': dict(host='smtp.example.invalid', username='teste', password='sigilo',
                        use_tls=tls, timeout=10),
    }}


@patch('django.core.mail.backends.smtp.EmailBackend.connection_class')
class SmtpTests(SimpleTestCase):
    def test_transporte_local_recusado(self, smtp):
        with self.assertRaisesMessage(CommandError, 'SMTP'):
            call_command('verificar_smtp')
        smtp.assert_not_called()

    @override_settings(MAILERS=configuracao(False))
    def test_nao_conecta_sem_tls(self, smtp):
        with self.assertRaisesMessage(CommandError, 'TLS'):
            call_command('verificar_smtp')
        smtp.assert_not_called()

    @override_settings(MAILERS=configuracao())
    def test_abre_autentica_e_fecha_sem_envio(self, smtp):
        saida = StringIO()
        call_command('verificar_smtp', stdout=saida)
        servidor = smtp.return_value
        servidor.starttls.assert_called_once()
        servidor.login.assert_called_once_with('teste', 'sigilo')
        servidor.sendmail.assert_not_called()
        servidor.quit.assert_called_once()
        self.assertNotIn('sigilo', saida.getvalue())

    @override_settings(MAILERS=configuracao())
    def test_erro_do_provedor_fica_fora_da_saida(self, smtp):
        smtp.return_value.login.side_effect = SMTPAuthenticationError(535, b'sigilo')
        with self.assertRaisesMessage(CommandError, 'autenticação') as erro:
            call_command('verificar_smtp')
        self.assertNotIn('sigilo', str(erro.exception))
        smtp.return_value.sendmail.assert_not_called()
