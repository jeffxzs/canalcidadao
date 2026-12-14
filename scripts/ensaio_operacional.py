"""Ensaio interno repetível em SQLite temporário, sem URL externa ou conta real."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import timedelta
from io import BytesIO, StringIO
import json
from math import ceil
from pathlib import Path
import secrets
from statistics import median
from tempfile import TemporaryDirectory
from threading import Barrier
from time import perf_counter
from uuid import uuid4

import django
from django.conf import settings
from django.core.management import call_command
from django.db import connections
from django.test import Client
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from canalcidadao import common
from .backup_verificado import executar
from .verificar_backup import verificar


def configurar(pasta):
    # settings.configure recusa um processo já configurado. Nunca importa a base local.
    config = {k: v for k, v in vars(common).items() if k.isupper()}
    banco = pasta / 'ensaio.sqlite3'
    config.update(
        SECRET_KEY=secrets.token_hex(48), ALLOWED_HOSTS=['testserver'], MEDIA_ROOT=pasta,
        DATABASES={'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': str(banco),
                               'OPTIONS': common.SQLITE_OPTIONS}},
        MAILERS={'default': {'BACKEND': 'django.core.mail.backends.locmem.EmailBackend'}},
        LIMITES_POST={},  # Todos os clientes internos usam o mesmo IP.
    )
    settings.configure(**config)
    django.setup()
    call_command('migrate', interactive=False, verbosity=0)
    return banco


def popular(total):
    from core.models import Anexo, Bairro, Categoria, Denuncia, HistoricoStatus, Secretaria

    locais = []
    for cidade, lat, lon in [('Natal', -5.795, -35.202), ('Goianinha', -6.266, -35.21),
                             ('Canguaretama', -6.38, -35.129)]:
        bairro = Bairro.objects.filter(municipio=cidade).first()
        setor = Secretaria.objects.create(municipio=cidade, nome='Obras', prazo_dias=3)
        locais.append((bairro, setor, lat, lon))
    categoria = Categoria.objects.create(nome='Teste')
    estados = ('Recebida', 'Em análise', 'Resolvida', 'Arquivada')
    agora = timezone.now()
    foto = BytesIO()
    Image.new('RGB', (640, 480), 'silver').save(foto, format='JPEG')
    for inicio in range(0, total, 200):
        lote = []
        for i in range(inicio, min(inicio + 200, total)):
            bairro, setor, lat, lon = locais[i % 3]
            lote.append(Denuncia(
                categoria=categoria, bairro=bairro, secretaria=setor, anonima=True, protocolo=uuid4(),
                descricao='Teste sintético', endereco='Via de teste', status=estados[i % 4], prioridade='Normal',
                latitude=round(lat + i % 50 / 10000, 6), longitude=round(lon + i % 43 / 10000, 6),
                prazo=agora + timedelta(hours=(i % 73) - 36),
            ))
        Denuncia.objects.bulk_create(lote)
        HistoricoStatus.objects.bulk_create([
            HistoricoStatus(denuncia=d, status_antigo='Recebida', status_novo=d.status, justificativa='Teste')
            for d in lote if d.status != 'Recebida'
        ])
        Anexo.objects.bulk_create([
            Anexo(denuncia=d, conteudo=foto.getvalue(), nome_arquivo='teste.jpg') for d in lote[::10]
        ])
    return locais[0][0].pk, categoria.pk


def medir(cliente, url, total, amostras):
    tempos = []
    for i in range(amostras + 1):
        inicio = perf_counter()
        resposta = cliente.get(url)
        duracao = (perf_counter() - inicio) * 1000
        if resposta.status_code != 200:
            raise RuntimeError(f'Falha HTTP {resposta.status_code}')
        if url.endswith('=csv'):
            linhas = csv.reader(StringIO(resposta.content.decode('utf-8-sig')), delimiter=';')
            if not any(l[:3] == ['Indicadores gerais', 'Denúncias', str(total)] for l in linhas):
                raise RuntimeError('Total incorreto no CSV.')
        elif url.endswith('=pdf'):
            if not resposta.content.startswith(b'%PDF'):
                raise RuntimeError('Formato PDF inválido.')
        else:
            dados = resposta.context_data['dados']
            if (dados['resumo']['total'] != total or len(dados['secretarias']) != 3
                    or dados['resumo']['amostra'] != total // 4):
                raise RuntimeError('Divergência nos indicadores.')
        if i:
            tempos.append(duracao)
    return {'mediana_ms': round(median(tempos), 1), 'p95_ms': round(sorted(tempos)[ceil(.95 * amostras) - 1], 1)}


def concorrencia(bairro, categoria, rodadas):
    from core.forms import RegistroDenunciaForm
    from core.models import Denuncia

    def enviar(token):
        try:
            cliente = Client()
            barreira.wait(timeout=15)
            resposta = cliente.post(reverse('denuncia_anonima'), {
                'envio': token, 'bairro': bairro, 'categoria': categoria,
                'endereco': 'Rua de teste', 'descricao': 'Teste de concorrência',
            })
            if resposta.status_code != 200:
                raise RuntimeError('Falha ao enviar.')
            return resposta.content
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=4) as pool:
        for _ in range(rodadas):
            for distintos in (4, 1):
                barreira = Barrier(4)
                anterior = Denuncia.objects.order_by('-pk').first().pk
                tokens = [RegistroDenunciaForm()['envio'].value() for _ in range(distintos)]
                recibos = list(pool.map(enviar, tokens * (4 // distintos)))
                novos = list(Denuncia.objects.filter(pk__gt=anterior))
                if len(novos) != distintos or any(not d.anonima or d.usuario_id is not None for d in novos):
                    raise RuntimeError('Contagem ou anonimato incorreto.')
                protocolos = [str(d.protocolo).encode() for d in novos]
                if (any(sum(p in r for r in recibos) != 4 // distintos for p in protocolos)
                        or any(sum(p in r for p in protocolos) != 1 for r in recibos)):
                    raise RuntimeError('Comprovantes inconsistentes.')


def ensaiar(pasta, total, amostras, rodadas):
    banco = configurar(pasta)
    from django.contrib.auth import get_user_model
    from core.apoio_testes import sessao_equipe
    from core.models import Anexo, HistoricoStatus

    bairro, categoria = popular(total)
    cliente = Client()
    sessao_equipe(cliente, get_user_model().objects.create_superuser('ensaio', password=None))
    url = reverse('admin:core_denuncia_territorio')
    resultado = dict(denuncias=total, historicos=HistoricoStatus.objects.count(), anexos=Anexo.objects.count(),
                     amostras=amostras, envios=rodadas * 8, novos_protocolos=rodadas * 5)
    for nome, sufixo in [('painel', ''), ('csv', '?formato=csv'), ('pdf', '?formato=pdf')]:
        resultado[nome] = medir(cliente, url + sufixo, total, amostras)
    concorrencia(bairro, categoria, rodadas)
    connections.close_all()
    copias = pasta / 'copias'
    copias.mkdir(mode=0o700)
    inicio = perf_counter()
    executar(banco, copias)
    verificar(copias, 1)
    resultado['backup_e_conferencia_ms'] = round((perf_counter() - inicio) * 1000)
    return resultado


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--total', type=int, default=10000)
    parser.add_argument('--amostras', type=int, default=20)
    parser.add_argument('--rodadas', type=int, default=10)
    args = parser.parse_args()
    if not (12 <= args.total <= 100000 and args.total % 4 == 0
            and 1 <= args.amostras <= 100 and 1 <= args.rodadas <= 100):
        parser.error('Use 12 a 100000 registros em múltiplos de quatro e 1 a 100 amostras e rodadas.')
    with TemporaryDirectory() as temporaria:
        try:
            print(json.dumps(ensaiar(Path(temporaria), **vars(args)), indent=2))
        finally:
            if settings.configured:
                connections.close_all()
