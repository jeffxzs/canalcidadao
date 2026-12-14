"""Confere a idade e a legibilidade do último backup sem modificar arquivos."""
import argparse
from contextlib import closing
from datetime import datetime, timezone
import os
from pathlib import Path
import sqlite3
import time

from .backup_verificado import PADRAO


def verificar(pasta, horas):
    if horas < 1 or pasta.is_symlink() or not pasta.is_dir():
        raise ValueError('Pasta ou intervalo inválido.')
    info = pasta.stat()
    if info.st_uid != os.geteuid() or info.st_mode & 0o077:
        raise ValueError('Diretório sem proteção.')
    ultimo = max((p for p in pasta.iterdir()
                  if PADRAO.fullmatch(p.name) and not p.is_symlink() and p.is_file()), default=None)
    if not ultimo:
        raise ValueError('Não há snapshot disponível.')
    info = ultimo.stat()
    if info.st_uid != os.geteuid() or info.st_mode & 0o077:
        raise ValueError('Arquivo sem proteção.')
    criacao = datetime.strptime(ultimo.name, 'cidadaon-%Y%m%dT%H%M%S%fZ.sqlite3').replace(tzinfo=timezone.utc)
    agora = time.time()
    if any(not 0 <= agora - data <= horas * 3600 for data in (info.st_mtime, criacao.timestamp())):
        raise ValueError('Data do snapshot fora da janela.')
    uri = ultimo.resolve().as_uri() + '?mode=ro&immutable=1'
    with closing(sqlite3.connect(uri, uri=True)) as banco:
        banco.execute('SELECT 1 FROM denuncia LIMIT 1').fetchone()
        if banco.execute('PRAGMA quick_check').fetchall() != [('ok',)]:
            raise ValueError('Falha de leitura.')
        if banco.execute('PRAGMA foreign_key_check').fetchone():
            raise ValueError('Referências inválidas.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pasta', type=Path)
    parser.add_argument('--horas', type=int, default=26)
    args = parser.parse_args()
    try:
        verificar(args.pasta, args.horas)
    except (ValueError, OSError, sqlite3.Error) as erro:
        motivo = str(erro) if isinstance(erro, ValueError) else type(erro).__name__
        parser.exit(1, f'Verificação reprovada. {motivo}\n')
    print('Última cópia disponível, legível e dentro do prazo.')
