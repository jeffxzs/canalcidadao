"""Confere o comando de e-mail com STARTTLS e caixa temporária em memória."""
from email import policy
from email.parser import BytesParser
import os
from pathlib import Path
import ssl
import subprocess
import sys

from aiosmtpd.controller import Controller


class CaixaLocal:
    def __init__(self):
        self.mensagens = []

    async def handle_DATA(self, server, session, envelope):
        if not session.ssl or envelope.rcpt_tos != ['destino@example.invalid']:
            return '550 Destino ou transporte incorreto'
        self.mensagens.append(BytesParser(policy=policy.default).parsebytes(envelope.content))
        return '250 OK'


def ensaiar(pasta):
    caixa = CaixaLocal()
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls.load_cert_chain(pasta / 'cert', pasta / 'key')
    servidor = Controller(caixa, hostname='127.0.0.1', port=15879, tls_context=tls, require_starttls=True)
    ambiente = dict(os.environ, SSL_CERT_FILE=str(pasta / 'cert'), SMTP_HOST='127.0.0.1',
                    SMTP_PORT='15879', CIDADAON_EMAIL_TESTE='destino@example.invalid')
    servidor.start()
    try:
        for parametros, total in [((), 0), (('--enviar-teste',), 1)]:
            subprocess.run([sys.executable, 'manage.py', 'verificar_smtp', *parametros],
                           env=ambiente, check=True)
            if len(caixa.mensagens) != total:
                raise RuntimeError('Quantidade de mensagens inesperada.')
        if caixa.mensagens[0]['Subject'] != 'CidadaOn | Teste de entrega':
            raise RuntimeError('Assunto inesperado.')
        print('STARTTLS e recebimento na caixa de teste local confirmados.')
    finally:
        servidor.stop()


if __name__ == '__main__':
    ensaiar(Path(sys.argv[1]))
