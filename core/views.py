from functools import wraps
from math import ceil
from secrets import randbelow
from smtplib import SMTPException
from time import time

from django.core.mail import send_mail
from django.utils.crypto import constant_time_compare, salted_hmac

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model, login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.core.paginator import Paginator
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError, Q
from django.http import HttpResponseBadRequest
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods

from .comprovante import qr_png
from .encaminhamento import triar_nova
from .retorno import contexto_retorno
from .escopo import global_autorizado
from .geografia import MALHA, MUNICIPIOS, ponto
from .forms import (
    BairroForm, CadastroCidadaoForm, CategoriaForm, ConsultaProtocoloForm,
    ConfirmarCadastroForm, EntrarForm, RegistroDenunciaForm, UsuarioForm,
)
from .models import Bairro, Categoria, Denuncia, Notificacao, Usuario


class EntrarView(LoginView):
    template_name = 'entrar.html'
    authentication_form = EntrarForm

    def form_valid(self, form):
        resposta = super().form_valid(form)
        self.request.session.set_expiry(None if form.cleaned_data['lembrar'] else 0)
        return resposta


@never_cache
@require_http_methods(['GET', 'POST'])
@sensitive_post_parameters()
def cadastro(request):
    if request.user.is_authenticated:
        return redirect('inicial')
    form = CadastroCidadaoForm(request.POST if request.method == 'POST' else None)
    if form.is_valid():
        conta = form.save(commit=False)
        codigo = f'{randbelow(10**8):08d}'
        request.session.pop('cadastro_pendente', None)
        existente = get_user_model().objects.filter(
            Q(username__iexact=conta.email) | Q(email__iexact=conta.email)
        ).exists()
        if existente:
            assunto = 'Tentativa de cadastro no CidadaOn'
            texto = ('Já existe uma conta associada a este endereço. Use a opção de recuperar '
                     'senha no portal se necessário. Se não fez o pedido, ignore a mensagem.')
        else:
            assunto = 'Confirme seu cadastro no CidadaOn'
            texto = (f'Código de confirmação: {codigo}\nValidade de 10 minutos. '
                     'Não compartilhe o código. Se não solicitou o cadastro, ignore a mensagem.')
        try:
            enviado = send_mail(assunto, texto, None, [conta.email])
        except (OSError, SMTPException):
            enviado = False
        if enviado:
            request.session.cycle_key()
            request.session['cadastro_pendente'] = {
                'nome': conta.first_name, 'email': conta.email, 'senha': conta.password,
                'assinatura': '' if existente else salted_hmac('cadastro', codigo).hexdigest(),
                'expira': time() + 600, 'tentativas': 5,
                'reenviar_apos': time() + 60, 'reenvios': 0,
            }
            request.session.set_expiry(600)
            return redirect('confirmar_cadastro')
        form.add_error(None, 'Não foi possível enviar o código. Tente novamente mais tarde.')
    return render(request, 'cadastro.html', {'form': form})


