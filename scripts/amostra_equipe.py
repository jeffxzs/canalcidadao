"""Amostra exclusiva da primeira inicialização da homologação acadêmica."""
from datetime import timedelta
from random import Random

from django.db import transaction
from django.utils import timezone

from core.models import Bairro, Categoria, Denuncia, HistoricoStatus
from scripts.ensaio_operacional import popular

RELATOS = (
    ('Iluminação pública', 'O poste próximo à praça está apagado há duas noites.'),
    ('Pavimentação', 'Um buraco na pista dificulta a passagem dos ônibus.'),
    ('Calçadas', 'O piso solto na esquina impede a passagem de cadeiras de rodas.'),
    ('Drenagem', 'A água se acumula perto da faixa de pedestres após as chuvas.'),
    ('Sinalização', 'A placa de preferência está caída junto ao cruzamento.'),
    ('Manutenção de praças', 'Um dos bancos da praça está com o assento quebrado.'),
)


@transaction.atomic
def criar_amostra():
    if Denuncia.objects.exists() or Categoria.objects.exists():
        raise ValueError('A amostra requer uma base sem denúncias nem categorias.')
    # Reaproveita a carga de ensaio sem mudar os dados do teste de desempenho.
    _, chave = popular(300)
    primeira = Categoria.objects.get(pk=chave)
    primeira.nome = RELATOS[0][0]
    primeira.save(update_fields=['nome'])
    categorias = [primeira] + [Categoria.objects.create(nome=nome) for nome, _ in RELATOS[1:]]
    bairros = {}
    for bairro in Bairro.objects.exclude(nome='Outra localidade').order_by('pk'):
        bairros.setdefault(bairro.municipio, []).append(bairro)
    sorteio = Random(100)
    agora = timezone.now()
    registros = list(Denuncia.objects.filter(categoria=primeira).select_related('bairro').order_by('pk'))
    eventos = {e.denuncia_id: e for e in HistoricoStatus.objects.filter(denuncia__categoria=primeira)}
    for i, caso in enumerate(registros):
        indice = sorteio.choices(range(len(RELATOS)), weights=[8, 6, 3, 5, 2, 1])[0]
        caso.categoria = categorias[indice]
        caso.descricao = RELATOS[indice][1] + ' (Simulação)'
        caso.bairro = sorteio.choice(bairros[caso.bairro.municipio])
        caso.prioridade = sorteio.choice(['Baixa', 'Normal', 'Normal', 'Alta'])
        if caso.status == 'Em análise' and i % 8 == 1:
            caso.status = 'Em atendimento'
        encerrado = caso.status in ('Resolvida', 'Arquivada')
        idade = sorteio.randint(7, 330) if encerrado else sorteio.randint(1, 168) / 24
        caso.data_criacao = agora - timedelta(days=idade)
        caso.prazo = caso.data_criacao + timedelta(days=3)
        caso.data_atualizacao = caso.data_criacao
        if evento := eventos.get(caso.pk):
            horas = sorteio.randint(8, 132) if encerrado else 1
            caso.data_atualizacao += timedelta(hours=horas)
            evento.data_alteracao = caso.data_atualizacao
            evento.status_novo = caso.status
            evento.justificativa = 'Atualização simulada para treinamento da equipe.'
    Denuncia.objects.bulk_update(registros, [
        'categoria', 'descricao', 'bairro', 'prioridade', 'status', 'data_criacao', 'prazo', 'data_atualizacao',
    ])
    HistoricoStatus.objects.bulk_update(list(eventos.values()), ['status_novo', 'data_alteracao', 'justificativa'])
