from django.contrib import admin
from django.contrib.auth.views import LogoutView
from django.urls import include, path
from core import retorno, saude, views

urlpatterns = [
    path('privacidade/', views.privacidade, name='privacidade'),
    path('transparencia/', retorno.transparencia, name='transparencia'),
    path('denuncias/retorno/', retorno.retorno, name='retorno'),
    path('minhas-denuncias/<int:pk>/resolucao/<int:anexo>/', retorno.foto_resolucao, name='foto_resolucao'),
    path('saude/', saude.processo, name='saude'),
    path('saude/prontidao/', saude.prontidao, name='prontidao'),
    path('senha/', include('core.senhas')),
    path('admin/', admin.site.urls),
    path('cadastro/', views.cadastro, name='cadastro'),
    path('cadastro/confirmar/', views.confirmar_cadastro, name='confirmar_cadastro'),
    path('entrar/', views.EntrarView.as_view(), name='login'),
    path('sair/', LogoutView.as_view(), name='logout'),

    path('', views.inicial, name='inicial'),
    path('minhas-denuncias/', views.minhas_denuncias, name='minhas_denuncias'),
    path('minhas-denuncias/nova/', views.denuncia_identificada, name='denuncia_identificada'),
    path('minhas-denuncias/<int:pk>/', views.minha_denuncia, name='minha_denuncia'),
    path('notificacoes/<int:pk>/ler/', views.ler_notificacao, name='ler_notificacao'),
    path('denuncias/anonima/', views.denuncia_anonima, name='denuncia_anonima'),
    path('denuncias/consultar/', views.denuncia_consulta, name='denuncia_consulta'),

    path('categorias/', views.categoria_lista, name='categoria_lista'),
    path('categorias/cadastro/', views.categoria_cadastro, name='categoria_cadastro'),
    path('categorias/<int:pk>/editar/', views.categoria_editar, name='categoria_editar'),
    path('categorias/<int:pk>/remover/', views.categoria_remover, name='categoria_remover'),

    path('bairros/', views.bairro_lista, name='bairro_lista'),
    path('bairros/cadastro/', views.bairro_cadastro, name='bairro_cadastro'),
    path('bairros/<int:pk>/editar/', views.bairro_editar, name='bairro_editar'),
    path('bairros/<int:pk>/remover/', views.bairro_remover, name='bairro_remover'),

    path('usuarios/', views.usuario_lista, name='usuario_lista'),
    path('usuarios/cadastro/', views.usuario_cadastro, name='usuario_cadastro'),
    path('usuarios/<int:pk>/editar/', views.usuario_editar, name='usuario_editar'),
    path('usuarios/<int:pk>/remover/', views.usuario_remover, name='usuario_remover'),
]
