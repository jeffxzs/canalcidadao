"""Cria um snapshot privado do SQLite e ensaia sua recuperação antes de publicá-lo."""
import argparse
from datetime import datetime, timezone
import fcntl
import os
from pathlib import Path
import re
import sqlite3
from tempfile import TemporaryDirectory

from .copia_sqlite import copiar


PADRAO = re.compile(r'cidadaon-[0-9]{8}T[0-9]{12}Z\.sqlite3')


def executar(origem, pasta, manter=None):
    if manter is not None and manter < 2:
        raise ValueError('Mantenha ao menos duas cópias.')
    if not origem.is_file() or origem.resolve().is_relative_to(pasta.resolve()):
        raise ValueError('Use um banco existente fora da pasta de cópias.')
    if pasta.is_symlink() or not pasta.is_dir():
        raise ValueError('Forneça uma pasta dedicada existente, sem link simbólico.')
    diretorio = os.open(pasta, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        info = os.fstat(diretorio)
        if info.st_uid != os.geteuid() or info.st_mode & 0o077:
            raise ValueError('Use uma pasta privada do usuário atual com modo 0700.')
        fcntl.flock(diretorio, fcntl.LOCK_EX | fcntl.LOCK_NB)
        instante = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        destino = pasta / f'cidadaon-{instante}.sqlite3'
        with TemporaryDirectory(dir=pasta) as temporaria:
            snapshot = Path(temporaria) / 'snapshot'
            copiar(origem, snapshot)
            copiar(snapshot, Path(temporaria) / 'restaurado')
            with snapshot.open('rb') as arquivo:
                os.fsync(arquivo.fileno())
            os.link(snapshot, destino)
            os.fsync(diretorio)

        if manter is not None:
            anteriores = sorted(
                p for p in pasta.iterdir()
                if PADRAO.fullmatch(p.name) and p < destino and not p.is_symlink() and p.is_file()
            )
            for antigo in anteriores[:-(manter - 1)]:
                antigo.unlink()
            os.fsync(diretorio)
        return destino
    finally:
        os.close(diretorio)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('origem', type=Path)
    parser.add_argument('pasta', type=Path)
    parser.add_argument('--manter', type=int, help='Quantidade de snapshots, no mínimo dois. Sem limite por padrão.')
    argumentos = parser.parse_args()
    try:
        executar(argumentos.origem, argumentos.pasta, argumentos.manter)
    except (ValueError, OSError, sqlite3.Error) as erro:
        parser.exit(1, f'Falha de backup ({type(erro).__name__}). Confira origem, destino, integridade e espaço.\n')
    print('Snapshot publicado após restauração e validação de integridade e referências.')
