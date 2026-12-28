from io import BytesIO
from uuid import UUID

from django.contrib import admin, messages
from django.db import transaction
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Exists, OuterRef, Q
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST
from django.template.response import TemplateResponse
from django.http import HttpResponseBadRequest
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect
from django.urls import path, reverse
from django.utils.html import format_html, format_html_join
from django.utils.text import Truncator

from django_otp.plugins.otp_totp.models import TOTPDevice

from .encaminhamento import (
    ENCERRADAS, AtribuirForm, EncaminharForm, FiltroPrazo, alertas, atribuir, situacao, triar_nova,
)
from .escopo import denuncias_visiveis, global_autorizado
from .geografia import MALHA, ponto
from .territorio import Filtros, densidade, indicadores
from .relatorios import exportar
from .atividades import Acao, registrar
from .forms import AtualizacaoStatusForm, BairroForm, CategoriaForm, LoginAdminForm, UsuarioForm
from .models import (
    AcessoMunicipal,
    RegraTriagem,
    Secretaria,
    Atividade,
    Categoria,
    Bairro,
    Usuario,
    Denuncia,
    Notificacao
)

admin.site.unregister(TOTPDevice)
admin.site.login_form = LoginAdminForm
admin.site.login_template = 'admin/login_equipe.html'
admin.site.site_header = 'CidadaOn · Piloto acadêmico'
admin.site.site_title = 'CidadaOn'
admin.site.index_title = 'Administração'
admin.site.index_template = 'admin/inicio_equipe.html'

admin.site.register(Categoria, form=CategoriaForm)
admin.site.register(Notificacao)


@admin.register(Bairro)
class BairroAdmin(admin.ModelAdmin):
    form = BairroForm
    list_display = ('nome', 'municipio')
    list_filter = ('municipio',)


@admin.register(Usuario)
class PerfilAdmin(admin.ModelAdmin):
    form = UsuarioForm
    exclude = ('senha_hash', 'cpf')
    list_display = ('nome', 'email', 'tipo_usuario', 'ativo')

    def get_queryset(self, request):
        return super().get_queryset(request).defer(*self.exclude)

    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) and not (obj and obj.conta_id)

    def has_delete_permission(self, request, obj=None):
        return super().has_delete_permission(request, obj) and not (obj and obj.conta_id)

    actions = None


@admin.register(AcessoMunicipal)
class AcessoMunicipalAdmin(admin.ModelAdmin):
    list_display = ('conta', 'municipio')
    list_filter = ('municipio',)


@admin.register(Secretaria)
class SecretariaAdmin(admin.ModelAdmin):
    filter_horizontal = ('servidores',)
    list_display = ('nome', 'municipio', 'prazo_dias', 'ativa')
    list_filter = ('municipio', 'ativa')
    search_fields = ('nome',)

    def get_readonly_fields(self, request, obj=None):
        return ('municipio',) if obj else ()


@admin.register(RegraTriagem)
class RegraTriagemAdmin(admin.ModelAdmin):
    list_display = ('categoria', 'municipio', 'secretaria', 'ativa')
    list_filter = ('municipio', 'ativa', 'categoria')
    list_select_related = ('categoria', 'secretaria')


class FiltroResponsavel(admin.SimpleListFilter):
    title = 'Atribuição'
    parameter_name = 'atribuicao'

    def lookups(self, request, model_admin):
        return [
            ('minhas', 'Minhas em aberto'), ('livres', 'Encaminhadas sem responsável'),
            ('criticas', 'Vencidas sem responsável'),
            ('revisar', 'Revisar vínculo da equipe'),
        ]

    def queryset(self, request, queryset):
        abertas = queryset.exclude(status__in=ENCERRADAS)
        if self.value() == 'minhas':
            return abertas.filter(responsavel=request.user)
        if self.value() == 'revisar':
            vinculo = Secretaria.objects.filter(pk=OuterRef('secretaria_id'), servidores=OuterRef('responsavel_id'))
            return abertas.filter(responsavel__isnull=False).filter(
                Q(responsavel__is_active=False) | Q(responsavel__is_staff=False) |
                Q(secretaria__ativa=False) | ~Exists(vinculo)
            )
        if self.value() == 'criticas':
            return abertas.filter(responsavel__isnull=True, prazo__lte=timezone.now())
        if self.value() == 'livres':
            return abertas.filter(secretaria__isnull=False, responsavel__isnull=True)
        return queryset


