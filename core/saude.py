"""Sinais mínimos para o monitor de disponibilidade."""
import logging

from django.db import DatabaseError
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from .models import Denuncia

logger = logging.getLogger(__name__)


@never_cache
@require_safe
def processo(request):
    return JsonResponse({'estado': 'ok'})


@never_cache
@require_safe
def prontidao(request):
    try:
        # SELECT 1 ... LIMIT 1. Uma tabela vazia também está pronta.
        Denuncia.objects.exists()
    except DatabaseError:
        logger.error('Falha de leitura no teste de prontidão.')
        return JsonResponse({'estado': 'indisponivel'}, status=503)
    return JsonResponse({'estado': 'ok'})
