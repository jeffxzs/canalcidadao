"""Diagnóstico de cobertura das regras, sem consultar denúncias individuais."""
from django.core.management.base import BaseCommand, CommandError

from core.geografia import MUNICIPIOS
from core.models import Categoria, RegraTriagem


def impedimento(regra):
    if regra is None:
        return 'sem regra'
    if not regra.ativa:
        return 'regra inativa'
    if regra.secretaria.municipio != regra.municipio:
        return 'secretaria de outro município'
    if not regra.secretaria.ativa:
        return 'secretaria inativa'
    return None


class Command(BaseCommand):
    help = 'Mostra quais categorias exigem triagem manual em cada município.'

    def add_arguments(self, parser):
        parser.add_argument('--municipio', choices=dict(MUNICIPIOS))
        parser.add_argument('--exigir-automatica', action='store_true',
                            help='Retorna erro se houver alguma categoria sem destino automático.')

    def handle(self, *args, **options):
        cidades = [options['municipio']] if options['municipio'] else sorted(dict(MUNICIPIOS))
        categorias = list(Categoria.objects.order_by('nome', 'pk').values_list('pk', 'nome'))
        if not categorias:
            raise CommandError('Nenhuma categoria cadastrada. Cadastre as categorias antes da conferência.')
        regras = {
            (r.municipio, r.categoria_id): r
            for r in RegraTriagem.objects.filter(municipio__in=cidades).select_related('secretaria')
        }
        pendentes = 0
        for cidade in cidades:
            manuais = []
            for pk, nome in categorias:
                motivo = impedimento(regras.get((cidade, pk)))
                if motivo:
                    manuais.append(f'  #{pk} {nome} — {motivo}')
            pendentes += len(manuais)
            self.stdout.write(f'{cidade}: {len(categorias) - len(manuais)}/{len(categorias)} '
                              'categorias com encaminhamento automático')
            for linha in manuais:
                self.stdout.write(linha)
        if pendentes and options['exigir_automatica']:
            raise CommandError(f'Pares de município e categoria que exigem triagem manual: {pendentes}.')