@admin.register(Denuncia)
class DenunciaAdmin(admin.ModelAdmin):
    def get_queryset(self, request):
        registros = denuncias_visiveis(super().get_queryset(request), request.user)
        if request.resolver_match and request.resolver_match.url_name == 'core_denuncia_changelist':
            # O mapa autorizado consulta os pontos separadamente.
            registros = registros.defer('usuario', 'endereco', 'latitude', 'longitude', 'avaliacao')
        return registros

    def has_view_permission(self, request, obj=None):
        return request.user.has_perm('core.view_denuncia') or request.user.has_perm('core.change_denuncia')

    def has_change_permission(self, request, obj=None):
        return global_autorizado(request.user) and super().has_change_permission(request, obj)

    def has_add_permission(self, request):
        return global_autorizado(request.user) and super().has_add_permission(request)

    def has_delete_permission(self, request, obj=None):
        return global_autorizado(request.user) and super().has_delete_permission(request, obj)

    def get_list_filter(self, request):
        if global_autorizado(request.user):
            return self.list_filter
        return (FiltroPrazo, FiltroResponsavel, 'status', 'prioridade', 'categoria', 'data_criacao')


    def get_readonly_fields(self, request, obj=None):
        if obj:
            return (*self.readonly_fields, 'status', 'anonima', 'usuario')
        return self.readonly_fields

    def save_model(self, request, obj, form, change):
        if change:
            # Uma edição de outros campos não pode sobrescrever uma transição concorrente.
            obj.save(update_fields=[*form.changed_data, 'data_atualizacao'])
        else:
            super().save_model(request, obj, form, change)
            triar_nova(obj)

    def pode_baixar_foto(self, request, obj):
        return self.has_view_permission(request, obj) and request.user.has_perm('core.baixar_foto')

    def get_fieldsets(self, request, obj=None):
        campos = super().get_fieldsets(request, obj)
        if request.user.has_perm('core.ver_mapa'):
            campos = (*campos, ('Coordenadas', {'fields': (('latitude', 'longitude'),)}))
        if obj and self.pode_baixar_foto(request, obj):
            return (*campos, ('Anexos', {'fields': ('fotos',)}))
        return campos

    def pode_atualizar(self, request, obj):
        return self.has_view_permission(request, obj) and (
            self.has_change_permission(request, obj) or request.user.has_perm('core.atualizar_status')
        )

    def render_change_form(self, request, context, add=False, change=False, form_url='', obj=None):
        if obj and change:
            context['situacao_prazo'] = situacao(obj)
            if obj.secretaria_id and request.user.has_perm('core.atribuir_denuncia'):
                context['atribuicoes'] = obj.atribuicoes.select_related('operador', 'responsavel')
                if obj.status not in ENCERRADAS and obj.secretaria.ativa:
                    context['form_atribuicao'] = AtribuirForm(obj)
            if request.user.has_perm('core.encaminhar_denuncia'):
                context['transferencias'] = obj.encaminhamentos.select_related('operador')
                if obj.status not in ENCERRADAS and obj.bairro.municipio:
                    context['form_destino'] = EncaminharForm(obj)
            if request.method == 'GET':
                registrar(request.user.pk, Acao.CONSULTAR, 'core.denuncia', obj.pk)
            if request.user.has_perm('core.ver_mapa') and obj.latitude is not None:
                context.update(malha=MALHA, pontos=[ponto(obj)])
            eventos = obj.historicos.order_by('-data_alteracao', '-pk')
            if self.pode_atualizar(request, obj):
                context['eventos'] = eventos.select_related('operador', 'usuario_alteracao')
                context.setdefault('form_status', AtualizacaoStatusForm(initial={'anterior': obj.status}))
            else:
                context['eventos'] = eventos.values('status_antigo', 'status_novo', 'data_alteracao')
        return super().render_change_form(request, context, add, change, form_url, obj)

    @transaction.atomic
    def atribuir_responsavel(self, request, denuncia_id):
        if not request.user.has_perm('core.atribuir_denuncia'):
            raise PermissionDenied
        denuncia = get_object_or_404(self.get_queryset(request).select_for_update(), pk=denuncia_id)
        if not self.has_view_permission(request, denuncia):
            raise PermissionDenied
        if denuncia.status in ENCERRADAS or not denuncia.secretaria_id or not denuncia.secretaria.ativa:
            return HttpResponseBadRequest('É necessária uma denúncia aberta com secretaria ativa.')
        form = AtribuirForm(denuncia, request.POST)
        if form.is_valid():
            atribuir(denuncia, form.cleaned_data['responsavel'], request.user)
            messages.success(request, 'Atribuição atualizada.')
        else:
            for erros in form.errors.values():
                messages.error(request, ' '.join(erros))
        return redirect('admin:core_denuncia_change', denuncia.pk)

    @transaction.atomic
    def encaminhar(self, request, denuncia_id):
        if not request.user.has_perm('core.encaminhar_denuncia'):
            raise PermissionDenied
        denuncia = get_object_or_404(self.get_queryset(request).select_for_update(), pk=denuncia_id)
        if not self.has_view_permission(request, denuncia):
            raise PermissionDenied
        form = EncaminharForm(denuncia, request.POST)
        if form.is_valid():
            form.registrar(request.user)
            messages.success(request, 'Encaminhamento registrado.')
            if not self.get_queryset(request).filter(pk=denuncia.pk).exists():
                return redirect('admin:core_denuncia_changelist')
        else:
            for erros in form.errors.values():
                messages.error(request, ' '.join(erros))
        return redirect('admin:core_denuncia_change', denuncia.pk)

    @admin.display(description='Destino e prazo', ordering='prazo')
    def destino_prazo(self, obj):
        if not obj.secretaria_id:
            return situacao(obj)
        return format_html('{}<br><small>{} · {}</small>', obj.secretaria.nome, situacao(obj),
                           timezone.localtime(obj.prazo).strftime('%d/%m/%Y %H:%M'))

    @transaction.atomic
    def atualizar_status(self, request, denuncia_id):
        denuncia = get_object_or_404(self.get_queryset(request), pk=denuncia_id)
        if not self.pode_atualizar(request, denuncia):
            raise PermissionDenied
        form = AtualizacaoStatusForm(request.POST, request.FILES)
        if form.is_valid():
            dados = form.cleaned_data
            with transaction.atomic():
                # Reconfira o acesso após validar a foto. A transferência pode manter o status.
                visiveis = self.get_queryset(request).filter(pk=denuncia.pk)
                alteradas = Denuncia.objects.filter(
                    pk=denuncia.pk, pk__in=visiveis.values('pk'), status=dados['anterior'],
                    secretaria_id=denuncia.secretaria_id, bairro_id=denuncia.bairro_id,
                ).update(status=dados['status'], avaliacao=None, data_atualizacao=timezone.now())
                if alteradas:
                    registrar(request.user.pk, Acao.STATUS, 'core.denuncia', denuncia.pk)
                    evento = denuncia.historicos.create(
                        operador=request.user, status_antigo=dados['anterior'],
                        status_novo=dados['status'], justificativa=dados['justificativa'],
                        resposta_cidadao=dados['resposta_cidadao'],
                    )
                    if dados.get('foto'):
                        denuncia.anexos.create(resolucao=evento, **dados['foto'])
                    denuncia.refresh_from_db(fields=['usuario', 'anonima'])
                    if denuncia.usuario_id and not denuncia.anonima:
                        Notificacao.objects.create(
                            denuncia=denuncia, usuario_id=denuncia.usuario_id, tipo='status',
                            titulo=f'Denúncia #{denuncia.pk}',
                            mensagem=f"Status atualizado para {dados['status']}.",
                        )
            if alteradas:
                messages.success(request, 'Status atualizado e registrado no histórico.')
            else:
                if not visiveis.exists():
                    messages.warning(request, 'A denúncia não está mais na sua fila.')
                    return redirect('admin:core_denuncia_changelist')
                messages.warning(request, 'O atendimento mudou. Confira o histórico antes de atualizar.')
        else:
            for erros in form.errors.values():
                messages.error(request, ' '.join(erros))
        return redirect('admin:core_denuncia_change', denuncia.pk)

    list_display = (
        'identificador', 'resumo', 'categoria', 'bairro', 'etapa', 'destino_prazo', 'prioridade', 'data_criacao',
    )
    list_display_links = ('identificador', 'resumo')
    list_select_related = ('categoria', 'bairro', 'secretaria')
    list_filter = (FiltroPrazo, FiltroResponsavel, 'secretaria', 'status', 'prioridade', 'bairro__municipio', 'categoria', 'bairro', 'data_criacao')
    ordering = ('-data_criacao', '-pk')
    list_per_page = 25
    search_fields = ('descricao', 'endereco')
    search_help_text = 'Pesquise pelo protocolo completo, pela descrição ou pelo endereço.'
    readonly_fields = ('avaliacao', 'protocolo', 'data_criacao', 'data_atualizacao', 'fotos')
    fieldsets = (
        ('Atendimento', {'fields': ('protocolo', 'status', 'prioridade', 'data_criacao', 'data_atualizacao')}),
        ('Ocorrência', {'fields': ('categoria', 'descricao')}),
        ('Localização', {'fields': ('bairro', 'endereco')}),
        ('Registro', {'fields': ('anonima', 'usuario', 'avaliacao')}),
    )

    @admin.display(description='Protocolo', ordering='protocolo')
    def identificador(self, denuncia):
        return denuncia.protocolo or f'#{denuncia.pk}'

    @admin.display(description='Status', ordering='status')
    def etapa(self, denuncia):
        return format_html(
            '<span class="etapa" data-status="{}">{}</span>', denuncia.status, denuncia.status,
        )

    @admin.display(description='Ocorrência')
    def resumo(self, denuncia):
        return Truncator(denuncia.descricao).chars(80)

    def get_search_results(self, request, queryset, search_term):
        try:
            protocolo = UUID(search_term.strip())
        except ValueError:
            return super().get_search_results(request, queryset, search_term)
        return queryset.filter(protocolo=protocolo), False

    def changelist_view(self, request, extra_context=None):
        resposta = super().changelist_view(request, extra_context)
        contexto = getattr(resposta, 'context_data', None)
        if contexto and 'cl' in contexto:
            resultados = contexto['cl'].queryset
            contexto['alertas'] = alertas(resultados)
            if request.user.has_perm('core.ver_mapa'):
                georreferenciadas = resultados.filter(latitude__isnull=False).values(
                    'pk', 'latitude', 'longitude', 'status',
                )[:301]
                pontos = [
                    {'lat': float(r['latitude']), 'lng': float(r['longitude']),
                     'id': r['pk'], 'status': r['status'],
                     'url': reverse('admin:core_denuncia_change', args=[r['pk']])}
                    for r in georreferenciadas
                ]
                contexto.update(malha=MALHA, pontos=pontos[:300], mapa_limitado=len(pontos) > 300)
                if pontos and request.method == 'GET':
                    registrar(request.user.pk, Acao.CONSULTAR, 'core.denuncia.mapa')
            contexto['title'] = 'Painel de denúncias'
            contexto['totais_status'] = list(
                resultados.values('status').annotate(total=Count('pk')).order_by('status')
            )
        return resposta

    def territorio(self, request):
        if not self.has_view_permission(request):
            raise PermissionDenied
        formato = request.GET.get('formato', '')
        pode_exportar = request.user.has_perm('core.exportar_relatorio')
        if formato and not pode_exportar:
            raise PermissionDenied
        filtros = Filtros(request.GET)
        if formato not in ('', 'pdf', 'csv') or (formato and not filtros.is_valid()):
            return HttpResponseBadRequest('Filtros ou formato inválidos.')
        contexto = {
            **self.admin_site.each_context(request), 'opts': self.model._meta,
            'title': 'Inteligência territorial', 'filtros': filtros,
            'pode_exportar': pode_exportar, 'pode_mapear': request.user.has_perm('core.ver_mapa'),
        }
        if filtros.is_valid():
            registros = filtros.aplicar(self.get_queryset(request))
            with transaction.atomic():
                dados = indicadores(registros, filtros.cleaned_data)
                if not formato and contexto['pode_mapear']:
                    contexto.update(calor=densidade(registros), malha=MALHA)
            if formato:
                resposta = exportar(formato, dados, filtros.cleaned_data)
                registrar(request.user.pk, Acao.EXPORTAR, 'core.territorio.' + formato)
                return resposta
            contexto['dados'] = dados
            registrar(request.user.pk, Acao.CONSULTAR, 'core.territorio')
        return TemplateResponse(request, 'admin/core/denuncia/territorio.html', contexto)

    def get_urls(self):
        return [
            path('<int:denuncia_id>/atribuir/', self.admin_site.admin_view(require_POST(self.atribuir_responsavel)),
                 name='core_denuncia_atribuir'),
            path('<int:denuncia_id>/encaminhar/', self.admin_site.admin_view(require_POST(self.encaminhar)),
                 name='core_denuncia_encaminhar'),
            path('territorio/', self.admin_site.admin_view(require_GET(self.territorio)),
                 name='core_denuncia_territorio'),
            path(
                '<int:denuncia_id>/status/',
                self.admin_site.admin_view(require_POST(self.atualizar_status)),
                name='core_denuncia_status',
            ),
            path(
                '<int:denuncia_id>/foto/<int:anexo_id>/',
                self.admin_site.admin_view(self.baixar_foto),
                name='core_denuncia_baixar_foto',
            ),
        ] + super().get_urls()

    @admin.display(description='Fotos da ocorrência')
    def fotos(self, denuncia):
        if denuncia is None or denuncia.pk is None:
            return '—'
        fotos = denuncia.anexos.filter(conteudo__isnull=False).values_list('pk', 'nome_arquivo')
        return format_html_join(
            ', ',
            '<a href="{}">{}</a>',
            (
                (reverse('admin:core_denuncia_baixar_foto', args=[denuncia.pk, pk]), nome)
                for pk, nome in fotos
            ),
        ) or '—'

    def baixar_foto(self, request, denuncia_id, anexo_id):
        if not self.has_view_permission(request):
            raise PermissionDenied
        denuncia = self.get_object(request, str(denuncia_id))
        if denuncia is None:
            raise Http404
        if not self.pode_baixar_foto(request, denuncia):
            raise PermissionDenied
        foto = get_object_or_404(denuncia.anexos, pk=anexo_id, conteudo__isnull=False)
        registrar(request.user.pk, Acao.FOTO, 'core.anexo', foto.pk)
        return FileResponse(
            BytesIO(foto.conteudo),
            filename=foto.nome_arquivo,
            as_attachment=True,
            content_type='application/octet-stream',
            headers={'X-Content-Type-Options': 'nosniff'},
        )


@admin.register(Atividade)
class AtividadeAdmin(admin.ModelAdmin):
    list_display = ('instante', 'operador_id', 'acao', 'recurso', 'alvo')
    list_filter = ('acao', 'instante', 'recurso')
    list_per_page = 50
    actions = None

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
