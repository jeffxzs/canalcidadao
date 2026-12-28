"""Homologação descartável no Linux. Exclusiva para dados fictícios."""
import argparse
import fcntl
import getpass
import os
import re
import secrets
import signal
import ssl
import subprocess
import sys
import time
from contextlib import ExitStack
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

PASTA = Path(__file__).resolve().parents[2] / 'homologacao-rn'
URL = 'https://localhost:18443'
BANCO = 'cidadaon_teste'
FILA = 'SELECT * FROM acompanhamento.fila ORDER BY municipio'
CERT = PASTA / 'local.pem'
CHAVE = PASTA / 'local.key'


def publicar(destino, texto):
    with NamedTemporaryFile('w', dir=destino.parent, delete=False) as arquivo:
        arquivo.write(texto)
    os.replace(arquivo.name, destino)


def pendente(arquivo, agora=None):
    try:
        idade = (time.time() if agora is None else agora) - arquivo.stat().st_mtime
        if not 0 <= idade < 86400:
            return True
        nome = arquivo.read_text().partition(' ')[0]
        if not re.fullmatch(r'[0-9]{8}-[0-9]{6}(?:-[0-9]{6})?', nome):
            return True
        dump = arquivo.parent / 'copias' / (nome + '.dump')
        return dump.is_symlink() or not dump.is_file() or dump.stat().st_size == 0
    except (OSError, UnicodeError):
        return True


def acompanhar_copia(ultima, tentar_em):
    if not pendente(ultima):
        return 0, ultima.read_text()
    if time.monotonic() >= tentar_em:
        try:
            backup()
            return 0, ultima.read_text()
        except (OSError, subprocess.CalledProcessError, RuntimeError) as erro:
            print(f'Falha na cópia local: {type(erro).__name__}', file=sys.stderr)
            tentar_em = time.monotonic() + 300
    return tentar_em, 'Cópia pendente. Confira o registro de execução. Nova tentativa em até 5 min.'


