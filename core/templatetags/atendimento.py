from django import template
from django.contrib import admin

from core.encaminhamento import alertas
from core.models import Denuncia

register = template.Library()


@register.simple_tag
def prazos_equipe(request):
    painel = admin.site.get_model_admin(Denuncia)
    if painel.has_view_permission(request):
        return alertas(painel.get_queryset(request))
    return None
