from django import template
from django.contrib import admin

from core.encaminhamento import alertas
from core.models import Denuncia, Usuario

register = template.Library()


@register.simple_tag
def prazos_equipe(request):
    painel = admin.site.get_model_admin(Denuncia)
    if painel.has_view_permission(request):
        return alertas(painel.get_queryset(request))
    return None


@register.simple_tag
def possui_perfil(conta):
    """O cabeçalho precisa apenas da existência do perfil."""
    if not conta.is_authenticated:
        return False
    relacao = Usuario._meta.get_field('conta').remote_field
    if relacao.is_cached(conta):
        return relacao.get_cached_value(conta) is not None
    return Usuario.objects.filter(conta=conta).exists()
