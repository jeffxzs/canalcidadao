"""Trilha restrita a operações da equipe. Nunca persiste o conteúdo da requisição."""
from contextvars import ContextVar

from django.contrib.auth.signals import user_logged_in, user_logged_out
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .models import Atividade

Acao = Atividade.Acao
_requisicao = ContextVar('requisicao_administrativa', default=None)
RECURSOS = {
    'auth.user', 'auth.group', 'core.bairro', 'core.categoria', 'core.usuario',
    'core.denuncia', 'core.notificacao', 'core.secretaria', 'core.regratriagem', 'core.acessomunicipal',
}


def registrar(operador, acao, recurso, alvo=None):
    Atividade.objects.create(operador_id=operador, acao=acao, recurso=recurso, alvo=alvo)


def trilha_administrativa(get_response):
    def middleware(request):
        contexto = _requisicao.set(request)
        try:
            resposta = get_response(request)
            rota = request.resolver_match
            if (rota and request.user.is_staff and resposta.status_code == 403
                    and (rota.namespace == 'admin' or getattr(request, 'gestao', False))):
                registrar(request.user.pk, Acao.NEGADO, rota.view_name)
            return resposta
        finally:
            _requisicao.reset(contexto)
    return middleware


@receiver(user_logged_in)
def entrada(sender, request, user, **kwargs):
    if user.is_staff and getattr(user, 'otp_device', None):
        registrar(user.pk, Acao.ENTRAR, 'auth.user', user.pk)


@receiver(user_logged_out)
def saida(sender, request, user, **kwargs):
    if user and user.is_staff and getattr(user, 'otp_device', None):
        registrar(user.pk, Acao.SAIR, 'auth.user', user.pk)


@receiver(post_save)
@receiver(post_delete)
def registrar_escrita(sender, instance, signal, created=False, raw=False, **kwargs):
    recurso = sender._meta.label_lower
    request = _requisicao.get()
    if raw or recurso not in RECURSOS or request is None or request.method != 'POST':
        return
    rota = request.resolver_match
    if not rota or not request.user.is_staff:
        return
    if rota.namespace == 'admin':
        if rota.url_name in ('login', 'logout'):
            return
    elif not getattr(request, 'gestao', False):
        return
    acao = Acao.EXCLUIR if signal is post_delete else Acao.CRIAR if created else Acao.EDITAR
    registrar(request.user.pk, acao, recurso, instance.pk)
