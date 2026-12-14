from django.db import migrations


def carregar(apps, schema_editor):
    bairro = apps.get_model('core', 'Bairro').objects.using(schema_editor.connection.alias)
    localidades = {
        'Goianinha': ['Centro', 'Boa Vista', 'Nova Batalha', 'Novo Horizonte', 'Paulo Barbalho', 'Una'],
        'Canguaretama': ['Centro', 'Areia Branca', 'Barra do Cunhaú', 'Piquiri'],
        'Natal': [
            'Alecrim', 'Areia Preta', 'Bairro Nordeste', 'Barro Vermelho', 'Bom Pastor',
            'Candelária', 'Capim Macio', 'Cidade Alta', 'Cidade da Esperança', 'Cidade Nova',
            'Dix-Sept Rosado', 'Felipe Camarão', 'Guarapes', 'Igapó', 'Lagoa Azul',
            'Lagoa Nova', 'Lagoa Seca', 'Mãe Luíza', 'Neópolis', 'Nossa Senhora da Apresentação',
            'Nossa Senhora de Nazaré', 'Nova Descoberta', 'Pajuçara', 'Petrópolis', 'Pitimbu',
            'Planalto', 'Ponta Negra', 'Potengi', 'Praia do Meio', 'Quintas', 'Redinha',
            'Ribeira', 'Rocas', 'Salinas', 'Santos Reis', 'Tirol',
        ],
    }
    for municipio, nomes in localidades.items():
        for nome in nomes + ['Outra localidade']:
            bairro.get_or_create(municipio=municipio, nome=nome)


class Migration(migrations.Migration):
    dependencies = [('core', '0009_geolocalizacao')]
    # Não excluir localidades que podem ter recebido denúncias no intervalo.
    operations = [migrations.RunPython(carregar, migrations.RunPython.noop)]