@never_cache
@require_http_methods(['GET', 'POST'])
@sensitive_post_parameters()
def confirmar_cadastro(request):
    if request.user.is_authenticated:
        return redirect('inicial')
    pendente = request.session.get('cadastro_pendente')
    if not pendente or time() >= pendente['expira']:
        request.session.pop('cadastro_pendente', None)
        messages.error(request, 'Confirmação expirada. Faça o cadastro novamente.')
        return redirect('cadastro')
    if request.method == 'POST' and request.POST.get('acao') == 'reenviar':
        agora = time()
        if pendente.get('reenvios', 2) < 2 and agora >= pendente['reenviar_apos']:
            pendente['reenvios'] += 1
            pendente['reenviar_apos'] = agora + 60
            request.session.modified = True
            if pendente['assinatura']:
                novo = f'{randbelow(10**8):08d}'
                assinatura = salted_hmac('cadastro', novo).hexdigest()
                if constant_time_compare(assinatura, pendente['assinatura']):
                    novo = f'{(int(novo) + 1) % 10**8:08d}'
                    assinatura = salted_hmac('cadastro', novo).hexdigest()
                assunto = 'Confirme seu cadastro no CidadaOn'
                texto = (f'Código de confirmação: {novo}\nO prazo original permanece válido. '
                         'Não compartilhe este código.')
            else:
                assinatura = ''
                assunto = 'Tentativa de cadastro no CidadaOn'
                texto = 'Já existe uma conta associada a este endereço. Entre no portal ou recupere sua senha.'
            try:
                enviado = send_mail(assunto, texto, None, [pendente['email']])
            except (OSError, SMTPException):
                enviado = False
            if enviado:
                pendente['assinatura'] = assinatura
                messages.success(request, 'Confira sua caixa de entrada e a pasta de spam.')
            else:
                messages.error(request, 'Não foi possível reenviar. O prazo original continua valendo.')
        return redirect('confirmar_cadastro')
    form = ConfirmarCadastroForm(request.POST if request.method == 'POST' else None)
    if form.is_valid():
        assinatura = salted_hmac('cadastro', form.cleaned_data['codigo']).hexdigest()
        if not constant_time_compare(assinatura, pendente['assinatura']):
            pendente['tentativas'] -= 1
            if not pendente['tentativas']:
                del request.session['cadastro_pendente']
                messages.error(request, 'Limite de tentativas atingido. Faça o cadastro novamente.')
                return redirect('cadastro')
            request.session.modified = True
            form.add_error('codigo', 'Código incorreto. Confira o e-mail.')
        else:
            del request.session['cadastro_pendente']
            email = pendente['email']
            contas = get_user_model().objects
            try:
                with transaction.atomic():
                    conta = contas.create(username=email, email=email, first_name=pendente['nome'],
                                          password=pendente['senha'])
                    Usuario.objects.create(conta=conta, nome=conta.first_name, email=email,
                                           tipo_usuario='Cidadão')
            except IntegrityError:
                if not contas.filter(username=email).exists():
                    raise
                messages.info(request, 'Conta já cadastrada. Entre para continuar.')
                return redirect('login')
            login(request, conta)
            request.session.set_expiry(0)
            messages.success(request, 'E-mail confirmado e conta criada.')
            return redirect('inicial')
    return render(request, 'confirmar_cadastro.html', {
        'form': form, 'restantes': 2 - pendente.get('reenvios', 2),
        'espera': max(0, ceil(pendente.get('reenviar_apos', 0) - time())),
    })


@never_cache
@require_http_methods(['GET', 'HEAD'])
def privacidade(request):
    return render(request, 'privacidade.html', getattr(settings, 'PRIVACIDADE', {}))


@never_cache
def inicial(request):
    perfil = getattr(request.user, 'perfil_cidadao', None)
    return render(request, 'index.html', {
        'municipios': [nome for _, nome in MUNICIPIOS],
        'total_avisos': avisos_pendentes(perfil).count() if perfil else 0,
    })


@never_cache
@require_http_methods(['GET', 'POST'])
@sensitive_post_parameters()
def denuncia_anonima(request):
    return registrar_denuncia(request, perfil=None)


@never_cache
@login_required
@require_http_methods(['GET', 'POST'])
@sensitive_post_parameters()
def denuncia_identificada(request):
    return registrar_denuncia(request, perfil=get_object_or_404(Usuario, conta=request.user))


def registrar_denuncia(request, perfil):
    if request.method == 'POST':
        form = RegistroDenunciaForm(request.POST, request.FILES, perfil=perfil)
        if form.is_valid():
            dados = form.cleaned_data.copy()
            protocolo = dados.pop('envio')
            foto = dados.pop('foto')
            with transaction.atomic():
                denuncia, criada = Denuncia.objects.get_or_create(
                    protocolo=protocolo,
                    usuario=perfil,
                    anonima=perfil is None,
                    defaults={**dados, 'status': Denuncia.Status.RECEBIDA, 'prioridade': Denuncia.Prioridade.NORMAL},
                )
                if criada:
                    triar_nova(denuncia)
                if criada and foto:
                    denuncia.anexos.create(**foto)
            if perfil:
                if criada:
                    messages.success(request, 'Denúncia registrada. Acompanhe as atualizações nesta página.')
                return redirect('minha_denuncia', pk=denuncia.pk)
            return render(request, 'denuncia_comprovante.html', {
                'protocolo': denuncia.protocolo, 'modo_anonimo': True, 'qr_png': qr_png(denuncia.protocolo),
            })
    else:
        form = RegistroDenunciaForm(perfil=perfil)

    return render(request, 'denuncia_form.html', {
        'form': form, 'perfil': perfil, 'modo_anonimo': perfil is None, 'malha': MALHA,
        'municipios': [nome for _, nome in MUNICIPIOS],
    })


