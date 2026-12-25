from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver

from .geografia import MUNICIPIOS, validar_ponto


class Categoria(models.Model):
    id_categoria = models.AutoField(primary_key=True)
    nome = models.CharField(max_length=100)
    descricao = models.TextField()
    icone = models.CharField(max_length=100)
    cor = models.CharField(max_length=20)

    def __str__(self):
        return self.nome

    class Meta:
        db_table = 'categoria'


class Bairro(models.Model):
    municipio = models.CharField('município', max_length=40, choices=MUNICIPIOS, blank=True, default='')
    id_bairro = models.AutoField(primary_key=True)
    nome = models.CharField(max_length=100)
    descricao = models.TextField()

    def __str__(self):
        return f'{self.nome} · {self.municipio}' if self.municipio else self.nome

    def clean(self):
        super().clean()
        if self.pk and Bairro.objects.filter(pk=self.pk, denuncias__isnull=False).exclude(
            municipio=self.municipio,
        ).exists():
            raise ValidationError('Não altere o município de um bairro com denúncias vinculadas.')

    class Meta:
        db_table = 'bairro'


class Usuario(models.Model):
    avisos_email = models.BooleanField(default=False, editable=False)
    conta = models.OneToOneField(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.CASCADE, related_name='perfil_cidadao', editable=False,
    )
    id_usuario = models.AutoField(primary_key=True)
    nome = models.CharField(max_length=150)
    email = models.EmailField()
    senha_hash = models.CharField(max_length=255)
    cpf = models.CharField(max_length=14)
    tipo_usuario = models.CharField(max_length=50)
    ativo = models.BooleanField(default=True)
    data_cadastro = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.nome

    class Meta:
        db_table = 'usuario'


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def sincronizar_perfil(sender, instance, created, raw, using, update_fields, **kwargs):
    if created or raw:
        return
    campos = {'first_name', 'last_name', 'email', 'is_active'}
    if update_fields is not None and campos.isdisjoint(update_fields):
        return
    Usuario.objects.using(using).filter(conta_id=instance.pk).update(
        nome=instance.get_full_name()[:150] or instance.username,
        email=instance.email,
        ativo=instance.is_active,
    )


class AcessoMunicipal(models.Model):
    conta = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                              related_name='acessos_municipais', limit_choices_to={'is_staff': True})
    municipio = models.CharField('município', max_length=40, choices=MUNICIPIOS)

    class Meta:
        verbose_name = 'acesso municipal'
        verbose_name_plural = 'acessos municipais'
        constraints = [models.UniqueConstraint(fields=['conta', 'municipio'], name='acesso_municipal_unico')]

    def __str__(self):
        return f'{self.conta} · {self.municipio}'


class Secretaria(models.Model):
    servidores = models.ManyToManyField(
        settings.AUTH_USER_MODEL, blank=True, related_name='secretarias',
        limit_choices_to={'is_staff': True, 'is_active': True},
        help_text='O vínculo não concede permissões de acesso.',
    )
    nome = models.CharField(max_length=100)
    municipio = models.CharField('município', max_length=40, choices=MUNICIPIOS)
    prazo_dias = models.PositiveSmallIntegerField(
        'prazo em dias corridos', validators=[MinValueValidator(1), MaxValueValidator(365)],
        help_text='De 1 a 365 dias. Vale apenas para novos encaminhamentos iniciais.',
    )
    ativa = models.BooleanField(default=True)

    class Meta:
        ordering = ['municipio', 'nome']
        constraints = [
            models.UniqueConstraint(fields=['municipio', 'nome'], name='secretaria_municipal_unica'),
            models.CheckConstraint(condition=models.Q(prazo_dias__range=(1, 365)), name='prazo_valido'),
        ]

    def __str__(self):
        return f'{self.nome} · {self.municipio}'


class RegraTriagem(models.Model):
    municipio = models.CharField('município', max_length=40, choices=MUNICIPIOS)
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT)
    secretaria = models.ForeignKey(Secretaria, on_delete=models.PROTECT)
    ativa = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'regra de triagem'
        verbose_name_plural = 'regras de triagem'
        constraints = [
            models.UniqueConstraint(fields=['municipio', 'categoria'], name='triagem_municipal_unica'),
        ]

    def clean(self):
        super().clean()
        if self.secretaria_id and self.secretaria.municipio != self.municipio:
            raise ValidationError({'secretaria': 'Escolha uma secretaria do município informado.'})
        if self.ativa and self.secretaria_id and not self.secretaria.ativa:
            raise ValidationError({'secretaria': 'Escolha uma secretaria ativa.'})

    def __str__(self):
        return f'{self.categoria} · {self.municipio}'


