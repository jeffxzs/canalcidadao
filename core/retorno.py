"""Retorno do cidadão vinculado à resolução que ele consultou."""
from io import BytesIO

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core import signing
from django.db import transaction
from django.db.models import Avg, Count, Q
from django.http import FileResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_GET, require_POST

from .geografia import MUNICIPIOS
from .models import Anexo, Denuncia

SALT = 'core.retorno.resolucao'
MOTIVOS = {
    'persiste': 'O problema não foi resolvido.',
    'voltou': 'O problema voltou a ocorrer.',
    'parcial': 'O atendimento foi parcial.',
}


def ciclo(denuncia):
    return denuncia.historicos.order_by('-pk').values_list('pk', flat=True).first() or 0


def contexto_retorno(denuncia):
    if denuncia.status != Denuncia.Status.RESOLVIDA:
        return {}
    chave = signing.dumps([denuncia.pk, ciclo(denuncia), denuncia.anonima], salt=SALT)
    return {'chave_retorno': chave, 'pode_avaliar': denuncia.avaliacao is None, 'motivos': MOTIVOS}


def erro_retorno(request, aviso, denuncia=None, status=400):
    return render(request, 'erro_retorno.html', {
        'codigo': status,
        'titulo': 'Não foi possível registrar seu retorno',
        'aviso': aviso,
        'detalhe': denuncia.pk if denuncia and not denuncia.anonima else None,
        'oferecer_conta': denuncia is None and hasattr(request.user, 'perfil_cidadao'),
    }, status=status)


@never_cache
@require_POST
@sensitive_post_parameters()
@transaction.atomic
def retorno(request):
    try:
        pk, versao, anonima = signing.loads(request.POST.get('chave', ''), salt=SALT, max_age=900)
    except signing.BadSignature:
        return erro_retorno(request, 'O link expirou ou é inválido. Consulte o atendimento novamente.')
    registros = Denuncia.objects.select_for_update().filter(anonima=anonima)
    if anonima:
        registros = registros.filter(usuario__isnull=True)
    elif request.user.is_authenticated:
        registros = registros.filter(usuario__conta=request.user)
    else:
        registros = registros.none()
    denuncia = get_object_or_404(registros, pk=pk)
    if denuncia.status != Denuncia.Status.RESOLVIDA or versao != ciclo(denuncia):
        return erro_retorno(request, 'O atendimento mudou. Confira a situação atual.', denuncia, status=409)
    acao = request.POST.get('acao')
    if acao == 'avaliar':
        nota = request.POST.get('nota')
        if nota not in ('1', '2', '3', '4', '5'):
            return erro_retorno(request, 'Selecione uma nota de 1 a 5.', denuncia)
        if denuncia.avaliacao is not None:
            return erro_retorno(request, 'Esta resolução já foi avaliada.', denuncia, status=409)
        denuncia.avaliacoes.create(ciclo=versao, nota=int(nota))
        Denuncia.objects.filter(pk=pk).update(avaliacao=int(nota))
        mensagem = 'Avaliação registrada. Obrigado pelo retorno.'
    elif acao == 'reabrir':
        motivo = MOTIVOS.get(request.POST.get('motivo'))
        if not motivo:
            return erro_retorno(request, 'Selecione o motivo da reabertura.', denuncia)
        Denuncia.objects.filter(pk=pk).update(status=Denuncia.Status.ANALISE, avaliacao=None, data_atualizacao=timezone.now())
        denuncia.historicos.create(
            status_antigo=Denuncia.Status.RESOLVIDA, status_novo=Denuncia.Status.ANALISE, usuario_alteracao_id=denuncia.usuario_id,
            justificativa='Reabertura pelo cidadão. ' + motivo,
        )
        mensagem = 'Denúncia reaberta e enviada para análise.'
    else:
        return erro_retorno(request, 'Ação inválida.', denuncia)
    messages.success(request, mensagem)
    if anonima:
        return redirect('denuncia_consulta')
    return redirect('minha_denuncia', pk=pk)


@never_cache
@login_required
@require_GET
def foto_resolucao(request, pk, anexo):
    foto = get_object_or_404(
        Anexo, pk=anexo, denuncia_id=pk, denuncia__usuario__conta=request.user,
        denuncia__anonima=False, resolucao__denuncia_id=pk, resolucao__status_novo=Denuncia.Status.RESOLVIDA,
        conteudo__isnull=False,
    )
    return FileResponse(BytesIO(foto.conteudo), filename=foto.nome_arquivo, as_attachment=True,
                        content_type='application/octet-stream', headers={'X-Content-Type-Options': 'nosniff'})


@require_GET
def transparencia(request):
    # Recorte fixo, sem filtros livres ou grupos de bairro que permitam cruzamentos.
    dados = Denuncia.objects.filter(bairro__municipio__in=dict(MUNICIPIOS)).values(
        'bairro__municipio',
    ).annotate(
        total=Count('pk'), resolvidas=Count('pk', filter=Q(status=Denuncia.Status.RESOLVIDA)),
        votos=Count('avaliacao', filter=Q(status=Denuncia.Status.RESOLVIDA, avaliacao__range=(1, 5))),
        media=Avg('avaliacao', filter=Q(status=Denuncia.Status.RESOLVIDA, avaliacao__range=(1, 5))),
    ).filter(total__gte=10).order_by('bairro__municipio')
    linhas = []
    for item in dados:
        total, resolvidas = item['total'], item['resolvidas']
        publica = min(resolvidas, total - resolvidas) >= 5
        linhas.append({
            'nome': item['bairro__municipio'], 'total': total,
            'taxa': round(resolvidas * 100 / total, 1) if publica else None,
            'media': round(item['media'], 1) if publica and item['votos'] >= 10 else None,
        })
    return render(request, 'transparencia.html', {'municipios': linhas, 'demonstracao': settings.DEBUG})
