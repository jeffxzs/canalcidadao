"""Métricas agregadas para a tela e os relatórios da equipe."""
from datetime import date, datetime, time, timedelta

from django import forms
from django.db.models import Avg, Count, F, OuterRef, Q, Subquery
from django.db.models.functions import Round, TruncMonth
from django.utils import timezone

from .encaminhamento import ENCERRADAS, faixas
from .geografia import MUNICIPIOS
from .models import Categoria, HistoricoStatus


def _meia_noite(dia):
    return timezone.make_aware(datetime.combine(dia, time.min))


class Filtros(forms.Form):
    municipio = forms.ChoiceField(
        label='Município', required=False,
        choices=[('', 'Todos'), *MUNICIPIOS, ('legado', 'Sem município')],
    )
    categoria = forms.ModelChoiceField(
        label='Categoria', required=False, empty_label='Todas',
        queryset=Categoria.objects.order_by('nome'),
    )
    inicio = forms.DateField(label='De', required=False,
                             widget=forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}))
    fim = forms.DateField(label='Até', required=False,
                          widget=forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}))

    def clean(self):
        dados = super().clean()
        if dados.get('inicio') and dados.get('fim') and dados['inicio'] > dados['fim']:
            self.add_error('fim', 'A data final deve ser igual ou posterior à inicial.')
        elif dados.get('inicio') and not dados.get('fim') and dados['inicio'] > timezone.localdate():
            self.add_error('inicio', 'Sem data final, escolha uma data inicial até hoje.')
        return dados

    def aplicar(self, registros):
        valores = self.cleaned_data
        cidade = valores['municipio']
        if cidade:
            registros = registros.filter(bairro__municipio='' if cidade == 'legado' else cidade)
        if valores['categoria']:
            registros = registros.filter(categoria=valores['categoria'])
        if valores['inicio']:
            registros = registros.filter(data_criacao__gte=_meia_noite(valores['inicio']))
        if valores['fim'] and valores['fim'] < date.max:
            seguinte = valores['fim'] + timedelta(days=1)
            registros = registros.filter(data_criacao__lt=_meia_noite(seguinte))
        return registros.order_by()


def _contagens():
    return {
        'total': Count('pk'),
        'resolvidas': Count('pk', filter=Q(status='Resolvida')),
        'arquivadas': Count('pk', filter=Q(status='Arquivada')),
        'localizadas': Count('latitude'),
    }


def _indicadores(linha):
    total = linha['total']
    linha['abertas'] = total - linha['resolvidas'] - linha['arquivadas']
    linha['taxa'] = round(100 * linha['resolvidas'] / total, 1) if total else None
    return linha


def _barras(linhas):
    maior = max((item['total'] for item in linhas), default=0) or 1
    for item in linhas:
        item['percentual'] = round(item['total'] * 100 / maior)
    return linhas


def _meses(registros, inicio, fim):
    ultimo = (fim or timezone.localdate()).replace(day=1)
    indice = ultimo.year * 12 + ultimo.month - 1
    primeiro = inicio.year * 12 + inicio.month - 1 if inicio else 12
    meses = [date(i // 12, i % 12 + 1, 1) for i in range(max(primeiro, indice - 11), indice + 1)]
    contagens = dict(registros.filter(data_criacao__gte=_meia_noite(meses[0])).annotate(
        mes=TruncMonth('data_criacao')
    ).values('mes').annotate(total=Count('pk')).values_list('mes', 'total'))
    por_mes = {mes.date(): total for mes, total in contagens.items()}
    return _barras([{'nome': mes.strftime('%m/%Y'), 'total': por_mes.get(mes, 0)} for mes in meses])


def _desempenho(registros, conclusao):
    abertas = ~Q(status__in=ENCERRADAS)
    avaliadas = Q(status='Resolvida', prazo__isnull=False, finalizada__isnull=False)
    limites = faixas()
    grupos = registros.filter(secretaria__isnull=False).alias(finalizada=Subquery(conclusao)).values(
        'secretaria_id', 'secretaria__nome', 'secretaria__municipio',
    ).annotate(
        abertas=Count('pk', filter=abertas),
        vencidas=Count('pk', filter=abertas & Q(**limites['vencido'])),
        breve=Count('pk', filter=abertas & Q(**limites['breve'])),
        avaliadas=Count('pk', filter=avaliadas),
        pontuais=Count('pk', filter=avaliadas & Q(finalizada__lte=F('prazo'))),
    ).order_by('-vencidas', '-breve', 'secretaria__municipio', 'secretaria__nome')
    linhas = []
    for grupo in grupos:
        grupo['nome'] = f"{grupo['secretaria__nome']} · {grupo['secretaria__municipio']}"
        base = grupo['avaliadas']
        grupo['taxa'] = round(100 * grupo['pontuais'] / base, 1) if base else None
        linhas.append(grupo)
    return linhas


def indicadores(registros, filtros):
    resumo = _indicadores(registros.aggregate(
        **_contagens(), sem_destino=Count('pk', filter=Q(secretaria__isnull=True) & ~Q(status__in=ENCERRADAS)),
    ))
    conclusao = HistoricoStatus.objects.filter(
        denuncia_id=OuterRef('pk'), status_novo='Resolvida', data_alteracao__gte=OuterRef('data_criacao'),
    ).order_by('-data_alteracao', '-pk').values('data_alteracao')[:1]
    tempos = registros.filter(status='Resolvida').annotate(
        duracao=Subquery(conclusao) - F('data_criacao'),
    ).aggregate(media=Avg('duracao'), amostra=Count('duracao'))
    resumo['horas'] = round(tempos['media'].total_seconds() / 3600, 1) if tempos['media'] is not None else None
    resumo['amostra'] = tempos['amostra']
    grupos = {r['bairro__municipio']: r for r in registros.values('bairro__municipio').annotate(**_contagens())}
    cidades = []
    for codigo, nome in [*MUNICIPIOS, ('', 'Sem município')]:
        if filtros['municipio'] and filtros['municipio'] != (codigo or 'legado'):
            continue
        if not codigo and codigo not in grupos and not filtros['municipio']:
            continue
        linha = grupos.get(codigo, dict.fromkeys(_contagens(), 0))
        cidades.append(_indicadores(dict(linha, nome=nome, filtro=codigo or 'legado')))

    def distribuicao(campo):
        return _barras(list(registros.values(nome=F(campo)).annotate(total=Count('pk')).order_by('-total', 'nome')))

    bairros = registros.values('bairro__nome', 'bairro__municipio').annotate(
        total=Count('pk')).order_by('-total', 'bairro__nome', 'bairro__municipio')[:10]
    return {
        'secretarias': _desempenho(registros, conclusao),
        'resumo': resumo, 'cidades': cidades, 'meses': _meses(registros, filtros.get("inicio"), filtros["fim"]),
        'categorias': distribuicao('categoria__nome'), 'situacoes': distribuicao('status'),
        'bairros': _barras([{'nome': r['bairro__nome'] + ' · ' + (r['bairro__municipio'] or 'Sem município'),
                             'total': r['total']} for r in bairros]),
    }


def densidade(registros):
    # Células de aproximadamente 1,1 km no RN. Sem identificadores ou coordenadas exatas.
    celulas = registros.filter(latitude__isnull=False).values(
        y=Round('latitude', 2), x=Round('longitude', 2),
    ).annotate(total=Count('pk')).order_by('y', 'x')
    return [[float(r['y']), float(r['x']), r['total']] for r in celulas]
