from datetime import timedelta

from django import forms
from django.contrib import admin
from django.db.models import Count, Q
from django.utils import timezone

from .atividades import Acao, registrar
from .models import Denuncia, Notificacao, Secretaria

ENCERRADAS = ('Resolvida', 'Arquivada')
SITUACOES = {
    'pendente': 'Sem encaminhamento',
    'vencido': 'Prazo vencido',
    'breve': 'Vence em até 24 h',
    'em_dia': 'Mais de 24 h',
}


def situacao(denuncia):
    if denuncia.status in ENCERRADAS:
        return 'Encerrada'
    if not denuncia.prazo:
        return SITUACOES['pendente']
    restante = denuncia.prazo - timezone.now()
    if restante <= timedelta():
        return SITUACOES['vencido']
    return SITUACOES['breve' if restante <= timedelta(days=1) else 'em_dia']


def faixas():
    agora = timezone.now()
    limite = agora + timedelta(days=1)
    return {
        'pendente': {'secretaria__isnull': True},
        'vencido': {'prazo__lte': agora},
        'breve': {'prazo__gt': agora, 'prazo__lte': limite},
        'em_dia': {'prazo__gt': limite},
    }


def alertas(registros):
    contagens = {nome: Count('pk', filter=Q(**condicao))
                 for nome, condicao in faixas().items() if nome != 'em_dia'}
    return registros.exclude(status__in=ENCERRADAS).aggregate(**contagens)


class FiltroPrazo(admin.SimpleListFilter):
    title = 'prazo de atendimento'
    parameter_name = 'sla'

    def lookups(self, request, model_admin):
        return SITUACOES.items()

    def queryset(self, request, queryset):
        filtros = faixas()
        if self.value() in filtros:
            return queryset.exclude(status__in=ENCERRADAS).filter(**filtros[self.value()])
        return queryset


class EncaminharForm(forms.Form):
    secretaria = forms.ModelChoiceField(
        label='Secretaria de destino', queryset=Secretaria.objects.none(), empty_label='Escolha uma secretaria',
    )
    motivo = forms.CharField(label='Motivo interno', max_length=1000, widget=forms.Textarea(attrs={'rows': 3}))
    versao = forms.IntegerField(widget=forms.HiddenInput, min_value=0)

    def __init__(self, denuncia, data=None):
        self.denuncia = denuncia
        self.versao = denuncia.encaminhamentos.values_list('pk', flat=True).first() or 0
        super().__init__(data, initial={'versao': self.versao})
        self.fields['secretaria'].queryset = Secretaria.objects.filter(
            ativa=True, municipio=denuncia.bairro.municipio,
        ).exclude(pk=denuncia.secretaria_id)

    def clean(self):
        dados = super().clean()
        if self.denuncia.status in ENCERRADAS or not self.denuncia.bairro.municipio:
            raise forms.ValidationError('Só é possível encaminhar denúncias abertas com município definido.')
        if dados.get('versao') != self.versao:
            raise forms.ValidationError('Outro encaminhamento foi registrado. Confira o histórico atualizado.')
        return dados

    def registrar(self, operador):
        # A denúncia e o formulário são lidos dentro da mesma transação de escrita.
        denuncia = self.denuncia
        destino = self.cleaned_data['secretaria']
        agora = timezone.now()
        prazo = denuncia.prazo or agora + timedelta(days=destino.prazo_dias)
        Denuncia.objects.filter(pk=denuncia.pk).update(secretaria=destino, prazo=prazo, data_atualizacao=agora)
        denuncia.encaminhamentos.create(
            operador=operador, secretaria=destino, destino=str(destino), motivo=self.cleaned_data['motivo'],
        )
        registrar(operador.pk, Acao.ENCAMINHAR, 'core.denuncia', denuncia.pk)
        if denuncia.usuario_id and not denuncia.anonima:
            Notificacao.objects.create(
                denuncia=denuncia, usuario_id=denuncia.usuario_id, tipo='encaminhamento',
                titulo=f'Denúncia #{denuncia.pk}', mensagem=f'Denúncia encaminhada para {destino}.',
            )