def executar(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def sql(comando, base=BANCO):
    return executar('psql', '-XAtq', '-v', 'ON_ERROR_STOP=1', '-d', base,
                    input=comando, text=True, stdout=subprocess.PIPE).stdout.strip()


def backup():
    with (PASTA / 'copiando').open('w') as trava:
        fcntl.flock(trava, fcntl.LOCK_EX)
        restaurar_e_conferir()


def restaurar_e_conferir():
    pasta = PASTA / 'copias'
    pasta.mkdir(exist_ok=True)
    nome = datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    temporario = pasta / (nome + '.parcial')
    teste = 'restauro_' + secrets.token_hex(6)
    try:
        executar('pg_dump', '-Fc', '-f', temporario, BANCO)
        executar('createdb', '-T', 'template0', teste)
        try:
            executar('pg_restore', '--exit-on-error', '--no-owner', '--no-acl', '-d', teste, temporario)
            totais = sql("""SELECT (SELECT count(*) FROM denuncia),
                         (SELECT count(*) FROM historico_status), (SELECT count(*) FROM anexo)""", teste)
            if int(totais.split('|')[0]) < 300:
                raise RuntimeError('Base de teste incompleta')
        finally:
            executar('dropdb', teste)
        temporario.rename(pasta / (nome + '.dump'))
        publicar(PASTA / 'ultima.txt', f'{nome}   Denúncias | históricos | fotos  {totais}')
    finally:
        temporario.unlink(missing_ok=True)


def preparar():
    if not CERT.exists() or subprocess.run(['openssl', 'x509', '-in', CERT, '-noout', '-checkend', '86400'],
                                            stdout=subprocess.DEVNULL).returncode:
        executar('openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '90',
                 '-subj', '/CN=localhost', '-addext', 'subjectAltName=DNS:localhost,IP:127.0.0.1',
                 '-keyout', CHAVE, '-out', CERT, stderr=subprocess.DEVNULL)
    if not (PASTA / 'db/PG_VERSION').exists():
        executar('initdb', '-D', PASTA / 'db', '--locale=C.UTF-8', '-E', 'UTF8',
                 '--auth-host=scram-sha-256', '--auth-local=peer')
    publicar(PASTA / 'db/pg_hba.conf', '''local cidadaon_teste painel peer map=painel
local all all peer
hostssl cidadaon_teste portal 127.0.0.1/32 scram-sha-256
''')
    publicar(PASTA / 'db/pg_ident.conf', f"painel {getpass.getuser()} painel\n")
    for nome in ('senha', 'django'):
        if not (PASTA / nome).exists():
            publicar(PASTA / nome, secrets.token_urlsafe(64))
    publicar(PASTA / 'Caddyfile', '''{
    admin off
    auto_https off
}
https://localhost:18443 {
    bind 127.0.0.1
    tls local.pem local.key
    request_body {
        max_size 8MB
    }
    reverse_proxy 127.0.0.1:18010 {
        header_up X-Forwarded-Proto https
        header_up X-CidadaOn-IP {http.request.remote.host}
    }
}
''')


def ambiente_local():
    senha = (PASTA / 'senha').read_text()
    base = {k: v for k, v in os.environ.items() if not k.startswith('PG')}
    env = dict(base, PGPORT='25489', DJANGO_SETTINGS_MODULE='scripts.config_local_rn', DJANGO_DB_ENGINE='postgresql',
               DJANGO_SECRET_KEY=(PASTA / 'django').read_text(), DJANGO_ALLOWED_HOSTS='local.example.org',
               DJANGO_TRUST_PROXY='1', CIDADAON_STATIC_TESTE=str(PASTA / 'static'),
               PGHOST='127.0.0.1', PGDATABASE=BANCO, PGUSER='portal', PGPASSWORD=senha,
               PGSSLROOTCERT=str(CERT), CIDADAON_RESPONSAVEL='Homologação local · dados fictícios',
               CIDADAON_CONTATO='teste@example.invalid', CIDADAON_RETENCAO='Ambiente local de testes. Use apenas dados fictícios.',
               SMTP_HOST='127.0.0.1', SMTP_PORT='15889', SSL_CERT_FILE=str(CERT),
               DEFAULT_FROM_EMAIL='portal@example.invalid', CIDADAON_EMAIL_TESTE='destino@example.invalid')
    for var in ('SMTP_USER', 'SMTP_PASSWORD', 'CIDADAON_ALERTAS', 'GUNICORN_CMD_ARGS'):
        env.pop(var, None)

    return env


def configurar():
    senha = (PASTA / 'senha').read_text()
    if not sql("SELECT 1 FROM pg_roles WHERE rolname='portal'", 'postgres'):
        sql(f"CREATE ROLE portal LOGIN PASSWORD '{senha}'", 'postgres')
    if not sql("SELECT 1 FROM pg_roles WHERE rolname='painel'", 'postgres'):
        sql('CREATE ROLE painel LOGIN', 'postgres')
    if not sql("SELECT 1 FROM pg_database WHERE datname='cidadaon_teste'", 'postgres'):
        executar('createdb', '-O', 'portal', BANCO)
    env = ambiente_local()

    def gerenciar(*args):
        executar(sys.executable, 'manage.py', *args, env=env)

    gerenciar('migrate', '--noinput')
    gerenciar('collectstatic', '--noinput', '--verbosity', '0')
    if not (PASTA / 'populado').exists() and sql(
        'SELECT NOT EXISTS (SELECT FROM denuncia) AND NOT EXISTS (SELECT FROM categoria)'
    ) == 't':
        gerenciar('shell', '-c', 'from scripts.amostra_equipe import criar_amostra; criar_amostra()')
        (PASTA / 'populado').touch()
    sql("""CREATE SCHEMA IF NOT EXISTS acompanhamento;
        CREATE OR REPLACE VIEW acompanhamento.fila AS
        SELECT b.municipio, count(*) AS total,
        count(*) FILTER (WHERE d.status NOT IN ('Resolvida','Arquivada')) AS abertas,
        count(*) FILTER (WHERE d.status='Resolvida') AS resolvidas
        FROM denuncia d JOIN bairro b USING(id_bairro) GROUP BY b.municipio;
        GRANT USAGE ON SCHEMA acompanhamento TO painel;
        GRANT SELECT ON acompanhamento.fila TO painel;""")
    gerenciar('verificar_smtp', '--enviar-teste')
    return env


def caixa():
    from aiosmtpd.controller import Controller

    class Coletor:
        async def handle_DATA(self, server, session, envelope):
            destino = PASTA / 'correio' / f'{time.time_ns()}.eml'
            destino.write_bytes(envelope.content)
            return '250 OK'

    (PASTA / 'correio').mkdir(exist_ok=True)
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls.load_cert_chain(CERT, CHAVE)
    return Controller(Coletor(), hostname='127.0.0.1', port=15889, tls_context=tls,
                      require_starttls=True, data_size_limit=1048576)


def parar(processo):
    processo.terminate()
    processo.wait(timeout=30)


def iniciar(somente_backup=False):
    os.umask(0o077)
    PASTA.mkdir(exist_ok=True, mode=0o700)
    if PASTA.is_symlink() or PASTA.stat().st_mode & 0o077:
        raise RuntimeError('Use pasta privada 0700')
    for chave in list(os.environ):
        if chave.startswith('PG'):
            os.environ.pop(chave)
    os.environ.update(PGHOST=str(PASTA), PGPORT='25489', XDG_DATA_HOME=str(PASTA), XDG_CONFIG_HOME=str(PASTA))
    if somente_backup:
        backup()
        print((PASTA / 'ultima.txt').read_text())
        return
    with ExitStack() as pilha:
        trava = pilha.enter_context((PASTA / 'ativo').open('w'))
        try:
            fcntl.flock(trava, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit('Homologação já iniciada. Consulte Painel.txt.') from None

        def iniciar_processo(*args, **kwargs):
            proc = subprocess.Popen(args, **kwargs)
            pilha.callback(parar, proc)
            return proc

        pilha.callback(publicar, PASTA / 'Painel.txt', 'Homologação local parada.\n')
        preparar()
        pg = iniciar_processo('postgres', '-D', PASTA / 'db', '-k', PASTA, '-p', '25489',
                              '-h', '127.0.0.1', '-c', 'ssl=on', '-c', f'ssl_cert_file={CERT}',
                              '-c', f'ssl_key_file={CHAVE}')
        for _ in range(80):
            if pg.poll() is not None:
                raise RuntimeError('PostgreSQL não iniciou')
            if subprocess.run(['pg_isready', '-q', '-d', 'postgres']).returncode == 0:
                break
            time.sleep(.25)
        else:
            raise RuntimeError('PostgreSQL não ficou pronto')
        smtp = caixa()
        smtp.start()
        pilha.callback(smtp.stop)
        env = configurar()
        web = iniciar_processo(sys.executable, '-m', 'gunicorn', '--workers', '1', '--threads', '4',
                                '--no-control-socket', '--bind', '127.0.0.1:18010',
                                'canalcidadao.wsgi:application', env=env)
        caddy = iniciar_processo('caddy', 'run', '--config', 'Caddyfile', cwd=PASTA)
        tls = ssl.create_default_context(cafile=str(CERT))
        ultima = PASTA / 'ultima.txt'
        tentar_em = 0
        while all(p.poll() is None for p in (pg, web, caddy)):
            tentar_em, situacao = acompanhar_copia(ultima, tentar_em)
            try:
                with urlopen(URL + '/saude/prontidao/', context=tls, timeout=4) as resposta:
                    estado = str(resposta.status)
            except OSError:
                estado = 'indisponível'
            linhas = sql(FILA).replace('|', '    |    ')
            emails = len(list((PASTA / 'correio').glob('*.eml')))
            publicar(PASTA / 'Painel.txt', f"""CIDADAON 1.0    /    HOMOLOGAÇÃO LOCAL    ·    {datetime.now():%d/%m/%Y %H:%M:%S}
Dados fictícios   ·   atualização a cada 5 segundos

HTTPS {estado}     {URL}/
PostgreSQL  ·  {BANCO}    |    SMTP local  ·  {emails} mensagem(ns)

Município     |   Total   |   Abertas   |   Resolvidas
{linhas}

Última cópia restaurada e conferida
{situacao}
""")
            time.sleep(5)
        raise RuntimeError('Serviço interrompido')


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--backup', action='store_true', help='Confere uma cópia extra com o serviço ativo')
    iniciar(parser.parse_args().backup)
