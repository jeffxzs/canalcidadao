from datetime import timedelta

from django import forms
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.db.models import Count, Q
from django.utils import timezone

from .atividades import Acao, registrar
from .models import Denuncia, Notificacao, RegraTriagem, Secretaria

ENCERRADAS = (Denuncia.Status.RESOLVIDA, Denuncia.Status.ARQUIVADA)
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
        encaminhar(self.denuncia, self.cleaned_data['secretaria'], self.cleaned_data['motivo'], operador)


def encaminhar(denuncia, destino, motivo, operador):
    """Executado dentro da transação de cadastro ou transferência."""
    agora = timezone.now()
    prazo = denuncia.prazo or agora + timedelta(days=destino.prazo_dias)
    if denuncia.responsavel_id:
        atribuir(denuncia, None, operador)
    denuncia.secretaria = destino
    denuncia.prazo = prazo
    Denuncia.objects.filter(pk=denuncia.pk).update(secretaria=destino, prazo=prazo, data_atualizacao=agora)
    denuncia.encaminhamentos.create(
        operador=operador, secretaria=destino, destino=str(destino), motivo=motivo,
    )
    registrar(operador.pk if operador else None, Acao.ENCAMINHAR if operador else Acao.AUTOMATICO,
              'core.denuncia', denuncia.pk)
    if denuncia.usuario_id and not denuncia.anonima:
        Notificacao.objects.create(
            denuncia=denuncia, usuario_id=denuncia.usuario_id, tipo='encaminhamento',
            titulo=f'Denúncia #{denuncia.pk}', mensagem=f'Denúncia encaminhada para {destino}.',
        )


def triar_nova(denuncia):
    cidade = denuncia.bairro.municipio
    if not cidade or denuncia.secretaria_id or denuncia.status in ENCERRADAS:
        return
    regra = RegraTriagem.objects.select_related('secretaria').filter(
        municipio=cidade, categoria_id=denuncia.categoria_id, ativa=True,
        secretaria__municipio=cidade, secretaria__ativa=True,
    ).first()
    if regra:
        encaminhar(denuncia, regra.secretaria, f'Regra #{regra.pk} · {regra}', None)


def atribuir(denuncia, responsavel, operador):
    denuncia.responsavel = responsavel
    Denuncia.objects.filter(pk=denuncia.pk).update(responsavel=responsavel)
    denuncia.atribuicoes.create(operador=operador, responsavel=responsavel, destino=str(denuncia.secretaria))
    registrar(operador.pk, Acao.ATRIBUIR, 'core.denuncia', denuncia.pk)


class AtribuirForm(forms.Form):
    responsavel = forms.ModelChoiceField(
        label='Servidor responsável', queryset=get_user_model().objects.none(),
        required=False, empty_label='Sem responsável',
    )
    destino = forms.IntegerField(widget=forms.HiddenInput)
    versao = forms.IntegerField(widget=forms.HiddenInput)

    def __init__(self, denuncia, data=None):
        self.denuncia = denuncia
        self.versao = denuncia.atribuicoes.values_list('pk', flat=True).first() or 0
        self.destino = denuncia.encaminhamentos.values_list('pk', flat=True).first()
        super().__init__(data, initial={
            'responsavel': denuncia.responsavel_id, 'versao': self.versao, 'destino': self.destino,
        })
        self.fields['responsavel'].queryset = denuncia.secretaria.servidores.filter(
            is_active=True, is_staff=True,
        ).order_by('username')

    def clean(self):
        dados = super().clean()
        if dados.get('versao') != self.versao or dados.get('destino') != self.destino:
            raise forms.ValidationError('A atribuição ou o destino mudou. Atualize a página.')
        if 'responsavel' not in self.data:
            raise forms.ValidationError('Informe o responsável ou selecione a opção sem responsável.')
        servidor = dados.get('responsavel')
        if servidor and not (servidor.has_perm('core.view_denuncia') or servidor.has_perm('core.change_denuncia')):
            raise forms.ValidationError('O servidor precisa ter permissão de consulta às denúncias.')
        if servidor == self.denuncia.responsavel:
            raise forms.ValidationError('Escolha outro responsável.')
        return dados