class Denuncia(models.Model):
    class Status(models.TextChoices):
        RECEBIDA = 'Recebida', 'Recebida'
        ANALISE = 'Em análise', 'Em análise'
        ATENDIMENTO = 'Em atendimento', 'Em atendimento'
        RESOLVIDA = 'Resolvida', 'Resolvida'
        ARQUIVADA = 'Arquivada', 'Arquivada'

    class Prioridade(models.TextChoices):
        BAIXA = 'Baixa', 'Baixa'
        NORMAL = 'Normal', 'Normal'
        ALTA = 'Alta', 'Alta'


    responsavel = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True,
        editable=False, related_name='denuncias_atribuidas',
    )
    secretaria = models.ForeignKey(Secretaria, on_delete=models.PROTECT, null=True, editable=False)
    prazo = models.DateTimeField(null=True, editable=False, db_index=True)
    id_denuncia = models.AutoField(primary_key=True)
    protocolo = models.UUIDField(unique=True, null=True, editable=False)

    usuario = models.ForeignKey(
        Usuario,
        on_delete=models.PROTECT,
        db_column='id_usuario',
        related_name='denuncias',
        null=True,
        blank=True,
    )

    anonima = models.BooleanField(default=False)
    descricao = models.TextField()
    status = models.CharField(max_length=50)
    prioridade = models.CharField(max_length=30)
    latitude = models.DecimalField(
        max_digits=9, decimal_places=6,
        null=True, blank=True
    )
    longitude = models.DecimalField(
        max_digits=9, decimal_places=6,
        null=True, blank=True
    )
    endereco = models.CharField(max_length=255)

    categoria = models.ForeignKey(
        Categoria,
        on_delete=models.PROTECT,
        db_column='id_categoria',
        related_name='denuncias'
    )

    bairro = models.ForeignKey(
        Bairro,
        on_delete=models.PROTECT,
        db_column='id_bairro',
        related_name='denuncias'
    )

    avaliacao = models.IntegerField(null=True, blank=True)
    data_criacao = models.DateTimeField(auto_now_add=True)
    data_atualizacao = models.DateTimeField(auto_now=True)

    def clean(self):
        super().clean()
        if self.bairro_id:
            if self.secretaria_id and self.secretaria.municipio != self.bairro.municipio:
                raise ValidationError('O bairro deve pertencer ao município da secretaria responsável.')
            validar_ponto(self.latitude, self.longitude, self.bairro.municipio)

    class Meta:
        db_table = 'denuncia'
        indexes = [models.Index(fields=['usuario', '-data_atualizacao', '-id_denuncia'], name='denuncia_conta_data')]
        verbose_name = 'denúncia'
        permissions = [
            ('abrangencia_global', 'Acesso territorial global e gestão central conforme permissões'),
            ('atribuir_denuncia', 'Pode atribuir servidores e consultar o histórico de atribuições'),
            ('encaminhar_denuncia', 'Pode encaminhar denúncias e consultar motivos internos'),
            ('atualizar_status', 'Pode atualizar o status de denúncias'),
            ('ver_mapa', 'Pode consultar coordenadas e mapas das denúncias'),
            ('exportar_relatorio', 'Pode exportar relatórios territoriais agregados'),
            ('baixar_foto', 'Pode baixar fotos de denúncias'),
        ]
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(latitude__isnull=True, longitude__isnull=True)
                    | models.Q(latitude__isnull=False, longitude__isnull=False,
                               latitude__range=(-90, 90), longitude__range=(-180, 180))
                ),
                name='denuncia_coordenadas_validas',
            ),
            models.CheckConstraint(
                condition=models.Q(anonima=False) | models.Q(usuario__isnull=True),
                name='denuncia_anonima_sem_usuario',
                violation_error_message='Uma denúncia anônima não pode ter usuário vinculado.',
            ),
        ]

    def __str__(self):
        return f'Denúncia #{self.pk}'


class Avaliacao(models.Model):
    denuncia = models.ForeignKey(Denuncia, related_name='avaliacoes', on_delete=models.CASCADE)
    ciclo = models.PositiveBigIntegerField()
    nota = models.PositiveSmallIntegerField()
    criada = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['denuncia', 'ciclo'], name='avaliacao_por_ciclo'),
            models.CheckConstraint(condition=models.Q(nota__range=(1, 5)), name='nota_entre_1_e_5'),
        ]


class Anexo(models.Model):
    resolucao = models.OneToOneField('HistoricoStatus', null=True, blank=True, on_delete=models.CASCADE,
                                    related_name='evidencia')
    id_anexo = models.AutoField(primary_key=True)

    denuncia = models.ForeignKey(
        Denuncia,
        on_delete=models.CASCADE,
        db_column='id_denuncia',
        related_name='anexos'
    )

    nome_arquivo = models.CharField(max_length=255)
    caminho_arquivo = models.CharField(max_length=500, blank=True)
    conteudo = models.BinaryField(null=True)

    class Meta:
        db_table = 'anexo'