def avisos_pendentes(perfil):
    return perfil.notificacoes.filter(denuncia__usuario=perfil, denuncia__anonima=False, lida=False)


@never_cache
@login_required
@require_http_methods(['GET', 'POST'])
def minhas_denuncias(request):
    perfil = get_object_or_404(Usuario, conta=request.user)
    if request.method == 'POST':
        escolha = request.POST.get('avisos_email')
        if escolha not in ('ativar', 'desativar'):
            return HttpResponseBadRequest('Preferência inválida.')
        perfil.avisos_email = escolha == 'ativar'
        perfil.save(update_fields=['avisos_email'])
        messages.success(request, 'Avisos por e-mail ativados.' if perfil.avisos_email
                         else 'Avisos por e-mail desativados.')
        return redirect('minhas_denuncias')
    denuncias = perfil.denuncias.filter(anonima=False).select_related('categoria', 'bairro')
    avisos = avisos_pendentes(perfil)
    return render(request, 'minhas_denuncias.html', {
        'avisos_email': perfil.avisos_email,
        'denuncias': Paginator(denuncias.order_by('-data_atualizacao', '-pk'), 12).get_page(request.GET.get('pagina')),
        'avisos': Paginator(avisos.order_by('-data_envio', '-pk'), 10).get_page(request.GET.get('avisos')),
    })


def etapas_publicas(denuncia):
    return denuncia.historicos.order_by('-data_alteracao', '-pk').values(
        'status_antigo', 'status_novo', 'data_alteracao', 'resposta_cidadao',
    )


@never_cache
@login_required
def minha_denuncia(request, pk):
    denuncia = get_object_or_404(
        Denuncia.objects.select_related('categoria', 'bairro'),
        pk=pk, usuario__conta=request.user, anonima=False,
    )
    return render(request, 'minha_denuncia.html', {
        'denuncia': denuncia, 'etapas': etapas_publicas(denuncia), 'malha': MALHA,
        **contexto_retorno(denuncia),
        'evidencias': denuncia.anexos.filter(
            resolucao__denuncia_id=pk, resolucao__status_novo=Denuncia.Status.RESOLVIDA, conteudo__isnull=False,
        ).values('pk', 'resolucao__data_alteracao').order_by('-pk'),
        'pontos': [ponto(denuncia)] if denuncia.latitude is not None else [],
    })


@login_required
@require_http_methods(['POST'])
def ler_notificacao(request, pk):
    aviso = get_object_or_404(
        Notificacao, pk=pk, usuario__conta=request.user,
        denuncia__usuario__conta=request.user, denuncia__anonima=False,
    )
    aviso.lida = True
    aviso.save(update_fields=['lida'])
    return redirect('minha_denuncia', pk=aviso.denuncia_id)


@never_cache
@require_http_methods(['GET', 'POST'])
@sensitive_post_parameters()
def denuncia_consulta(request):
    form = ConsultaProtocoloForm(request.POST if request.method == 'POST' else None)
    contexto = {'form': form, 'modo_anonimo': True}
    if form.is_valid():
        contexto['form'] = ConsultaProtocoloForm()
        registro = Denuncia.objects.filter(
            protocolo=form.cleaned_data['protocolo'],
            anonima=True, usuario__isnull=True,
        ).select_related('categoria').only(
            'status', 'anonima', 'avaliacao', 'categoria__nome', 'data_criacao', 'data_atualizacao',
        ).first()
        if registro:
            contexto['etapas'] = etapas_publicas(registro)
            contexto['andamento'] = {
                'status': registro.status, 'categoria': registro.categoria.nome,
                'data_criacao': registro.data_criacao, 'data_atualizacao': registro.data_atualizacao,
            }
            contexto.update(contexto_retorno(registro))
        contexto['consultado'] = True

    return render(request, 'denuncia_consulta.html', contexto)


def somente_equipe(permissao):
    def decorar(view):
        @never_cache
        @login_required
        @sensitive_post_parameters()
        @wraps(view)
        def protegida(request, *args, **kwargs):
            request.gestao = True
            if not request.user.is_staff or not global_autorizado(request.user) or not request.user.has_perm(permissao):
                raise PermissionDenied
            return view(request, *args, **kwargs)
        return protegida
    return decorar


@somente_equipe('core.view_categoria')
def categoria_lista(request):
    lista = Paginator(Categoria.objects.all().order_by('nome', 'pk'), 25).get_page(request.GET.get('pagina'))
    return render(request, 'categoria_lista.html', {'lista': lista})


