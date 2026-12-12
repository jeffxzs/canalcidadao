from io import BytesIO
from uuid import UUID

from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.db.models import Count
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.urls import path, reverse
from django.utils.html import format_html_join
from django.utils.text import Truncator

from .models import (
    Categoria,
    Bairro,
    Usuario,
    Denuncia,
    Anexo,
    HistoricoStatus,
    Notificacao
)

admin.site.site_header = 'Canal Cidadão'
admin.site.site_title = 'Canal Cidadão'
admin.site.index_title = 'Administração'

admin.site.register(Categoria)
admin.site.register(Bairro)
admin.site.register(Usuario)
admin.site.register(Anexo)
admin.site.register(HistoricoStatus)
admin.site.register(Notificacao)


@admin.register(Denuncia)
class DenunciaAdmin(admin.ModelAdmin):
    list_display = (
        'identificador', 'resumo', 'categoria', 'bairro', 'status', 'prioridade', 'data_criacao',
    )
    list_display_links = ('identificador', 'resumo')
    list_select_related = ('categoria', 'bairro')
    list_filter = ('status', 'prioridade', 'categoria', 'bairro', 'data_criacao')
    ordering = ('-data_criacao', '-pk')
    list_per_page = 25
    search_fields = ('descricao', 'endereco')
    search_help_text = 'Pesquise pelo protocolo completo, pela descrição ou pelo endereço.'
    readonly_fields = ('protocolo', 'data_criacao', 'data_atualizacao', 'fotos')
    fieldsets = (
        ('Atendimento', {'fields': ('protocolo', 'status', 'prioridade', 'data_criacao', 'data_atualizacao')}),
        ('Ocorrência', {'fields': ('categoria', 'descricao', 'fotos')}),
        ('Localização', {'fields': ('bairro', 'endereco', ('latitude', 'longitude'))}),
        ('Registro', {'fields': ('anonima', 'usuario', 'avaliacao')}),
    )

    @admin.display(description='Protocolo', ordering='protocolo')
    def identificador(self, denuncia):
        return denuncia.protocolo or f'#{denuncia.pk}'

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
            contexto['title'] = 'Painel de denúncias'
            contexto['totais_status'] = list(
                resultados.values('status').annotate(total=Count('pk')).order_by('status')
            )
        return resposta

    def get_urls(self):
        return [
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
        if not self.has_view_permission(request, denuncia):
            raise PermissionDenied
        foto = get_object_or_404(denuncia.anexos, pk=anexo_id, conteudo__isnull=False)
        return FileResponse(
            BytesIO(foto.conteudo),
            filename=foto.nome_arquivo,
            as_attachment=True,
            content_type='application/octet-stream',
            headers={'X-Content-Type-Options': 'nosniff'},
        )
