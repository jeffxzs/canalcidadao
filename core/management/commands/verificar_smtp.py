"""Verifica o transporte configurado sem construir ou enviar uma mensagem."""
from contextlib import closing
from smtplib import SMTPAuthenticationError

from django.core.mail import mailers
from django.core.mail.backends.smtp import EmailBackend
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'Verifica a conexão TLS e, se configurada, a autenticação SMTP. Não envia e-mails.'

    def handle(self, *args, **options):
        transporte = mailers.default
        if not isinstance(transporte, EmailBackend):
            raise CommandError('O transporte selecionado não é SMTP.')
        if not (transporte.use_tls or transporte.use_ssl):
            raise CommandError('Configure TLS antes de verificar o SMTP.')
        try:
            with closing(transporte):
                if not transporte.open():
                    raise CommandError('Não foi possível abrir a conexão SMTP.')
        except SMTPAuthenticationError:
            raise CommandError('Falha de autenticação SMTP.') from None
        except OSError:
            raise CommandError('Falha na conexão SMTP. Confira rede, servidor e TLS.') from None
        estado = 'com autenticação' if transporte.username and transporte.password else 'sem autenticação'
        self.stdout.write(f'Conexão SMTP com TLS {estado}. Nenhuma mensagem enviada.')
