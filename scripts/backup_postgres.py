"""Cópia lógica local e conferência de integridade do PostgreSQL."""
import argparse
from datetime import datetime, timezone
import hashlib
import os
from pathlib import Path
import re
import subprocess
from tempfile import NamedTemporaryFile
import time

FORMATO = 'cidadaon-%Y%m%dT%H%M%S%fZ'
NOME = re.compile(r'(cidadaon-[0-9]{8}T[0-9]{12}Z)-([a-f0-9]{64})\.dump')


def privado(caminho):
    info = caminho.lstat()
    if caminho.is_symlink() or info.st_uid != os.geteuid() or info.st_mode & 0o077:
        raise ValueError('Verifique proprietário e permissões.')


def resumo(arquivo):
    with arquivo.open('rb') as entrada:
        return hashlib.file_digest(entrada, 'sha256').hexdigest()


def copiar(pasta):
    privado(pasta)
    inicio = datetime.now(timezone.utc).strftime(FORMATO)
    with NamedTemporaryFile(dir=pasta, suffix='.parcial', delete_on_close=False) as saida:
        subprocess.run(['pg_dump', '--no-password', '--format=custom'], stdout=saida, check=True)
        saida.flush()
        os.fsync(saida.fileno())
        arquivo = Path(saida.name)
        if not arquivo.stat().st_size:
            raise ValueError('Cópia vazia.')
        subprocess.run(['pg_restore', '--file=-', str(arquivo)], stdout=subprocess.DEVNULL, check=True)
        destino = pasta / f'{inicio}-{resumo(arquivo)}.dump'
        os.link(arquivo, destino)


def conferir(pasta):
    privado(pasta)
    arquivo = max((p for p in pasta.iterdir() if NOME.fullmatch(p.name)), default=None)
    if not arquivo or not arquivo.is_file():
        raise ValueError('Sem cópia PostgreSQL.')
    privado(arquivo)
    nome, esperado = NOME.fullmatch(arquivo.name).groups()
    inicio = datetime.strptime(nome, FORMATO).replace(tzinfo=timezone.utc)
    agora = time.time()
    if any(not 0 <= agora - t <= 26 * 3600 for t in (inicio.timestamp(), arquivo.stat().st_mtime)):
        raise ValueError('Cópia fora da janela de 26 horas.')
    if resumo(arquivo) != esperado:
        raise ValueError('Conteúdo da cópia alterado.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('acao', choices=('copiar', 'conferir'))
    args = parser.parse_args()
    pasta = Path(os.environ['CIDADAON_BACKUPS'])
    if not pasta.is_absolute() or not pasta.is_dir() or pasta.resolve().is_relative_to(Path(__file__).resolve().parents[1]):
        parser.error('Use uma pasta privada absoluta fora do projeto.')
    if args.acao == 'copiar':
        if not all(os.getenv(k) for k in ('PGHOST', 'PGDATABASE', 'PGUSER', 'PGSSLROOTCERT')):
            parser.error('Falta configuração do PostgreSQL.')
        if os.environ['PGHOST'].startswith(('/', '@')) or os.getenv('PGSSLMODE') != 'verify-full':
            parser.error('Exigido PostgreSQL por TCP com verify-full.')
        copiar(pasta)
    conferir(pasta)
    print('Cópia PostgreSQL dentro do prazo e com resumo íntegro.')


if __name__ == '__main__':
    main()
