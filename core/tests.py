from io import BytesIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from PIL import Image
from PIL.PngImagePlugin import PngInfo

from .apoio_testes import sessao_global
from .models import Anexo, Atividade, Bairro, Categoria, Denuncia, Usuario


class DenunciaAnonimaTests(TestCase):
    def setUp(self):
        bairro = Bairro.objects.create(municipio='Goianinha', nome='Centro', descricao='Bairro central')
        categoria = Categoria.objects.create(
            nome='Iluminação', descricao='Luzes públicas', icone='luz', cor='azul',
        )
        self.envio = reverse('denuncia_anonima')
        self.consulta = reverse('denuncia_consulta')
        formulario = self.client.get(self.envio).context['form']
        self.dados = {
            'descricao': 'Poste apagado há três dias',
            'endereco': 'Rua das Flores',
            'bairro': bairro.pk,
            'categoria': categoria.pk,
            'envio': formulario['envio'].value(),
        }

    def test_opcoes_preservam_valores(self):
        self.assertEqual(Denuncia.Status.values, ["Recebida", "Em análise", "Em atendimento", "Resolvida", "Arquivada"])
        self.assertEqual(Denuncia.Prioridade.values, ["Baixa", "Normal", "Alta"])
        self.assertContains(self.client.get(self.envio), "Goianinha · Canguaretama · Natal / RN")

    def test_envia_sem_conta_e_consulta_status_atual(self):
        comprovante = self.client.post(self.envio, {
            **self.dados, 'usuario': 1, 'anonima': 'false', 'status': 'Resolvida',
        })
        denuncia = Denuncia.objects.get()
        self.assertIsNone(denuncia.usuario_id)
        self.assertTrue(denuncia.anonima)
        self.assertEqual(denuncia.status, 'Recebida')
        self.assertContains(comprovante, denuncia.protocolo)
        from base64 import b64decode
        imagem = Image.open(BytesIO(b64decode(str(comprovante.context["qr_png"]))))
        self.assertEqual(imagem.format, "PNG")
        self.assertEqual(imagem.width, imagem.height)
        self.assertEqual(imagem.getpixel((0, 0)), 255)
        self.assertContains(comprovante, "data:image/png;base64,")
        self.assertIn('no-store', comprovante['Cache-Control'])

        denuncia.status = 'Em análise'
        denuncia.save(update_fields=['status'])
        resultado = self.client.post(self.consulta, {
            'protocolo': f' {str(denuncia.protocolo).upper()} ',
        })
        self.assertEqual(resultado.context['andamento'], {
            'status': 'Em análise', 'categoria': denuncia.categoria.nome,
            'data_criacao': denuncia.data_criacao, 'data_atualizacao': denuncia.data_atualizacao,
        })
        self.assertContains(resultado, 'Em análise')
        self.assertContains(resultado, denuncia.categoria.nome)
        self.assertContains(resultado, 'Última atualização')
        self.assertContains(resultado, 'Registrada em')
        self.assertNotContains(resultado, self.dados['descricao'])
        self.assertNotContains(resultado, self.dados['endereco'])
        self.assertIn('no-store', resultado['Cache-Control'])

    def test_reenvio_mantem_a_mesma_denuncia(self):
        self.client.post(self.envio, self.dados)
        comprovante = self.client.post(self.envio, {**self.dados, 'descricao': 'Alterada'})
        denuncia = Denuncia.objects.get()
        self.assertEqual(denuncia.descricao, self.dados['descricao'])
        self.assertContains(comprovante, denuncia.protocolo)
        from base64 import b64decode
        imagem = Image.open(BytesIO(b64decode(str(comprovante.context["qr_png"]))))
        self.assertEqual(imagem.format, "PNG")
        self.assertEqual(imagem.width, imagem.height)
        self.assertEqual(imagem.getpixel((0, 0)), 255)
        self.assertContains(comprovante, "data:image/png;base64,")

    def test_envio_invalido_nao_cria_denuncia(self):
        resposta = self.client.post(self.envio, {**self.dados, 'descricao': ' '})
        self.assertTrue(resposta.context['form'].has_error('descricao'))
        assinatura_invalida = self.client.post(self.envio, {**self.dados, 'envio': 'invalido'})
        self.assertTrue(assinatura_invalida.context['form'].has_error('envio'))
        self.assertFalse(Denuncia.objects.exists())

    def test_consulta_com_protocolo_invalido_ou_desconhecido(self):
        invalido = self.client.post(self.consulta, {'protocolo': 'inválido'})
        self.assertTrue(invalido.context['form'].has_error('protocolo'))
        desconhecido = self.client.post(self.consulta, {
            'protocolo': '6489b88a-ef91-422e-92aa-9b4fbee89089',
        })
        self.assertContains(desconhecido, 'Protocolo não encontrado.')

    def foto_png(self):
        metadados = PngInfo()
        metadados.add_text('Author', 'Informação privada')
        arquivo = BytesIO()
        Image.new('RGB', (12, 12), 'blue').save(arquivo, format='PNG', pnginfo=metadados)
        return SimpleUploadedFile('nome-original.png', arquivo.getvalue(), 'image/png')

    def test_limite_relato(self):
        self.client.post(self.envio, {**self.dados, 'descricao': 'a' * 5001})
        self.assertFalse(Denuncia.objects.exists())
        self.client.post(self.envio, {**self.dados, 'descricao': 'a' * 5000})
        self.assertEqual(len(Denuncia.objects.get().descricao), 5000)

    def test_limite_uma_foto_por_pedido(self):
        resposta = self.client.post(self.envio, {
            **self.dados, 'foto': [self.foto_png(), self.foto_png()],
        })
        self.assertEqual(resposta.status_code, 400)
        self.assertFalse(Denuncia.objects.exists())

    def test_foto_e_limpa_e_reenvio_nao_duplica(self):
        self.client.post(self.envio, {**self.dados, 'foto': self.foto_png()})
        self.client.post(self.envio, {**self.dados, 'foto': self.foto_png()})
        anexo = Anexo.objects.get()
        self.assertEqual(anexo.nome_arquivo, 'foto-da-ocorrencia.png')
        with Image.open(BytesIO(anexo.conteudo)) as foto:
            self.assertEqual(foto.getpixel((0, 0)), (0, 0, 255, 255))
            self.assertNotIn('Author', foto.info)

        consulta = self.client.post(self.consulta, {'protocolo': str(anexo.denuncia.protocolo)})
        self.assertNotContains(consulta, anexo.nome_arquivo)

    def test_foto_invalida_ou_grande_nao_grava_denuncia(self):
        for arquivo in (
            SimpleUploadedFile('falsa.png', b'isto nao e uma imagem', 'image/png'),
            SimpleUploadedFile('grande.png', b'x' * (5 * 1024 * 1024 + 1), 'image/png'),
        ):
            with self.subTest(arquivo=arquivo.name):
                resposta = self.client.post(self.envio, {**self.dados, 'foto': arquivo})
                self.assertTrue(resposta.context['form'].has_error('foto'))
                self.assertFalse(Denuncia.objects.exists())

    def test_falha_ao_gravar_foto_desfaz_envio(self):
        with patch('core.models.Anexo.save', side_effect=IntegrityError):
            with self.assertRaises(IntegrityError):
                self.client.post(self.envio, {**self.dados, 'foto': self.foto_png()})
        self.assertFalse(Denuncia.objects.exists())

    def test_download_requer_acesso_administrativo_a_denuncia(self):
        self.client.post(self.envio, {**self.dados, 'foto': self.foto_png()})
        anexo = Anexo.objects.get()
        download = reverse('admin:core_denuncia_baixar_foto', args=[anexo.denuncia_id, anexo.pk])
        self.assertEqual(self.client.get(download).status_code, 302)
        equipe = get_user_model().objects.create_user(username='equipe', is_staff=True)
        sessao_global(self.client, equipe)
        self.assertEqual(self.client.get(download).status_code, 403)

        equipe.user_permissions.add(Permission.objects.get(
            content_type__app_label='core', codename='view_denuncia',
        ))
        painel = self.client.get(reverse('admin:core_denuncia_change', args=[anexo.denuncia_id]))
        self.assertNotContains(painel, download)
        self.assertEqual(self.client.get(download).status_code, 403)
        equipe.user_permissions.add(Permission.objects.get(
            content_type__app_label='core', codename='baixar_foto',
        ))
        painel = self.client.get(reverse('admin:core_denuncia_change', args=[anexo.denuncia_id]))
        self.assertContains(painel, download)
        self.assertFalse(Atividade.objects.filter(acao='foto').exists())
        resposta = self.client.get(download)
        self.assertEqual(Atividade.objects.get(acao='foto', alvo=anexo.pk).operador_id, equipe.pk)
        self.assertEqual(resposta.status_code, 200)
        self.assertIn('attachment;', resposta['Content-Disposition'])
        self.assertIn('no-store', resposta['Cache-Control'])
        self.assertEqual(b''.join(resposta.streaming_content), anexo.conteudo)
        equipe.user_permissions.remove(Permission.objects.get(
            content_type__app_label='core', codename='view_denuncia',
        ))
        self.assertEqual(self.client.get(download).status_code, 403)


class PainelDenunciasTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.lista = reverse('admin:core_denuncia_changelist')
        cls.equipe = get_user_model().objects.create_user(username='consulta', is_staff=True)
        cls.equipe.user_permissions.add(Permission.objects.get(
            content_type__app_label='core', codename='view_denuncia',
        ))
        cls.categoria = Categoria.objects.create(nome='Iluminação')
        cls.bairro = Bairro.objects.create(nome='Centro')
        cls.denuncia = Denuncia.objects.create(
            protocolo='6489b88a-ef91-422e-92aa-9b4fbee89089', anonima=True,
            descricao='Poste apagado', endereco='Rua das Flores', status='Recebida',
            prioridade='Alta', bairro=cls.bairro, categoria=cls.categoria,
        )
        cls.antiga = Denuncia.objects.create(
            descricao='Buraco na pista', endereco='Praça Central', status='Em análise',
            prioridade='Normal', bairro=Bairro.objects.create(nome='Norte'),
            categoria=Categoria.objects.create(nome='Pavimentação'),
        )
        cls.detalhe = reverse('admin:core_denuncia_change', args=[cls.denuncia.pk])

    def test_resposta_publica_isolada(self):
        self.denuncia.historicos.create(status_antigo="Recebida", status_novo="Em análise",
                                        justificativa="Interna", resposta_cidadao="Em vistoria")
        resposta = self.client.post(reverse("denuncia_consulta"), {"protocolo": self.denuncia.protocolo})
        etapa = resposta.context["etapas"].get()
        self.assertEqual(etapa["resposta_cidadao"], "Em vistoria")
        self.assertContains(resposta, "Em vistoria")
        self.assertNotContains(resposta, "Interna")
        self.assertNotIn("justificativa", etapa)
        self.assertNotIn("operador", etapa)

    def test_painel_restrito(self):
        for url in [self.lista, self.detalhe]:
            self.assertRedirects(self.client.get(url), reverse('admin:login') + '?next=' + url)
        sessao_global(self.client, get_user_model().objects.create_user(username='sem-acesso', is_staff=True))
        for url in [self.lista, self.detalhe]:
            self.assertEqual(self.client.get(url).status_code, 403)

    def test_resumo_e_detalhes_somente_leitura(self):
        sessao_global(self.client, self.equipe)
        self.assertContains(self.client.get(reverse('inicial')), self.lista)
        painel = self.client.get(self.lista)
        self.assertEqual(painel.context['totais_status'], [
            {'status': 'Em análise', 'total': 1}, {'status': 'Recebida', 'total': 1},
        ])
        self.assertContains(painel, self.detalhe)
        self.assertContains(painel, self.denuncia.protocolo)
        self.assertContains(painel, f'#{self.antiga.pk}')
        detalhe = self.client.get(self.detalhe)
        self.assertContains(detalhe, self.denuncia.protocolo)
        self.assertContains(detalhe, 'Rua das Flores')
        self.assertEqual(self.client.post(self.detalhe, {'status': 'Resolvida'}).status_code, 403)

    def test_busca_e_filtros(self):
        sessao_global(self.client, self.equipe)
        for parametros in (
            {'q': self.denuncia.protocolo.upper()},
            {'q': 'poste'},
            {'q': 'Flores'},
            {'status': 'Recebida'},
            {'bairro__id_bairro__exact': self.bairro.pk},
            {'categoria__id_categoria__exact': self.categoria.pk},
            {'prioridade': 'Alta'},
        ):
            with self.subTest(parametros=parametros):
                painel = self.client.get(self.lista, parametros)
                self.assertEqual(list(painel.context['cl'].result_list), [self.denuncia])
                self.assertEqual(painel.context['totais_status'], [{'status': 'Recebida', 'total': 1}])
        vazio = self.client.get(self.lista, {'q': 'poste', 'prioridade': 'Normal'})
        self.assertEqual(vazio.context['cl'].result_count, 0)
        self.assertContains(vazio, 'Nenhuma denúncia encontrada')

    def test_banco_recusa_vinculo_em_denuncia_anonima(self):
        perfil = Usuario.objects.create(nome='Teste')
        with self.assertRaises(IntegrityError), transaction.atomic():
            Denuncia.objects.filter(pk=self.denuncia.pk).update(usuario=perfil)

    def test_atendimento_registra_transicao_e_preserva_sigilo(self):
        sessao_global(self.client, self.equipe)
        url = reverse('admin:core_denuncia_status', args=[self.denuncia.pk])
        dados = {'anterior': 'Recebida', 'status': 'Em análise', 'justificativa': 'Triagem interna'}
        self.assertEqual(self.client.post(url, dados).status_code, 403)
        self.equipe.user_permissions.add(Permission.objects.get(
            content_type__app_label='core', codename='atualizar_status',
        ))
        self.assertContains(self.client.get(self.detalhe), 'Atualizar status')
        self.assertRedirects(self.client.post(url, dados), self.detalhe)
        evento = self.denuncia.historicos.get()
        self.assertEqual(evento.operador, self.equipe)
        self.assertEqual(evento.status_antigo, 'Recebida')
        self.assertEqual(evento.status_novo, 'Em análise')
        self.assertContains(self.client.get(self.detalhe), 'Triagem interna')
        self.client.post(url, {**dados, 'status': 'Resolvida'})
        self.assertEqual(self.denuncia.historicos.count(), 1)
        self.equipe.user_permissions.remove(Permission.objects.get(
            content_type__app_label='core', codename='atualizar_status',
        ))
        leitura = self.client.get(self.detalhe)
        self.assertContains(leitura, 'Recebida → Em análise')
        self.assertNotContains(leitura, 'Triagem interna')
        eventos = Atividade.objects.filter(operador_id=self.equipe.pk, alvo=self.denuncia.pk)
        self.assertEqual(eventos.filter(acao='status').count(), 1)
        self.assertTrue(eventos.filter(acao='consultar').exists())
        self.assertNotIn('Triagem interna', str(list(eventos.values())))
        self.client.logout()
        consulta = self.client.post(reverse('denuncia_consulta'), {'protocolo': self.denuncia.protocolo})
        self.assertContains(consulta, 'Em análise')
        self.assertNotContains(consulta, 'Triagem interna')
        self.assertNotContains(consulta, str(self.denuncia.protocolo))

    def test_status_invalido_ou_sem_motivo_nao_altera_registro(self):
        self.equipe.user_permissions.add(Permission.objects.get(
            content_type__app_label='core', codename='change_denuncia',
        ))
        sessao_global(self.client, self.equipe)
        url = reverse('admin:core_denuncia_status', args=[self.denuncia.pk])
        for status, motivo in [('Outra', 'Teste'), ('Recebida', 'Teste'), ('Resolvida', '  ')]:
            self.client.post(url, {'anterior': 'Recebida', 'status': status, 'justificativa': motivo})
        self.denuncia.refresh_from_db()
        self.assertEqual(self.denuncia.status, 'Recebida')
        self.assertFalse(self.denuncia.historicos.exists())
