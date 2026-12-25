from ipaddress import ip_address
from time import time
from unicodedata import normalize

from django.db import connection

from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse
from django.template.loader import render_to_string
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect, render
from .escopo import global_autorizado
from django.utils.cache import add_never_cache_headers
from django.utils.crypto import salted_hmac
from django.utils.deprecation import MiddlewareMixin


def origem_limite(request):
    par = request.META.get('REMOTE_ADDR', '')
    # Caddy sobrescreve o campo com o endereço da conexão, sem aceitar listas.
    if getattr(settings, 'TRUST_CADDY', False) and par == '127.0.0.1':
        valor = request.META.get('HTTP_X_CIDADAON_IP', '')
        if '%' not in valor:
            try:
                ip = ip_address(valor)
                return str(getattr(ip, 'ipv4_mapped', None) or ip)
            except ValueError:
                pass
    return par


def contar(chave, minuto):
    if getattr(settings, 'LIMITES_COMPARTILHADOS', False):
        # Uma única operação atômica entre os processos do PostgreSQL.
        with connection.cursor() as cursor:
            cursor.execute("""
                INSERT INTO contador_temporario (chave, minuto, total) VALUES (%s, %s, 1)
                ON CONFLICT (chave) DO UPDATE SET total = contador_temporario.total + 1
                RETURNING total
            """, [chave, minuto])
            total = cursor.fetchone()[0]
            if total == 1:
                cursor.execute("DELETE FROM contador_temporario WHERE minuto < %s", [minuto - 1])
            return total
    if not cache.add(chave, 1, timeout=65):
        try:
            return cache.incr(chave)
        except ValueError:
            cache.add(chave, 1, timeout=65)  # Expirou entre as duas operações.
    return 1


class LimitePostMiddleware(MiddlewareMixin):
    """Janela fixa por rota e origem validada."""

    def process_view(self, request, view_func, view_args, view_kwargs):
        if request.method != 'POST':
            return None
        rota = request.resolver_match.view_name
        limite = settings.LIMITES_POST.get(rota)
        if not limite:
            return None
        minuto, segundos = divmod(int(time()), 60)
        origem = salted_hmac('limite-post', origem_limite(request)).hexdigest()
        chave = f'post:{rota}:{minuto}:{origem}'
        if contar(chave, minuto) <= limite:
            if rota not in ('login', 'admin:login'):
                return None
            nome = normalize('NFKC', request.POST.get('username', '')).strip().casefold()
            if not nome:
                return None
            conta = salted_hmac('limite-login', nome).hexdigest()
            if contar(f'conta:{minuto}:{conta}', minuto) <= settings.LIMITE_LOGIN_CONTA:
                return None
        espera = 60 - segundos
        pagina = render_to_string('erro.html', {
            'codigo': '429', 'titulo': 'Muitas tentativas',
            'aviso': f'Aguarde {espera} s antes de tentar novamente.',
        })
        resposta = HttpResponse(pagina, status=429, headers={'Retry-After': str(espera)})
        add_never_cache_headers(resposta)
        return resposta


class ExigirSegundoFator(MiddlewareMixin):
    """Revoga sessões de equipe antigas ou sem dispositivo confirmado."""

    def process_request(self, request):
        from django.contrib.auth import logout

        conta = request.user
        if (conta.is_staff or conta.is_superuser) and not conta.is_verified():
            logout(request)


class RestringirAdministracao(MiddlewareMixin):
    def process_view(self, request, view_func, view_args, view_kwargs):
        rota = request.resolver_match
        if rota.namespace != 'admin' or not request.user.is_staff or global_autorizado(request.user):
            return
        # Cadastros globais, permissões, histórico administrativo e autocomplete não são locais.
        if rota.url_name in ('index', 'app_list'):
            if request.user.has_perm('core.view_denuncia') or request.user.has_perm('core.change_denuncia'):
                return redirect('admin:core_denuncia_changelist')
            resposta = render(request, 'equipe_sem_acesso.html')
            add_never_cache_headers(resposta)
            return resposta
        if rota.url_name in ('login', 'logout', 'password_change', 'password_change_done', 'jsi18n'):
            return
        if rota.url_name and rota.url_name.startswith('core_denuncia_') and not rota.url_name.endswith('_history'):
            return
        raise PermissionDenied
