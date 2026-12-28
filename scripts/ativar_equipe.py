"""Ativa senha e TOTP de uma conta previamente reservada na homologação local."""
import sys

from scripts.homologacao_local import ambiente_local


def iniciar(usuario):
    import os
    env = ambiente_local()
    os.environ.clear()
    os.environ.update(env)
    import django
    django.setup()
    from django.contrib.auth import get_user_model
    from django.core.management import call_command
    from django_otp.plugins.otp_totp.models import TOTPDevice

    conta = get_user_model().objects.get(username=usuario, is_staff=True, is_active=True)
    if TOTPDevice.objects.filter(user=conta).exists():
        raise SystemExit('Conta já vinculada. Nenhuma alteração realizada.')
    if not conta.has_usable_password():
        print('Crie a senha da conta local. A digitação ficará oculta.')
        call_command('changepassword', usuario)
    call_command('configurar_2fa', usuario)


if __name__ == '__main__':
    if len(sys.argv) != 2 or not (sys.stdin.isatty() and sys.stdout.isatty() and sys.stderr.isatty()):
        raise SystemExit('Use um terminal privado e informe apenas o nome do usuário.')
    iniciar(sys.argv[1])
