from functools import wraps

from django.contrib import messages
from django.contrib.auth import get_user_model, login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from .forms import (
    BairroForm, CadastroCidadaoForm, CategoriaForm, ConsultaProtocoloForm,
    DenunciaAnonimaForm, EntrarForm, UsuarioForm,
)
from .models import Bairro, Categoria, Denuncia, Usuario


class EntrarView(LoginView):
    template_name = 'entrar.html'
    authentication_form = EntrarForm

    def form_valid(self, form):
        resposta = super().form_valid(form)
        self.request.session.set_expiry(None if form.cleaned_data['lembrar'] else 0)
        return resposta


@never_cache
@require_http_methods(['GET', 'POST'])
def cadastro(request):
    if request.user.is_authenticated:
        return redirect('inicial')
    form = CadastroCidadaoForm(request.POST if request.method == 'POST' else None)
    if form.is_valid():
        try:
            with transaction.atomic():
                conta = form.save()
                Usuario.objects.create(
                    conta=conta, nome=conta.first_name, email=conta.email, tipo_usuario='Cidadão',
                )
        except IntegrityError:
            if not get_user_model().objects.filter(username=form.cleaned_data['email']).exists():
                raise
            form.add_error('email', 'Este e-mail já está cadastrado.')
        else:
            login(request, conta)
            request.session.set_expiry(0)
            messages.success(request, 'Conta criada com sucesso.')
            return redirect('inicial')
    return render(request, 'cadastro.html', {'form': form})


def inicial(request):
    return render(request, 'index.html')


@never_cache
@require_http_methods(['GET', 'POST'])
def denuncia_anonima(request):
    if request.method == 'POST':
        form = DenunciaAnonimaForm(request.POST, request.FILES)
        if form.is_valid():
            dados = form.cleaned_data.copy()
            protocolo = dados.pop('envio')
            foto = dados.pop('foto')
            with transaction.atomic():
                denuncia, criada = Denuncia.objects.get_or_create(
                    protocolo=protocolo,
                    defaults={**dados, 'anonima': True, 'status': 'Recebida', 'prioridade': 'Normal'},
                )
                if criada and foto:
                    denuncia.anexos.create(**foto)
            return render(request, 'denuncia_comprovante.html', {'protocolo': denuncia.protocolo})
    else:
        form = DenunciaAnonimaForm(initial={'envio': DenunciaAnonimaForm.novo_envio()})

    return render(request, 'denuncia_form.html', {'form': form})


@never_cache
@require_http_methods(['GET', 'POST'])
def denuncia_consulta(request):
    form = ConsultaProtocoloForm(request.POST if request.method == 'POST' else None)
    contexto = {'form': form}
    if form.is_valid():
        contexto['andamento'] = Denuncia.objects.filter(
            protocolo=form.cleaned_data['protocolo'],
            anonima=True,
        ).values('status').first()
        contexto['consultado'] = True

    return render(request, 'denuncia_consulta.html', contexto)


def somente_equipe(permissao):
    def decorar(view):
        @login_required
        @wraps(view)
        def protegida(request, *args, **kwargs):
            if not request.user.is_staff or not request.user.has_perm(permissao):
                raise PermissionDenied
            return view(request, *args, **kwargs)
        return protegida
    return decorar


@somente_equipe('core.view_categoria')
def categoria_lista(request):
    lista = Categoria.objects.all().order_by('nome')
    return render(request, 'categoria_lista.html', {'lista': lista})


@somente_equipe('core.add_categoria')
def categoria_cadastro(request):
    form = CategoriaForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, 'Categoria cadastrada com sucesso.')
        return redirect('categoria_lista')
    return render(request, 'categoria_form.html', {'form': form})


@somente_equipe('core.change_categoria')
def categoria_editar(request, pk):
    obj = get_object_or_404(Categoria, pk=pk)
    form = CategoriaForm(request.POST or None, instance=obj)
    if form.is_valid():
        form.save()
        messages.success(request, 'Categoria atualizada com sucesso.')
        return redirect('categoria_lista')
    return render(request, 'categoria_form.html', {'form': form, 'editando': True})


@somente_equipe('core.delete_categoria')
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
    lista = Bairro.objects.all().order_by('nome')
    return render(request, 'bairro_lista.html', {'lista': lista})


@somente_equipe('core.add_bairro')
def bairro_cadastro(request):
    form = BairroForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, 'Bairro cadastrado com sucesso.')
        return redirect('bairro_lista')
    return render(request, 'bairro_form.html', {'form': form})


@somente_equipe('core.change_bairro')
def bairro_editar(request, pk):
    obj = get_object_or_404(Bairro, pk=pk)
    form = BairroForm(request.POST or None, instance=obj)
    if form.is_valid():
        form.save()
        messages.success(request, 'Bairro atualizado com sucesso.')
        return redirect('bairro_lista')
    return render(request, 'bairro_form.html', {'form': form, 'editando': True})


@somente_equipe('core.delete_bairro')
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
    lista = Usuario.objects.all().order_by('nome')
    return render(request, 'usuario_lista.html', {'lista': lista})


@somente_equipe('core.add_usuario')
def usuario_cadastro(request):
    form = UsuarioForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, 'Usuário cadastrado com sucesso.')
        return redirect('usuario_lista')
    return render(request, 'usuario_form.html', {'form': form})


@somente_equipe('core.change_usuario')
def usuario_editar(request, pk):
    obj = get_object_or_404(Usuario, pk=pk, conta__isnull=True)
    form = UsuarioForm(request.POST or None, instance=obj)
    if form.is_valid():
        form.save()
        messages.success(request, 'Usuário atualizado com sucesso.')
        return redirect('usuario_lista')
    return render(request, 'usuario_form.html', {'form': form, 'editando': True})


@somente_equipe('core.delete_usuario')
def usuario_remover(request, pk):
    obj = get_object_or_404(Usuario, pk=pk, conta__isnull=True)
    if request.method == 'POST':
        try:
            obj.delete()
            messages.success(request, 'Usuário removido.')
        except ProtectedError:
            messages.error(request, 'Não é possível remover: este usuário possui denúncias ou alterações de status.')
        return redirect('usuario_lista')
    return render(request, 'usuario_confirmar_remocao.html', {'obj': obj})
