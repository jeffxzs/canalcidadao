from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .apoio_testes import sessao_global
from .models import Atividade, Bairro, Categoria, Denuncia


class MapaTests(TestCase):
    def setUp(self):
        self.url = reverse('denuncia_anonima')
        self.dados = {
            'envio': self.client.get(self.url).context['form']['envio'].value(),
            'categoria': Categoria.objects.create(nome='Limpeza').pk,
            'bairro': Bairro.objects.create(municipio='Goianinha', nome='Centro').pk,
            'descricao': 'Exemplo', 'endereco': 'Rua Central',
            'latitude': '-6.266170', 'longitude': '-35.209690',
        }

    def test_ponto_nao_aparece_na_consulta_e_reenvio_nao_move(self):
        self.client.post(self.url, self.dados)
        self.client.post(self.url, {**self.dados, 'latitude': '-6.2662'})
        denuncia = Denuncia.objects.get()
        self.assertEqual(str(denuncia.latitude), self.dados['latitude'])
        resultado = self.client.post(reverse('denuncia_consulta'), {'protocolo': denuncia.protocolo})
        self.assertContains(resultado, 'Recebida')
        self.assertNotContains(resultado, self.dados['latitude'])

    def test_recusa_pontos_invalidos(self):
        for lat, lng in [('', '1'), ('1', ''), ('91', '1'), ('1', '181'), ('NaN', '0')]:
            with self.subTest(lat=lat, lng=lng):
                resposta = self.client.post(self.url, {**self.dados, 'latitude': lat, 'longitude': lng})
                self.assertTrue(resposta.context['form'].errors)
                self.assertFalse(Denuncia.objects.exists())

    def test_restricao_no_banco(self):
        self.client.post(self.url, self.dados)
        for mudanca in [{'latitude': None}, {'longitude': 181}]:
            with self.assertRaises(IntegrityError), transaction.atomic():
                Denuncia.objects.update(**mudanca)

    def test_acesso_e_filtros_do_painel(self):
        self.client.post(self.url, self.dados)
        equipe = get_user_model().objects.create_user('consulta', is_staff=True)
        equipe.user_permissions.add(Permission.objects.get(codename='view_denuncia'))
        sessao_global(self.client, equipe)
        lista = reverse('admin:core_denuncia_changelist')
        detalhe = reverse('admin:core_denuncia_change', args=[Denuncia.objects.get().pk])
        for url in [lista, detalhe]:
            self.assertNotContains(self.client.get(url), 'id="pontos-mapa"')
        equipe.user_permissions.add(Permission.objects.get(codename='ver_mapa'))
        for url in [lista, detalhe]:
            self.assertContains(self.client.get(url), 'id="pontos-mapa"')
        self.assertEqual(Atividade.objects.filter(recurso='core.denuncia.mapa').count(), 1)
        for filtro in [{'status__exact': 'Resolvida'}, {'bairro__municipio__exact': 'Natal'}]:
            filtrada = self.client.get(lista, filtro)
            self.assertNotContains(filtrada, 'id="pontos-mapa"')

    def test_municipios_da_cobertura_e_divergencias(self):
        from .geografia import validar_ponto
        from django.core.exceptions import ValidationError
        for cidade, lat, lng in [
            ('Natal', -5.795, -35.20944), ('Goianinha', -6.26617, -35.20969),
            ('Canguaretama', -6.38, -35.12889),
        ]:
            with self.subTest(cidade=cidade):
                validar_ponto(lat, lng, cidade)
        for lat, lng in [('-5.795', '-35.20944'), ('-6.38', '-35.12889'), ('-5', '-35')]:
            resposta = self.client.post(self.url, {**self.dados, 'latitude': lat, 'longitude': lng})
            self.assertContains(resposta, 'fora do município')
        with self.assertRaises(ValidationError):
            validar_ponto(-6.38, -35.12889, '')
        self.assertFalse(Denuncia.objects.exists())

    def test_mapa_privado_apenas_para_titular(self):
        from .models import Usuario
        conta = get_user_model().objects.create_user('titular')
        Usuario.objects.create(conta=conta, nome='Titular')
        self.client.force_login(conta)
        url = reverse('denuncia_identificada')
        token = self.client.get(url).context['form']['envio'].value()
        detalhe = self.client.post(url, {**self.dados, 'envio': token}).url
        self.assertContains(self.client.get(detalhe), 'id="pontos-mapa"')
        self.client.force_login(get_user_model().objects.create_user('outra'))
        self.assertEqual(self.client.get(detalhe).status_code, 404)
