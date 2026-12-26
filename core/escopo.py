"""A abrangência limita as operações já permitidas pelo Django."""
from django.db.models import Exists, OuterRef, Q


def global_autorizado(conta):
    return conta.has_perm('core.abrangencia_global')


def denuncias_visiveis(registros, conta):
    if global_autorizado(conta):
        return registros
    cidades = conta.acessos_municipais.values('municipio')
    setores = conta.secretarias.filter(
        ativa=True, pk=OuterRef('secretaria_id'), municipio=OuterRef('bairro__municipio'),
    )
    return registros.filter(Q(bairro__municipio__in=cidades) | Exists(setores))
