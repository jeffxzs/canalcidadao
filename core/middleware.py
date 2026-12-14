from time import time

from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse
from django.utils.cache import add_never_cache_headers
from django.utils.crypto import salted_hmac
from django.utils.deprecation import MiddlewareMixin


class LimitePostMiddleware(MiddlewareMixin):
    """Janela fixa por rota e origem direta. Não interpreta cabeçalhos do cliente."""

    def process_view(self, request, view_func, view_args, view_kwargs):
        if request.method != 'POST':
            return None
        rota = request.resolver_match.view_name
        limite = settings.LIMITES_POST.get(rota)
        if not limite:
            return None
        minuto, segundos = divmod(int(time()), 60)
        origem = salted_hmac('limite-post', request.META.get('REMOTE_ADDR', '')).hexdigest()
        chave = f'post:{rota}:{minuto}:{origem}'
        if cache.add(chave, 1, timeout=65):
            return None
        try:
            total = cache.incr(chave)
        except ValueError:
            # O contador foi removido entre add e incr.
            cache.add(chave, 1, timeout=65)
            return None
        if total <= limite:
            return None
        resposta = HttpResponse(
            'Muitas tentativas. Aguarde um minuto e tente novamente.',
            status=429, content_type='text/plain; charset=utf-8',
            headers={'Retry-After': str(60 - segundos)},
        )
        add_never_cache_headers(resposta)
        return resposta


class ExigirSegundoFator(MiddlewareMixin):
    """Revoga sessões de equipe antigas ou sem dispositivo confirmado."""

    def process_request(self, request):
        from django.contrib.auth import logout

        conta = request.user
        if (conta.is_staff or conta.is_superuser) and not conta.is_verified():
            logout(request)
