import csv
from datetime import timedelta
from io import StringIO

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .apoio_testes import sessao_equipe
from .models import Atividade, Bairro, Categoria, Denuncia


class TerritorialTests(TestCase):
    def setUp(self):
        self.url = reverse('admin:core_denuncia_territorio')
        self.conta = get_user_model().objects.create_user('analista', is_staff=True)
        self.categoria = Categoria.objects.create(nome='=Exemplo')
        self.bairro = Bairro.objects.get(municipio='Goianinha', nome='Centro')
        self.resolvida = self.criar(self.bairro, 'Resolvida', latitude='-6.266170', longitude='-35.209690')
        self.criar(self.bairro, 'Recebida', latitude='-6.266171', longitude='-35.209691')
        self.criar(Bairro.objects.create(nome='Antigo'), 'Arquivada')
        for horas in (1, 3):
            evento = self.resolvida.historicos.create(status_antigo='Recebida', status_novo='Resolvida')
            self.resolvida.historicos.filter(pk=evento.pk).update(
                data_alteracao=self.resolvida.data_criacao + timedelta(hours=horas))
        sessao_equipe(self.client, self.conta)

    def criar(self, bairro, status, **campos):
        return Denuncia.objects.create(
            bairro=bairro, categoria=self.categoria, descricao='Descrição sigilosa',
            endereco='Via privada', status=status, prioridade='Normal', anonima=True, **campos,
        )

    def permitir(self, *nomes):
        self.conta.user_permissions.add(*Permission.objects.filter(
            codename__in=nomes, content_type__app_label='core'))

    def test_permissoes_independentes(self):
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.permitir('view_denuncia')
        resposta = self.client.get(self.url)
        self.assertContains(resposta, 'Sem município')
        self.assertNotContains(resposta, 'id="calor"')
        self.assertIn('no-store', resposta['Cache-Control'])
        for formato in ('pdf', 'csv'):
            self.assertEqual(self.client.get(self.url, {'formato': formato}).status_code, 403)
        self.permitir('ver_mapa')
        resposta = self.client.get(self.url)
        self.assertEqual(len(resposta.context['calor']), 1)
        self.assertEqual(resposta.context['calor'][0][2], 2)
        self.assertNotContains(resposta, '-6.26617')
        self.assertNotContains(resposta, 'Descrição sigilosa')

    def test_resumo_sem_duplicar_historico(self):
        self.permitir('view_denuncia')
        resumo = self.client.get(self.url).context['dados']['resumo']
        self.assertEqual((resumo['total'], resumo['abertas'], resumo['resolvidas']), (3, 1, 1))
        self.assertEqual(resumo['horas'], 3)
        self.assertEqual(resumo['taxa'], 33.3)
        hoje = timezone.localdate().isoformat()
        dados = self.client.get(self.url, {'municipio': 'Goianinha', 'inicio': hoje, 'fim': hoje,
                                           'categoria': self.categoria.pk}).context['dados']
        self.assertEqual(dados['resumo']['total'], 2)
        self.assertEqual(dados['resumo']['taxa'], 50)
        self.assertEqual(len(dados["meses"]), 1)
        self.assertEqual(dados['meses'][-1]['total'], 2)
        vazio = self.client.get(self.url, {'municipio': 'Natal'})
        self.assertContains(vazio, 'Nenhuma denúncia')
        self.assertIsNone(vazio.context['dados']['resumo']['taxa'])

    def test_exportacao_filtrada_e_auditada(self):
        self.permitir('view_denuncia', 'exportar_relatorio')
        resposta = self.client.get(self.url, {'formato': 'csv', 'municipio': 'Goianinha'})
        texto = resposta.content.decode('utf-8-sig')
        linhas = list(csv.reader(StringIO(texto), delimiter=';'))
        self.assertIn("'=Exemplo", texto)
        self.assertNotIn('Via privada', texto)
        self.assertNotIn('-6.26617', texto)
        self.assertIn('Goianinha', texto)
        self.assertTrue(any('2' in linha and 'Goianinha' in linha for linha in linhas))
        pdf = self.client.get(self.url, {'formato': 'pdf'})
        self.assertTrue(pdf.content.startswith(b'%PDF'))
        self.assertIn('attachment', pdf['Content-Disposition'])
        self.assertEqual(Atividade.objects.filter(acao='exportar', operador_id=self.conta.pk).count(), 2)

    def test_filtros_invalidos_nao_exportam(self):
        self.permitir('view_denuncia', 'exportar_relatorio')
        for filtro in [{'inicio': '2026-02-01', 'fim': '2026-01-01'}, {'municipio': 'Outro'},
                       {'categoria': 'abc'}, {'inicio': 'invalido'}]:
            self.assertEqual(self.client.get(self.url, {**filtro, 'formato': 'csv'}).status_code, 400)
        self.assertEqual(self.client.post(self.url).status_code, 405)
