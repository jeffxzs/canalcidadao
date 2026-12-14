from django_otp import DEVICE_ID_SESSION_KEY
from django_otp.plugins.otp_totp.models import TOTPDevice


def sessao_equipe(client, conta):
    """Pré-condição dos testes de autorização. O login real é testado à parte."""
    client.force_login(conta)
    dispositivo, _ = TOTPDevice.objects.get_or_create(user=conta, name='Teste')
    sessao = client.session
    sessao[DEVICE_ID_SESSION_KEY] = dispositivo.persistent_id
    sessao.save()


def sessao_global(client, conta):
    """Cenários de gestão central, ainda sujeitos às permissões por operação."""
    from django.contrib.auth.models import Permission
    conta.user_permissions.add(Permission.objects.get(codename='abrangencia_global'))
    sessao_equipe(client, conta)
