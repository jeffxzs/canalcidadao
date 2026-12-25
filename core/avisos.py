"""Aviso opcional após a gravação do histórico, sem dados do relato."""
import logging
from smtplib import SMTPException

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.urls import reverse

from .models import HistoricoStatus


@receiver(post_save, sender=HistoricoStatus)
def agendar_aviso(sender, instance, created, raw, using, **kwargs):
    if raw or not created or (instance.status_antigo == instance.status_novo and not instance.resposta_cidadao):
        return
    evento = instance.pk
    transaction.on_commit(lambda: enviar_aviso(evento, using), using=using, robust=True)


def enviar_aviso(evento, using):
    email = HistoricoStatus.objects.using(using).filter(
        pk=evento, denuncia__anonima=False, denuncia__usuario__avisos_email=True,
        denuncia__usuario__ativo=True, denuncia__usuario__conta__is_active=True,
    ).values_list('denuncia__usuario__conta__email', flat=True).first()
    if not email:
        return
    url = f"https://{settings.ALLOWED_HOSTS[0]}{reverse('minhas_denuncias')}"
    try:
        enviado = send_mail('Atualização no Canal Cidadão',
                            f'Você tem uma atualização. Entre no portal para consultar: {url}',
                            None, [email])
    except (OSError, SMTPException):
        enviado = False
    if not enviado:
        logging.getLogger(__name__).warning('Falha no envio de aviso de atendimento.')