@somente_equipe('core.add_categoria')
@transaction.atomic
def categoria_cadastro(request):
    form = CategoriaForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, 'Categoria cadastrada com sucesso.')
        return redirect('categoria_lista')
    return render(request, 'categoria_form.html', {'form': form})


@somente_equipe('core.change_categoria')
@transaction.atomic
def categoria_editar(request, pk):
    obj = get_object_or_404(Categoria, pk=pk)
    form = CategoriaForm(request.POST or None, instance=obj)
    if form.is_valid():
        form.save()
        messages.success(request, 'Categoria atualizada com sucesso.')
        return redirect('categoria_lista')
    return render(request, 'categoria_form.html', {'form': form, 'editando': True})


@somente_equipe('core.delete_categoria')
@transaction.atomic
def categoria_remover(request, pk):
    obj = get_object_or_404(Categoria, pk=pk)
    if request.method == 'POST':
        try:
            obj.delete()
            messages.success(request, 'Categoria removida.')
        except ProtectedError:
            messages.error(request, 'Não é possível remover: há denúncias usando esta categoria.')
        return redirect('categoria_lista')
    return render(request, 'categoria_confirmar_remocao.html', {'obj': obj})


@somente_equipe('core.view_bairro')
def bairro_lista(request):
    lista = Paginator(Bairro.objects.all().order_by('nome', 'pk'), 25).get_page(request.GET.get('pagina'))
    return render(request, 'bairro_lista.html', {'lista': lista})


@somente_equipe('core.add_bairro')
@transaction.atomic
def bairro_cadastro(request):
    form = BairroForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, 'Bairro cadastrado com sucesso.')
        return redirect('bairro_lista')
    return render(request, 'bairro_form.html', {'form': form})


@somente_equipe('core.change_bairro')
@transaction.atomic
def bairro_editar(request, pk):
    obj = get_object_or_404(Bairro, pk=pk)
    form = BairroForm(request.POST or None, instance=obj)
    if form.is_valid():
        form.save()
        messages.success(request, 'Bairro atualizado com sucesso.')
        return redirect('bairro_lista')
    return render(request, 'bairro_form.html', {'form': form, 'editando': True})


@somente_equipe('core.delete_bairro')
@transaction.atomic
def bairro_remover(request, pk):
    obj = get_object_or_404(Bairro, pk=pk)
    if request.method == 'POST':
        try:
            obj.delete()
            messages.success(request, 'Bairro removido.')
        except ProtectedError:
            messages.error(request, 'Não é possível remover: há denúncias neste bairro.')
        return redirect('bairro_lista')
    return render(request, 'bairro_confirmar_remocao.html', {'obj': obj})


@somente_equipe('core.view_usuario')
def usuario_lista(request):
    lista = Paginator(Usuario.objects.defer('cpf', 'senha_hash').order_by('nome', 'pk'), 25).get_page(request.GET.get('pagina'))
    return render(request, 'usuario_lista.html', {'lista': lista})


@somente_equipe('core.add_usuario')
@transaction.atomic
def usuario_cadastro(request):
    form = UsuarioForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, 'Usuário cadastrado com sucesso.')
        return redirect('usuario_lista')
    return render(request, 'usuario_form.html', {'form': form})


@somente_equipe('core.change_usuario')
@transaction.atomic
def usuario_editar(request, pk):
    obj = get_object_or_404(Usuario.objects.defer('cpf', 'senha_hash'), pk=pk, conta__isnull=True)
    form = UsuarioForm(request.POST or None, instance=obj)
    if form.is_valid():
        form.save()
        messages.success(request, 'Usuário atualizado com sucesso.')
        return redirect('usuario_lista')
    return render(request, 'usuario_form.html', {'form': form, 'editando': True})


@somente_equipe('core.delete_usuario')
@transaction.atomic
def usuario_remover(request, pk):
    obj = get_object_or_404(Usuario.objects.defer('cpf', 'senha_hash'), pk=pk, conta__isnull=True)
    if request.method == 'POST':
        try:
            obj.delete()
            messages.success(request, 'Usuário removido.')
        except ProtectedError:
            messages.error(request, 'Não é possível remover: este usuário possui denúncias ou alterações de status.')
        return redirect('usuario_lista')
    return render(request, 'usuario_confirmar_remocao.html', {'obj': obj})
