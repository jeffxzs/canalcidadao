"""Diagnóstico somente de leitura do servidor acadêmico no Fedora."""
import json
import ssl
import subprocess
from urllib.request import urlopen

from scripts.homologacao_local import CERT, PASTA, URL, pendente

PORTAS = {'18443', '18010', '25489', '15889'}


def conferir_portas(linhas):
    presentes = set()
    for linha in linhas:
        host, _, porta = linha.split()[3].rpartition(':')
        if porta in PORTAS:
            if host != '127.0.0.1':
                raise RuntimeError(f'Porta {porta} fora da interface local.')
            presentes.add(porta)
    if presentes != PORTAS:
        raise RuntimeError('Portas ausentes: ' + ', '.join(sorted(PORTAS - presentes)))


def verificar():
    escuta = subprocess.check_output(['ss', '-Hlnt'], text=True)
    conferir_portas(escuta.splitlines())
    print('HTTPS, aplicação, PostgreSQL e correio de teste em 127.0.0.1.')
    with urlopen(URL + '/saude/prontidao/', context=ssl.create_default_context(cafile=str(CERT)),
                 timeout=5) as resposta:
        if resposta.status != 200 or json.load(resposta).get('estado') != 'ok':
            raise RuntimeError('A aplicação não está pronta.')
    print('Certificado local e prontidão verificados.')
    if pendente(PASTA / 'ultima.txt'):
        raise RuntimeError('Cópia ausente, vazia ou fora do prazo de 24 horas.')
    print('Cópia local disponível dentro do prazo.')


if __name__ == '__main__':
    try:
        verificar()
    except (RuntimeError, OSError, ValueError, subprocess.CalledProcessError) as erro:
        raise SystemExit(f'Falha na verificação local: {erro}') from None
