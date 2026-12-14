"""Resumo diário para caixas institucionais explicitamente habilitadas."""
import json
import os
from smtplib import SMTPException

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.mail import EmailMessage
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email
from django.utils import timezone
from django_otp.plugins.otp_totp.models import TOTPDevice

from core.encaminhamento import alertas
from core.escopo import denuncias_visiveis
from core.models import Denuncia, ResumoPrazo


def pares_unicos(itens):
    pares = dict(itens)
    if len(pares) != len(itens):
        raise ValueError
    return pares


def destinatarios():
    try:
        pares = json.loads(os.environ.get('CIDADAON_ALERTAS', ''), object_pairs_hook=pares_unicos)
        if not isinstance(pares, dict) or not pares:
            raise ValueError
        enderecos = set()
        for chave, endereco in pares.items():
            if not chave.isascii() or not chave.isdecimal() or chave.startswith('0') or int(chave) >= 2**63:
                raise ValueError
            if not isinstance(endereco, str) or endereco.casefold() in enderecos:
                raise ValueError
            validate_email(endereco)
            enderecos.add(endereco.casefold())
    except (ValidationError, ValueError):
        raise CommandError('Configure CIDADAON_ALERTAS com IDs e e-mails institucionais.') from None
    return pares


def autorizado(conta, endereco):
    return (
        conta and conta.is_active and conta.is_staff and conta.email == endereco
        and (conta.has_perm('core.view_denuncia') or conta.has_perm('core.change_denuncia'))
        and TOTPDevice.objects.filter(user=conta, confirmed=True).exists()
    )


def processar(conta, enviar):
    totais = alertas(denuncias_visiveis(Denuncia.objects.all(), conta))
    if not any(totais.values()):
        return 'sem_alertas'
    if not enviar:
        return 'previstos'

    # A restrição no banco impede dois agendadores de dispararem o mesmo resumo.
    # O transporte ocorre fora da transação de escrita.
    registro, novo = ResumoPrazo.objects.get_or_create(conta=conta, dia=timezone.localdate())
    if not novo:
        return 'repetidos' if registro.aceito_em else 'incertos'
    mensagem = EmailMessage(
        'CidadaOn | Resumo diário de atendimento',
        'Vencidas: {vencido}\nVencem em até 24 h: {breve}\nSem encaminhamento: {pendente}\n'
        'Consulte a fila atualizada no painel administrativo.'.format(**totais),
        to=[conta.email],
    )
    try:
        if mensagem.send() != 1:
            return 'incertos'
    except (OSError, SMTPException):
        return 'incertos'
    registro.aceito_em = timezone.now()
    registro.save(update_fields=['aceito_em'])
    return 'aceitos'


class Command(BaseCommand):
    help = 'Simula resumos de prazos por conta autorizada. Use --enviar para disparar.'
    requires_migrations_checks = True

    def add_arguments(self, parser):
        parser.add_argument('--enviar', action='store_true')

    def handle(self, *args, enviar, **options):
        if enviar and settings.MAILERS['default']['BACKEND'].endswith('.console.EmailBackend'):
            raise CommandError('Envio indisponível com o transporte de console.')
        contagem = dict(previstos=0, aceitos=0, repetidos=0, sem_alertas=0, bloqueados=0, incertos=0)
        for chave, endereco in destinatarios().items():
            conta = get_user_model().objects.filter(pk=int(chave)).first()
            estado = processar(conta, enviar) if autorizado(conta, endereco) else 'bloqueados'
            contagem[estado] += 1
        self.stdout.write(' '.join(f'{k}={v}' for k, v in contagem.items()))
        if contagem['bloqueados'] or contagem['incertos']:
            raise CommandError('Revise as autorizações e entregas incertas antes de prosseguir.')
