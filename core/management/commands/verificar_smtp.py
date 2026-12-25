"""Confere o transporte SMTP. O envio é opcional e usa uma caixa de teste fixa."""
import os
from contextlib import closing
from smtplib import SMTPAuthenticationError

from django.core.exceptions import ValidationError
from django.core.mail import EmailMessage, mailers
from django.core.validators import validate_email
from django.core.mail.backends.smtp import EmailBackend
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'Verifica a conexão TLS e, se configurada, a autenticação SMTP. Sem envio por padrão.'

    def add_arguments(self, parser):
        parser.add_argument('--enviar-teste', action='store_true',
                            help='Envia uma mensagem neutra para CIDADAON_EMAIL_TESTE.')

    def handle(self, *args, **options):
        transporte = mailers.default
        if not isinstance(transporte, EmailBackend):
            raise CommandError('O transporte selecionado não é SMTP.')
        if not (transporte.use_tls or transporte.use_ssl):
            raise CommandError('Configure TLS antes de verificar o SMTP.')
        destino = None
        if options['enviar_teste']:
            destino = os.environ.get('CIDADAON_EMAIL_TESTE', '').strip()
            try:
                validate_email(destino)
            except ValidationError:
                raise CommandError('Defina CIDADAON_EMAIL_TESTE com uma caixa de homologação.') from None
        try:
            with closing(transporte):
                if not transporte.open():
                    raise CommandError('Não foi possível abrir a conexão SMTP.')
                if destino:
                    mensagem = EmailMessage(
                        'CidadaOn | Teste de entrega',
                        'Mensagem de homologação do Canal Cidadão. Nenhuma ação é necessária.',
                        to=[destino],
                    )
                    if transporte.send_messages([mensagem]) != 1:
                        raise CommandError('O servidor não aceitou a mensagem de teste.')
        except SMTPAuthenticationError:
            raise CommandError('Falha de autenticação SMTP.') from None
        except OSError:
            raise CommandError('Falha na comunicação SMTP. Confira a configuração e a caixa antes de repetir.') from None
        estado = 'com autenticação' if transporte.username and transporte.password else 'sem autenticação'
        resultado = ('Mensagem aceita pelo SMTP. Confirme o recebimento na caixa de teste.'
                     if destino else 'Nenhuma mensagem enviada.')
        self.stdout.write(f'Conexão SMTP com TLS {estado}. {resultado}')
