"""Malhas municipais locais do IBGE, em ordem longitude/latitude."""
import json
from pathlib import Path

from django.core.exceptions import ValidationError
from shapely.geometry import Point, shape

MALHA = json.loads((Path(__file__).parent / 'dados/municipios.geojson').read_text())
AREAS = {f['properties']['nome']: shape(f['geometry']) for f in MALHA['features']}
MUNICIPIOS = [(nome, nome) for nome in AREAS]


def validar_ponto(latitude, longitude, municipio):
    if latitude is None and longitude is None:
        return
    if latitude is None or longitude is None:
        raise ValidationError('Informe um ponto completo ou remova a marcação.')
    if municipio not in AREAS or not AREAS[municipio].covers(Point(float(longitude), float(latitude))):
        raise ValidationError('O ponto está fora do município do bairro escolhido. Ajuste ou remova a marcação.')


def ponto(denuncia):
    return {'lat': float(denuncia.latitude), 'lng': float(denuncia.longitude)}
