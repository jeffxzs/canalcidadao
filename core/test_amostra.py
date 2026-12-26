from django.db.models import F
from django.test import TestCase
from django.utils import timezone

from core.geografia import validar_ponto
from core.models import Denuncia, HistoricoStatus
from scripts.amostra_equipe import criar_amostra


class AmostraTests(TestCase):
    def test_amostra_isolada_e_coerente(self):
        criar_amostra()
        registros = Denuncia.objects.select_related('bairro')
        self.assertEqual(registros.count(), 300)
        self.assertEqual(len({r.bairro.municipio for r in registros}), 3)
        self.assertGreaterEqual(len({r.categoria_id for r in registros}), 5)
        self.assertGreaterEqual(len({r.data_criacao.month for r in registros}), 10)
        self.assertEqual({r.status for r in registros}, set(Denuncia.Status.values))
        for r in registros:
            validar_ponto(r.latitude, r.longitude, r.bairro.municipio)
        self.assertFalse(HistoricoStatus.objects.filter(data_alteracao__lt=F('denuncia__data_criacao')).exists())
        self.assertFalse(HistoricoStatus.objects.filter(data_alteracao__gt=timezone.now()).exists())
        with self.assertRaises(ValueError):
            criar_amostra()
        self.assertEqual(Denuncia.objects.count(), 300)
