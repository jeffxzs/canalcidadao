from uuid import UUID, uuid4

from django import forms
from django.core import signing
from .models import (
    Categoria,
    Bairro,
    Usuario,
    Denuncia,
    Anexo,
    HistoricoStatus,
    Notificacao
)


class CategoriaForm(forms.ModelForm):
    class Meta:
        model = Categoria
        fields = ['nome', 'descricao', 'icone', 'cor']


class BairroForm(forms.ModelForm):
    class Meta:
        model = Bairro
        fields = ['nome', 'descricao']


class UsuarioForm(forms.ModelForm):
    class Meta:
        model = Usuario
        fields = [
            'nome',
            'email',
            'cpf',
            'tipo_usuario',
            'ativo'
        ]


class DenunciaForm(forms.ModelForm):
    class Meta:
        model = Denuncia
        fields = [
            'usuario',
            'anonima',
            'descricao',
            'status',
            'prioridade',
            'latitude',
            'longitude',
            'endereco',
            'categoria',
            'bairro',
            'avaliacao'
        ]


class DenunciaAnonimaForm(forms.ModelForm):
    envio = forms.CharField(widget=forms.HiddenInput, max_length=150)
    SALT_ENVIO = 'core.denuncia-anonima'

    class Meta:
        model = Denuncia
        fields = ['descricao', 'endereco', 'bairro', 'categoria']
        labels = {'descricao': 'Descrição da ocorrência', 'endereco': 'Endereço da ocorrência'}

    @classmethod
    def novo_envio(cls):
        return signing.dumps(uuid4().hex, salt=cls.SALT_ENVIO)

    def clean_envio(self):
        try:
            return UUID(signing.loads(self.cleaned_data['envio'], salt=self.SALT_ENVIO))
        except (signing.BadSignature, ValueError) as erro:
            raise forms.ValidationError('Abra um novo formulário e tente novamente.') from erro


class ConsultaProtocoloForm(forms.Form):
    protocolo = forms.UUIDField(
        label='Protocolo',
        widget=forms.TextInput(attrs={
            'autocomplete': 'off', 'autocapitalize': 'off', 'spellcheck': 'false',
        }),
        error_messages={'invalid': 'Informe um protocolo válido.'},
    )


class AnexoForm(forms.ModelForm):
    class Meta:
        model = Anexo
        fields = [
            'denuncia',
            'nome_arquivo',
            'caminho_arquivo'
        ]


class HistoricoStatusForm(forms.ModelForm):
    class Meta:
        model = HistoricoStatus
        fields = [
            'denuncia',
            'status_antigo',
            'status_novo',
            'usuario_alteracao',
            'justificativa'
        ]


class NotificacaoForm(forms.ModelForm):
    class Meta:
        model = Notificacao
        fields = [
            'usuario',
            'denuncia',
            'titulo',
            'mensagem',
            'tipo',
            'lida'
        ]
