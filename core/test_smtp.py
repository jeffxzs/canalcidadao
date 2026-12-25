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

    @override_settings(MAILERS=configuracao(), DEFAULT_FROM_EMAIL='origem@example.org')
    def test_teste_explicito_so_para_caixa_configurada(self, smtp):
        with patch.dict('os.environ', CIDADAON_EMAIL_TESTE='destino@example.org'):
            saida = StringIO()
            call_command('verificar_smtp', enviar_teste=True, stdout=saida)
        smtp.return_value.sendmail.assert_called_once()
        self.assertEqual(smtp.return_value.sendmail.call_args.args[1], ['destino@example.org'])
        self.assertNotIn('destino@example.org', saida.getvalue())

    @override_settings(MAILERS=configuracao())
    def test_caixa_invalida_nao_conecta(self, smtp):
        with patch.dict('os.environ', CIDADAON_EMAIL_TESTE='sem-endereco'):
            with self.assertRaisesMessage(CommandError, 'CIDADAON_EMAIL_TESTE'):
                call_command('verificar_smtp', enviar_teste=True)
        smtp.assert_not_called()

    @override_settings(MAILERS=configuracao(), DEFAULT_FROM_EMAIL='origem@example.org')
    def test_falha_no_envio_nao_expoe_caixa_ou_resposta(self, smtp):
        smtp.return_value.sendmail.side_effect = OSError('resposta privada')
        with patch.dict('os.environ', CIDADAON_EMAIL_TESTE='destino@example.org'):
            with self.assertRaisesMessage(CommandError, 'SMTP') as erro:
                call_command('verificar_smtp', enviar_teste=True)
        self.assertNotIn('destino@example.org', str(erro.exception))
        self.assertNotIn('resposta privada', str(erro.exception))
        smtp.return_value.quit.assert_called_once()
