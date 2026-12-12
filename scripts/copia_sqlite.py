"""Cópia consistente do SQLite para um novo arquivo privado em disco local."""
import argparse
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory


def copiar(origem, destino):
    uri = origem.resolve().as_uri() + '?mode=ro'
    with closing(sqlite3.connect(uri, uri=True)) as fonte:
        if not fonte.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='denuncia'").fetchone():
            raise ValueError('Origem sem a tabela denuncia.')
        with TemporaryDirectory(dir=destino.parent) as pasta:
            arquivo = Path(pasta, 'snapshot')
            arquivo.touch(mode=0o600)
            with closing(sqlite3.connect(arquivo)) as banco:
                fonte.backup(banco)
                if banco.execute('PRAGMA integrity_check').fetchall() != [('ok',)]:
                    raise ValueError('Falha de integridade.')
                if banco.execute('PRAGMA foreign_key_check').fetchone():
                    raise ValueError('Referências inválidas.')
            # Publica apenas após validar, sem substituir um destino existente.
            os.link(arquivo, destino)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('origem', type=Path)
    parser.add_argument('destino', type=Path)
    argumentos = parser.parse_args()
    copiar(argumentos.origem, argumentos.destino)
