"""A abrangência limita as operações já permitidas pelo Django."""
from django.db.models import Q


def global_autorizado(conta):
    return conta.has_perm('core.abrangencia_global')


def denuncias_visiveis(registros, conta):
    if global_autorizado(conta):
        return registros
    cidades = conta.acessos_municipais.values('municipio')
    setores = conta.secretarias.filter(ativa=True).values('pk')
    return registros.filter(Q(bairro__municipio__in=cidades) | Q(secretaria_id__in=setores))
