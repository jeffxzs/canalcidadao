import base64
from getpass import getpass

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django_otp.plugins.otp_totp.models import TOTPDevice

from core.atividades import Acao, registrar


class Command(BaseCommand):
    help = 'Vincula um autenticador TOTP à equipe em terminal privado.'

    def add_arguments(self, parser):
        parser.add_argument('usuario')
        parser.add_argument('--substituir', action='store_true')

    def handle(self, usuario, substituir, **options):
        conta = get_user_model().objects.filter(username=usuario, is_active=True, is_staff=True).first()
        if not conta:
            raise CommandError('Conta de equipe ativa não encontrada.')
        atuais = TOTPDevice.objects.filter(user=conta)
        if atuais.exists() and not substituir:
            raise CommandError('Já existe um autenticador. Para trocar, use --substituir.')
        if not self.stdout.isatty():
            raise CommandError('Use um terminal interativo privado, sem redirecionar a saída.')
        novo = TOTPDevice(user=conta, name='CidadaOn')
        chave = base64.b32encode(novo.bin_key).decode()
        self.stdout.write('Cadastre a chave no aplicativo autenticador (TOTP, SHA1, 6 dígitos, 30 s).')
        self.stdout.write(chave)
        codigo = getpass('Código atual do aplicativo: ').strip()
        with transaction.atomic():
            # A equipe pode perder o acesso enquanto cadastra a chave no celular.
            autorizada = get_user_model().objects.select_for_update().filter(
                pk=conta.pk, username=usuario, is_active=True, is_staff=True,
            ).exists()
            if not autorizada:
                raise CommandError('Conta de equipe ativa não encontrada.')
            if atuais.exists() and not substituir:
                raise CommandError('Outro autenticador já foi cadastrado.')
            if len(codigo) != 6 or not codigo.isdecimal() or not novo.verify_token(codigo):
                raise CommandError('Código inválido. Nenhuma alteração realizada.')
            removidos, _ = atuais.exclude(pk=novo.pk).delete()
            registrar(None, Acao.SUBSTITUIR if removidos else Acao.VINCULAR, 'auth.user', conta.pk)
        self.stdout.write('Vínculo confirmado. Aguarde o próximo código para entrar.')
