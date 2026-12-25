from io import BytesIO
from uuid import UUID, uuid4

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, BaseUserCreationForm
from django.core import signing
from django_otp import verify_token
from django_otp.plugins.otp_totp.models import TOTPDevice
from django.db.models import Q
from PIL import Image, ImageOps
from .models import (
    Categoria,
    Bairro,
    Usuario,
    Denuncia,
    Anexo,
    HistoricoStatus,
    Notificacao
)


class CadastroCidadaoForm(BaseUserCreationForm):
    nome = forms.CharField(label='Nome completo', max_length=150, widget=forms.TextInput(
        attrs={'autocomplete': 'name'},
    ))
    email = forms.EmailField(label='E-mail', max_length=150, widget=forms.EmailInput(
        attrs={'autocomplete': 'email'},
    ))

    class Meta:
        model = get_user_model()
        fields = ('nome', 'email')

    def clean_nome(self):
        nome = self.cleaned_data['nome']
        self.instance.first_name = nome
        return nome

    def clean_email(self):
        email = self._meta.model.normalize_username(self.cleaned_data['email']).lower()
        if self._meta.model.objects.filter(Q(username__iexact=email) | Q(email__iexact=email)).exists():
            raise forms.ValidationError('Este e-mail já está cadastrado.')
        self.instance.username = email
        return email


class LoginComSegundoFator(AuthenticationForm):
    otp = forms.RegexField(
        label='Código do autenticador (somente equipe)', required=False,
        regex=r'^[0-9]{6}$', max_length=6,
        widget=forms.PasswordInput(attrs={'autocomplete': 'one-time-code', 'inputmode': 'numeric'}),
        error_messages={'invalid': 'Informe os seis dígitos do autenticador.'},
    )

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not (user.is_staff or user.is_superuser):
            return
        codigo = self.cleaned_data.get('otp')
        dispositivo = TOTPDevice.objects.filter(user=user, confirmed=True).first()
        if not codigo or not dispositivo or not verify_token(user, dispositivo.persistent_id, codigo):
            raise forms.ValidationError('Confira seus dados e o código do autenticador da equipe.')
        user.otp_device = dispositivo


class LoginAdminForm(LoginComSegundoFator):
    def confirm_login_allowed(self, user):
        if not user.is_staff:
            raise self.get_invalid_login_error()
        super().confirm_login_allowed(user)


