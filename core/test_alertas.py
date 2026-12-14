from datetime import timedelta
from io import StringIO
import json
import os
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core import mail
from django.core.management import call_command, CommandError
from django.test import TestCase
from django.utils import timezone
from django_otp.plugins.otp_totp.models import TOTPDevice

from .models import AcessoMunicipal, Bairro, Categoria, Denuncia, Secretaria


class AlertasTests(TestCase):
    def setUp(self):
        self.conta = get_user_model().objects.create_user('equipe', email='equipe@example.com', is_staff=True)
        self.conta.user_permissions.add(Permission.objects.get(codename='view_denuncia'))
        self.dispositivo = TOTPDevice.objects.create(user=self.conta, confirmed=True)
        self.setor = Secretaria.objects.create(municipio='Natal', nome='Obras', prazo_dias=3)
        self.setor.servidores.add(self.conta)
        self.dados = dict(categoria=Categoria.objects.create(nome='Teste'), anonima=True,
                          descricao='Informação privada', endereco='Rua privada', status='Recebida',
                          bairro=Bairro.objects.get(municipio='Natal', nome='Tirol'))
        self.caso = Denuncia.objects.create(**self.dados, secretaria=self.setor, prazo=timezone.now())
        self.config = {str(self.conta.pk): self.conta.email}
        self.saida = StringIO()

    def rodar(self, enviar=True):
        with patch.dict(os.environ, CIDADAON_ALERTAS=json.dumps(self.config)):
            call_command('alertas_prazo', enviar=enviar, stdout=self.saida)

    def test_simulacao_e_repeticao(self):
        self.rodar(False)
        self.assertEqual(len(mail.outbox), 0)
        self.rodar()
        self.rodar()
        self.assertEqual(len(mail.outbox), 1)
        mensagem = mail.outbox[0]
        self.assertEqual(mensagem.to, [self.conta.email])
        self.assertIn('Vencidas: 1', mensagem.body)
        self.assertNotIn('privada', mensagem.body)
        self.assertNotIn(self.conta.email, self.saida.getvalue())

    def test_recorte_e_faixas(self):
        Denuncia.objects.create(**self.dados)
        for horas, status in [(4, 'Recebida'), (28, 'Recebida'), (-2, 'Resolvida'), (-1, 'Arquivada')]:
            Denuncia.objects.create(**{**self.dados, 'status': status}, secretaria=self.setor,
                                    prazo=timezone.now()+timedelta(hours=horas))
        self.rodar()
        corpo = mail.outbox[0].body
        for trecho in ['Vencidas: 1', 'Vencem em até 24 h: 1', 'Sem encaminhamento: 0']:
            self.assertIn(trecho, corpo)

    def test_revogacao_e_municipio(self):
        self.setor.servidores.clear()
        self.rodar()
        self.assertFalse(mail.outbox)
        AcessoMunicipal.objects.create(conta=self.conta, municipio='Natal')
        self.rodar()
        self.assertEqual(len(mail.outbox), 1)

    def test_bloqueia_endereco_trocado_conta_inativa_e_ausencia_de_2fa(self):
        for campo, valor in [('email', 'outro@example.com'), ('is_active', False), ('is_staff', False)]:
            with self.subTest(campo=campo):
                original = getattr(self.conta, campo)
                setattr(self.conta, campo, valor)
                self.conta.save()
                with self.assertRaises(CommandError):
                    self.rodar()
                setattr(self.conta, campo, original)
                self.conta.save()
        self.dispositivo.delete()
        with self.assertRaises(CommandError):
            self.rodar()
        self.assertFalse(mail.outbox)

    def test_falha_smtp_nao_repete_entrega_incerta(self):
        with patch('django.core.mail.EmailMessage.send', side_effect=OSError('privado')):
            with self.assertRaises(CommandError) as erro:
                self.rodar()
        self.assertNotIn('privado', str(erro.exception))
        with self.assertRaises(CommandError):
            self.rodar()
        self.assertFalse(mail.outbox)

    def test_sem_permissao(self):
        self.conta.user_permissions.clear()
        with self.assertRaises(CommandError):
            self.rodar()
        self.assertFalse(mail.outbox)

    def test_dia_seguinte_permite_novo_resumo(self):
        self.rodar()
        amanha = timezone.localdate() + timedelta(days=1)
        with patch('core.management.commands.alertas_prazo.timezone.localdate', return_value=amanha):
            self.rodar()
        self.assertEqual(len(mail.outbox), 2)

    def test_configuracao_invalida_nao_produz_envio_parcial(self):
        for config in [{}, ['teste'], {'0': 'equipe@example.com'}, {**self.config, '12': 'inválido'},
                       {**self.config, '123': self.conta.email.upper()}]:
            with self.subTest(config=config):
                self.config = config
                with self.assertRaisesMessage(CommandError, 'CIDADAON_ALERTAS'):
                    self.rodar()
        self.assertFalse(mail.outbox)

    def test_sem_alerta_apos_encerramento(self):
        self.caso.status = 'Resolvida'
        self.caso.save()
        self.rodar()
        self.assertFalse(mail.outbox)
        self.assertIn('sem_alertas=1', self.saida.getvalue())

    def test_nao_mistura_recortes_no_envio(self):
        outra = get_user_model().objects.create_user('outra', email='outra@example.com', is_staff=True)
        outra.user_permissions.add(Permission.objects.get(codename='view_denuncia'))
        TOTPDevice.objects.create(user=outra, confirmed=True)
        AcessoMunicipal.objects.create(conta=outra, municipio='Goianinha')
        bairro = Bairro.objects.get(municipio='Goianinha', nome='Centro')
        Denuncia.objects.create(**{**self.dados, 'bairro': bairro})
        self.config[str(outra.pk)] = outra.email
        self.rodar()
        self.assertEqual(len(mail.outbox), 2)
        por_conta = {m.to[0]: m for m in mail.outbox}
        self.assertIn('Sem encaminhamento: 1', por_conta[outra.email].body)
        self.assertIn('Vencidas: 0', por_conta[outra.email].body)
        self.assertIn('Sem encaminhamento: 0', por_conta[self.conta.email].body)
        self.assertEqual(por_conta[self.conta.email].to, [self.conta.email])
