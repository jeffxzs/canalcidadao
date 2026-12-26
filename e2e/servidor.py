"""Servidor exclusivo do Playwright, independente das configurações do operador."""
import os
import signal
import sys
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import django
from django.conf import settings
from django.utils import timezone
from django.core.management import call_command
from django.core.management.utils import get_random_secret_key

from canalcidadao import common


def main():
    with TemporaryDirectory(prefix='cidadaon-e2e-') as pasta:
        configuracao = {k: v for k, v in vars(common).items() if k.isupper()}
        configuracao.update(
            DEBUG=True, ALLOWED_HOSTS=['127.0.0.1'], SECRET_KEY=get_random_secret_key(),
            LIMITES_POST={},
            MAILERS={'default': {
                'BACKEND': 'django.core.mail.backends.filebased.EmailBackend',
                'OPTIONS': {'file_path': os.environ['CIDADAON_TEST_MAIL']},
            }},
            DATABASES={'default': {
                'ENGINE': 'django.db.backends.sqlite3',
                'OPTIONS': common.SQLITE_OPTIONS,
                'NAME': Path(pasta) / 'teste.sqlite3',
            }},
        )
        settings.configure(**configuracao)
        django.setup()
        from core.models import AcessoMunicipal, Bairro, Categoria, Denuncia, Secretaria
        from core.apoio_testes import sessao_equipe, sessao_global
        from django.contrib.auth import get_user_model
        from django.contrib.auth.models import Permission
        from django.test import Client

        call_command('migrate', interactive=False, verbosity=0)
        categoria = Categoria.objects.create(nome='Limpeza')
        bairro = Bairro.objects.get(nome='Centro', municipio='Canguaretama')
        Denuncia.objects.create(
            categoria=categoria, bairro=bairro, anonima=True, status='Recebida',
            endereco='Exemplo', descricao='Mapa de teste', prioridade='Normal',
            latitude='-6.380000', longitude='-35.128890',
        )
        locais = [
            ('Goianinha', 'Centro', '-6.266170', '-35.209690', 9),
            ('Natal', 'Ponta Negra', '-5.875000', '-35.180000', 5),
            ('Natal', 'Tirol', '-5.795000', '-35.209440', 16),
        ]
        iluminacao = Categoria.objects.create(nome='Iluminação')
        for cidade, nome, lat, lng, volume in locais:
            bairro = Bairro.objects.get(municipio=cidade, nome=nome)
            for i in range(volume):
                status = ['Resolvida', 'Recebida', 'Em análise', 'Arquivada', 'Resolvida'][i % 5]
                denuncia = Denuncia.objects.create(
                    categoria=categoria if i % 3 else iluminacao, bairro=bairro, status=status,
                    latitude=lat, longitude=lng, anonima=True, prioridade='Normal',
                    descricao='Exemplo territorial', endereco='Exemplo',
                )
                inicio = timezone.now() - timedelta(days=3 + i * 21)
                Denuncia.objects.filter(pk=denuncia.pk).update(data_criacao=inicio)
                if status == 'Resolvida':
                    evento = denuncia.historicos.create(status_antigo='Recebida', status_novo=status)
                    denuncia.historicos.filter(pk=evento.pk).update(data_alteracao=inicio + timedelta(hours=12 + i))
        for nome in ['Obras', 'Serviços urbanos']:
            Secretaria.objects.create(nome=nome, municipio='Natal', prazo_dias=5)
        arquivos = Path(os.environ['CIDADAON_TEST_MAIL'])
        obras = Secretaria.objects.get(nome='Obras')
        leitor = get_user_model().objects.create_user('leitor-obras', is_staff=True)
        leitor.user_permissions.add(Permission.objects.get(codename='view_denuncia'))
        obras.servidores.add(leitor)
        local = Client()
        sessao_equipe(local, leitor)
        (arquivos / 'obras').write_text(local.session.session_key)
        agente = get_user_model().objects.create_user('atendente-natal', is_staff=True)
        agente.user_permissions.add(*Permission.objects.filter(
            content_type__app_label='core', codename__in=['view_denuncia', 'atualizar_status'],
        ))
        AcessoMunicipal.objects.create(conta=agente, municipio='Natal')
        atendimento = Client()
        sessao_equipe(atendimento, agente)
        (arquivos / 'atendente').write_text(atendimento.session.session_key)
        for perfil in ['celular', 'desktop']:
            transferivel = Denuncia.objects.create(
                bairro=bairro, categoria=categoria, descricao='Transferência de teste ' + perfil,
                endereco='Exemplo', anonima=True, status='Recebida', prioridade='Normal',
                secretaria=obras, prazo=timezone.now() + timedelta(days=5),
            )
            (arquivos / ('transferencia-' + perfil)).write_text(str(transferivel.pk))
            encerrada = Denuncia.objects.create(
                bairro=bairro, categoria=categoria, descricao='Privado', protocolo=uuid4(),
                endereco='Exemplo', anonima=True, status='Resolvida', prioridade='Normal',
            )
            (Path(os.environ['CIDADAON_TEST_MAIL']) / ('resolvida-' + perfil)).write_text(str(encerrada.protocolo))
            alvo = Denuncia.objects.create(
                bairro=bairro, categoria=categoria, descricao='Triagem ' + perfil,
                endereco='Exemplo', anonima=True, status='Recebida', prioridade='Normal',
            )
            (Path(os.environ['CIDADAON_TEST_MAIL']) / perfil).write_text(str(alvo.pk))
        equipe = get_user_model().objects.create_user('mapa-teste', is_staff=True)
        Secretaria.objects.get(nome='Obras').servidores.add(equipe)
        equipe.user_permissions.add(*Permission.objects.filter(
            content_type__app_label='core', codename__in=['view_denuncia', 'ver_mapa', 'exportar_relatorio', 'encaminhar_denuncia', 'atribuir_denuncia',
                'view_categoria', 'view_bairro', 'view_usuario', 'add_categoria'],
        ))
        cliente = Client()
        sessao_global(cliente, equipe)
        # Sessão exclusiva da base descartável, sem credenciais da aplicação local.
        (Path(os.environ['CIDADAON_TEST_MAIL']) / 'equipe').write_text(cliente.session.session_key)
        call_command('runserver', '127.0.0.1:8765', use_reloader=False, verbosity=0)


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    main()
