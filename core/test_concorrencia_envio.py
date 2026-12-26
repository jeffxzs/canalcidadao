from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from threading import Barrier
from unittest import skipUnless

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection, connections
from django.test import Client, TransactionTestCase
from django.urls import reverse
from PIL import Image

from .models import Bairro, Categoria, Denuncia, Notificacao, RegraTriagem, Secretaria, Usuario


@skipUnless(connection.vendor == 'postgresql', 'Disputa de inserção no PostgreSQL')
class ConcorrenciaEnvioTests(TransactionTestCase):
    def test_mesmo_formulario_simultaneo_com_foto_e_triagem(self):
        conta = get_user_model().objects.create_user('pessoa')
        titular = Usuario.objects.create(conta=conta, nome='Pessoa', tipo_usuario='Cidadão')
        bairro = Bairro.objects.create(municipio='Natal', nome='Bairro de teste')
        categoria = Categoria.objects.create(nome='Sinalização')
        setor = Secretaria.objects.create(municipio='Natal', nome='Obras', prazo_dias=4)
        RegraTriagem.objects.create(municipio='Natal', categoria=categoria, secretaria=setor, ativa=True)
        clientes = [Client(), Client()]
        for cliente in clientes:
            cliente.force_login(conta)
        url = reverse('denuncia_identificada')
        envio = clientes[0].get(url).context['form']['envio'].value()
        dados = dict(envio=envio, descricao='Placa danificada', endereco='Exemplo',
                     bairro=bairro.pk, categoria=categoria.pk)
        imagem = BytesIO()
        Image.new('RGB', (12, 12), 'blue').save(imagem, format='PNG')

        # Os dois pedidos precisam ter consultado o protocolo antes do primeiro INSERT.
        encontros = []
        barreira = Barrier(2, action=lambda: encontros.append(True), timeout=10)

        def sincronizar(execute, sql, params, many, context):
            if sql.startswith('INSERT INTO "denuncia" '):
                barreira.wait()
            return execute(sql, params, many, context)

        def enviar(cliente):
            try:
                foto = SimpleUploadedFile('placa.png', imagem.getvalue(), 'image/png')
                with connection.execute_wrapper(sincronizar):
                    resposta = cliente.post(url, {**dados, 'foto': foto})
                return resposta.status_code, resposta.get('Location')
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            respostas = list(pool.map(enviar, clientes))
        self.assertEqual(encontros, [True])
        caso = Denuncia.objects.get()
        self.assertEqual(caso.usuario, titular)
        self.assertEqual(respostas, [(302, reverse('minha_denuncia', args=[caso.pk]))] * 2)
        self.assertEqual(caso.anexos.count(), 1)
        self.assertEqual(caso.encaminhamentos.get().secretaria, setor)
        self.assertEqual(Notificacao.objects.get(denuncia=caso).usuario, titular)