class EntrarForm(LoginComSegundoFator):
    lembrar = forms.BooleanField(label='Manter minha sessão neste dispositivo', required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = 'E-mail ou usuário da equipe'

    def clean_username(self):
        identificador = self.cleaned_data['username']
        return identificador.lower() if '@' in identificador else identificador


class CategoriaForm(forms.ModelForm):
    class Meta:
        model = Categoria
        fields = ['nome', 'descricao', 'icone', 'cor']


class BairroForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['municipio'].required = not self.instance.pk or bool(self.instance.municipio)

    class Meta:
        model = Bairro
        fields = ['nome', 'municipio', 'descricao']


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


class RegistroDenunciaForm(forms.ModelForm):
    descricao = forms.CharField(
        label='Descrição da ocorrência', max_length=5000, widget=forms.Textarea,
        help_text='Até 5.000 caracteres. Evite incluir dados pessoais.',
    )
    envio = forms.CharField(widget=forms.HiddenInput, max_length=150)
    foto = forms.FileField(
        label='Foto da ocorrência (opcional)',
        required=False,
        help_text='JPEG ou PNG, até 5 MB e 16 megapixels.',
        widget=forms.ClearableFileInput(attrs={'accept': 'image/jpeg,image/png'}),
    )
    SALT_ENVIO = 'core.denuncia-anonima'
    LIMITE_FOTO_BYTES = 5 * 1024 * 1024
    LIMITE_FOTO_PIXELS = 16_000_000

    class Meta:
        model = Denuncia
        fields = ['descricao', 'endereco', 'bairro', 'categoria', 'latitude', 'longitude']
        widgets = {'latitude': forms.HiddenInput(), 'longitude': forms.HiddenInput()}
        labels = {'endereco': 'Endereço da ocorrência'}

    def __init__(self, *args, perfil=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['bairro'].queryset = Bairro.objects.exclude(municipio='').order_by('municipio', 'nome')
        self.fields['bairro'].label = 'Bairro e município'
        self.fields['bairro'].empty_label = 'Escolha o bairro e o município'
        self.fields['categoria'].empty_label = 'Escolha a categoria'
        self.fields['descricao'].widget.attrs.update({
            'rows': 4, 'placeholder': 'Ex.: O poste perto da praça está apagado há três noites.',
        })
        self.fields['endereco'].widget.attrs['placeholder'] = 'Rua, número ou ponto de referência'
        self.salt_envio = self.SALT_ENVIO if perfil is None else f'core.denuncia-conta.{perfil.pk}'
        if not self.is_bound:
            self.initial['envio'] = signing.dumps(uuid4().hex, salt=self.salt_envio)

    def clean_envio(self):
        try:
            return UUID(signing.loads(self.cleaned_data['envio'], salt=self.salt_envio, max_age=7200))
        except (signing.BadSignature, ValueError) as erro:
            raise forms.ValidationError('Abra um novo formulário e tente novamente.') from erro

    def clean_foto(self):
        return limpar_foto(self.cleaned_data['foto'], 'foto-da-ocorrencia')


def limpar_foto(arquivo, nome):
    if arquivo is None:
        return None
    if arquivo.size > RegistroDenunciaForm.LIMITE_FOTO_BYTES:
        raise forms.ValidationError('A foto deve ter até 5 MB.')

    try:
        with Image.open(arquivo, formats=('JPEG', 'PNG')) as imagem:
            if imagem.width * imagem.height > RegistroDenunciaForm.LIMITE_FOTO_PIXELS:
                raise forms.ValidationError('A foto deve ter até 16 megapixels.')
            if getattr(imagem, 'is_animated', False):
                raise forms.ValidationError('Selecione uma foto estática.')

            formato = imagem.format
            orientada = ImageOps.exif_transpose(imagem)
            modo = 'RGB' if formato == 'JPEG' else 'RGBA'
            limpa = Image.new(modo, orientada.size)
            limpa.paste(orientada.convert(modo))
            with BytesIO() as saida:
                limpa.save(saida, format=formato, optimize=True)
                conteudo = saida.getvalue()
    except Image.DecompressionBombError as erro:
        raise forms.ValidationError('A foto deve ter até 16 megapixels.') from erro
    except (OSError, ValueError, SyntaxError) as erro:
        raise forms.ValidationError('Selecione uma foto JPEG ou PNG válida.') from erro

    if len(conteudo) > RegistroDenunciaForm.LIMITE_FOTO_BYTES:
        raise forms.ValidationError('Selecione uma foto menor para enviar.')
    extensao = 'jpg' if formato == 'JPEG' else 'png'
    return {'nome_arquivo': f'{nome}.{extensao}', 'conteudo': conteudo}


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


class AtualizacaoStatusForm(forms.Form):
    foto = forms.FileField(
        label='Foto da resolução (opcional)', required=False,
        help_text='Somente ao resolver. O titular identificado poderá baixar a foto. Evite rostos e dados pessoais.',
        widget=forms.FileInput(attrs={'accept': 'image/jpeg,image/png'}),
    )

    def clean(self):
        dados = super().clean()
        if dados.get('foto'):
            if dados.get('status') != 'Resolvida':
                self.add_error('foto', 'Anexe uma foto apenas ao resolver a denúncia.')
            else:
                dados['foto'] = limpar_foto(dados['foto'], 'foto-da-resolucao')
        return dados


    anterior = forms.CharField(widget=forms.HiddenInput, max_length=50)
    status = forms.ChoiceField(label='Novo status', choices=[
        ('', 'Selecione uma etapa'),
        ('Recebida', 'Recebida'),
        ('Em análise', 'Em análise'),
        ('Em atendimento', 'Em atendimento'),
        ('Resolvida', 'Resolvida'),
        ('Arquivada', 'Arquivada'),
    ])
    justificativa = forms.CharField(
        label='Justificativa interna', max_length=1000,
        widget=forms.Textarea(attrs={'rows': 3, 'placeholder': 'O que motivou a mudança?'}),
    )

    def clean_status(self):
        status = self.cleaned_data['status']
        if status == self.cleaned_data.get('anterior'):
            raise forms.ValidationError('Escolha uma etapa diferente da atual.')
        return status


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


class ConfirmarCadastroForm(forms.Form):
    codigo = forms.RegexField(
        label='Código de confirmação', regex=r'^[0-9]{8}$', max_length=8,
        widget=forms.TextInput(attrs={'inputmode': 'numeric', 'autocomplete': 'one-time-code'}),
        error_messages={'invalid': 'Informe os oito números recebidos.'},
    )
