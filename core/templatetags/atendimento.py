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


@register.inclusion_tag('admin/menu_equipe.html', takes_context=True)
def menu_equipe(context):
    from django.urls import reverse
    from core.escopo import global_autorizado

    request = context['request']
    conta = request.user
    geral = global_autorizado(conta)
    trabalho = []
    if geral:
        trabalho.append(('Visão geral', reverse('admin:index')))
    if admin.site.get_model_admin(Denuncia).has_view_permission(request):
        trabalho.extend([
            ('Fila de denúncias', reverse('admin:core_denuncia_changelist')),
            ('Território', reverse('admin:core_denuncia_territorio')),
        ])
    grupos = [('Atendimento', trabalho)]
    if geral:
        grupos.append(('Cadastros rápidos', [
            (nome, reverse(tipo + '_lista'))
            for tipo, nome in [('bairro', 'Bairros'), ('categoria', 'Categorias'), ('usuario', 'Perfis')]
            if conta.has_perm('core.view_' + tipo)
        ]))
        rotulos = {'Usuario': 'Perfis de cidadãos', 'Notificacao': 'Notificações', 'User': 'Contas de acesso'}
        apps = context.get('available_apps')
        for app in apps if apps is not None else admin.site.get_app_list(request):
            grupos.append((app['name'], [
                (rotulos.get(modelo['object_name'], modelo['name']), modelo['admin_url']) for modelo in app['models']
                if modelo['admin_url'] and modelo['object_name'] != 'Denuncia'
            ]))
    return {'grupos': grupos, 'caminho': request.path}
