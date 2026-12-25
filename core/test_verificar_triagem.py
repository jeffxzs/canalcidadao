from io import StringIO

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from .models import Categoria, RegraTriagem, Secretaria


class VerificarTriagemTests(TestCase):
    def setUp(self):
        self.saida = StringIO()
        self.setor = Secretaria.objects.create(nome='Obras', municipio='Natal', prazo_dias=3)

    def executar(self, **opcoes):
        call_command('verificar_triagem', stdout=self.saida, **opcoes)
        return self.saida.getvalue()

    def regra(self, nome, ativa=True):
        return RegraTriagem.objects.create(
            municipio='Natal', categoria=Categoria.objects.create(nome=nome),
            secretaria=self.setor, ativa=ativa,
        )

    def test_sem_categorias_nao_indica_cobertura_completa(self):
        with self.assertRaisesMessage(CommandError, 'Nenhuma categoria'):
            self.executar()

    def test_relatorio_geral_sem_escrita_ou_consultas_por_categoria(self):
        self.regra('Iluminação')
        self.regra('Limpeza', ativa=False)
        with self.assertNumQueries(2):
            texto = self.executar()
        self.assertIn('Natal: 1/2', texto)
        self.assertIn('Goianinha: 0/2', texto)
        self.assertIn('Canguaretama: 0/2', texto)
        self.assertIn('Limpeza — regra inativa', texto)
        self.assertEqual(texto.count('sem regra'), 4)
        self.assertEqual(RegraTriagem.objects.count(), 2)

    def test_exigir_automatica_considera_apenas_o_municipio_selecionado(self):
        self.regra('Limpeza')
        texto = self.executar(municipio='Natal', exigir_automatica=True)
        self.assertIn('Natal: 1/1', texto)
        self.assertNotIn('Goianinha', texto)

    def test_destino_invalido_exige_triagem_manual(self):
        self.regra('Limpeza')
        for mudanca, motivo in [
            ({'ativa': False}, 'secretaria inativa'),
            ({'ativa': True, 'municipio': 'Goianinha'}, 'secretaria de outro município'),
        ]:
            with self.subTest(motivo=motivo):
                Secretaria.objects.filter(pk=self.setor.pk).update(**mudanca)
                self.saida = StringIO()
                with self.assertRaisesMessage(CommandError, 'triagem manual'):
                    self.executar(municipio='Natal', exigir_automatica=True)
                self.assertIn(motivo, self.saida.getvalue())
