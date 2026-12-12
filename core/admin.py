from io import BytesIO

from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.urls import path, reverse
from django.utils.html import format_html_join

from .models import (
    Categoria,
    Bairro,
    Usuario,
    Denuncia,
    Anexo,
    HistoricoStatus,
    Notificacao
)

admin.site.register(Categoria)
admin.site.register(Bairro)
admin.site.register(Usuario)
admin.site.register(Anexo)
admin.site.register(HistoricoStatus)
admin.site.register(Notificacao)

@admin.register(Denuncia)
class DenunciaAdmin(admin.ModelAdmin):
    readonly_fields = ('fotos',)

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
