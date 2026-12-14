"""Fluxos de senha exclusivos do portal do cidadão."""
from django.contrib.auth import views
from django.contrib.auth.forms import PasswordResetForm
from django.contrib.auth.mixins import UserPassesTestMixin
from django.urls import path
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters


def cidadao_ativo(conta):
    return (
        conta is not None and conta.is_authenticated and conta.is_active
        and not conta.is_staff and not conta.is_superuser
        and getattr(conta, 'perfil_cidadao', None) is not None
        and conta.perfil_cidadao.ativo
    )


class RecuperacaoForm(PasswordResetForm):
    def get_users(self, email):
        return (conta for conta in super().get_users(email) if cidadao_ativo(conta))


class RedefinirSenha(views.PasswordResetConfirmView):
    def get_user(self, uidb64):
        conta = super().get_user(uidb64)
        return conta if cidadao_ativo(conta) else None


class AlterarSenha(UserPassesTestMixin, views.PasswordChangeView):
    def test_func(self):
        return cidadao_ativo(self.request.user)


def tela(view, titulo, mensagem, botao=None, **opcoes):
    return never_cache(sensitive_post_parameters()(view.as_view(
        template_name='senhas/tela.html',
        extra_context={'titulo': titulo, 'mensagem': mensagem, 'botao': botao},
        **opcoes,
    )))


urlpatterns = [
    path('recuperar/', tela(
        views.PasswordResetView, 'Recuperar senha',
        'Informe o e-mail da sua conta de cidadão.', 'Enviar link',
        form_class=RecuperacaoForm, email_template_name='senhas/email.txt',
        subject_template_name='senhas/assunto.txt',
    ), name='password_reset'),
    path('recuperar/enviado/', tela(
        views.PasswordResetDoneView, 'Confira seu e-mail',
        'Se houver uma conta de cidadão ativa para esse endereço, você receberá um link. '
        'Confira também a pasta de spam.',
    ), name='password_reset_done'),
    path('redefinir/<uidb64>/<token>/', tela(
        RedefinirSenha, 'Criar nova senha', 'Digite a nova senha duas vezes.', 'Salvar nova senha',
    ), name='password_reset_confirm'),
    path('redefinida/', tela(
        views.PasswordResetCompleteView, 'Senha redefinida',
        'Entre com sua nova senha para acessar a conta.',
    ), name='password_reset_complete'),
    path('alterar/', tela(
        AlterarSenha, 'Alterar senha',
        'Confirme sua senha atual. Suas outras sessões serão encerradas.', 'Salvar nova senha',
    ), name='password_change'),
    path('alterada/', tela(
        views.PasswordChangeDoneView, 'Senha alterada',
        'Sua sessão neste dispositivo continua ativa.',
    ), name='password_change_done'),
]
