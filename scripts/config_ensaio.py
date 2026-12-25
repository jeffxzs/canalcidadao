"""Isola a coleta de estáticos do ensaio local."""
import os
from pathlib import Path

from canalcidadao.homologacao import *

STATIC_ROOT = Path(os.environ['CIDADAON_STATIC_TESTE'])