class Atribuicao(models.Model):
    denuncia = models.ForeignKey(Denuncia, related_name='atribuicoes', on_delete=models.CASCADE)
    operador = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='+')
    responsavel = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, related_name='+')
    destino = models.CharField(max_length=150)
    criado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-pk']


class Encaminhamento(models.Model):
    denuncia = models.ForeignKey(Denuncia, related_name='encaminhamentos', on_delete=models.CASCADE)
    secretaria = models.ForeignKey(Secretaria, on_delete=models.PROTECT)
    destino = models.CharField(max_length=150)
    operador = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True)
    motivo = models.TextField()
    criado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-pk']


class HistoricoStatus(models.Model):
    id_historico = models.AutoField(primary_key=True)

    denuncia = models.ForeignKey(
        Denuncia,
        on_delete=models.CASCADE,
        db_column='id_denuncia',
        related_name='historicos'
    )

    status_antigo = models.CharField(max_length=50)
    status_novo = models.CharField(max_length=50)

    usuario_alteracao = models.ForeignKey(
        Usuario,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        db_column='id_usuario_alteracao',
        related_name='alteracoes_status'
    )
    operador = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
        related_name='alteracoes_denuncias',
    )

    justificativa = models.TextField()
    resposta_cidadao = models.TextField("Resposta ao cidadão", blank=True, default="")
    data_alteracao = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'historico_status'


class Notificacao(models.Model):
    id_notificacao = models.AutoField(primary_key=True)

    usuario = models.ForeignKey(
        Usuario,
        on_delete=models.CASCADE,
        db_column='id_usuario',
        related_name='notificacoes'
    )

    denuncia = models.ForeignKey(
        Denuncia,
        on_delete=models.CASCADE,
        db_column='id_denuncia',
        related_name='notificacoes'
    )

    titulo = models.CharField(max_length=150)
    mensagem = models.TextField()
    tipo = models.CharField(max_length=50)
    lida = models.BooleanField(default=False)
    data_envio = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'notificacao'
        indexes = [models.Index(fields=['usuario', '-data_envio', '-id_notificacao'], name='aviso_conta_data')]



class Atividade(models.Model):
    class Acao(models.TextChoices):
        ENTRAR = 'entrar', 'Entrou com segundo fator'
        SAIR = 'sair', 'Saiu'
        NEGADO = 'negado', 'Acesso negado'
        CONSULTAR = 'consultar', 'Consultou denúncia'
        AUTOMATICO = 'automatico', 'Encaminhamento automático'
        ATRIBUIR = 'atribuir', 'Alterou o responsável'
        ENCAMINHAR = 'encaminhar', 'Encaminhou denúncia'
        EXPORTAR = 'exportar', 'Exportou relatório territorial'
        FOTO = 'foto', 'Download autorizado'
        STATUS = 'status', 'Mudou o status'
        CRIAR = 'criar', 'Criou'
        EDITAR = 'editar', 'Editou'
        EXCLUIR = 'excluir', 'Excluiu'
        VINCULAR = 'vincular', 'Vinculou autenticador no terminal'
        SUBSTITUIR = 'substituir', 'Substituiu autenticador no terminal'

    # Preserva o identificador mesmo após exclusão do operador.
    operador_id = models.PositiveBigIntegerField('ID do operador', null=True, db_index=True)
    instante = models.DateTimeField(auto_now_add=True, db_index=True)
    acao = models.CharField('ação', max_length=20, choices=Acao)
    recurso = models.CharField(max_length=100)
    alvo = models.PositiveBigIntegerField('ID do registro', null=True)

    class Meta:
        ordering = ('-instante', '-pk')
        default_permissions = ('view',)
        verbose_name = 'atividade administrativa'
        verbose_name_plural = 'atividades administrativas'

    def __str__(self):
        return f'{self.get_acao_display()} · {self.recurso} #{self.alvo or "—"}'


class ResumoPrazo(models.Model):
    """Reserva diária sem endereço, conteúdo ou identificadores de denúncias."""

    conta = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    dia = models.DateField()
    reservado_em = models.DateTimeField(auto_now_add=True)
    aceito_em = models.DateTimeField(null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['conta', 'dia'], name='resumo_unico_por_conta_dia'),
        ]


class ContadorTemporario(models.Model):
    chave = models.CharField(primary_key=True, max_length=160)
    minuto = models.BigIntegerField(db_index=True)
    total = models.PositiveIntegerField()

    class Meta:
        db_table = 'contador_temporario'
