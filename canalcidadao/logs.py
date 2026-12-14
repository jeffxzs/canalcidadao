"""Registros de operação sem URLs, argumentos de rota ou conteúdo de exceções."""
from logging import Formatter


class RegistroOperacional(Formatter):
    def format(self, record):
        # Não chamar getMessage() ou super().format(), que incluem dados da requisição.
        pedido = getattr(record, 'request', None)
        rota = getattr(pedido, 'resolver_match', None)
        nome = getattr(rota, 'view_name', None) or '-'
        status = getattr(record, 'status_code', None)
        codigo = status if isinstance(status, int) else '-'
        falha = record.exc_info[0].__name__ if record.exc_info and record.exc_info[0] else '-'
        instante = self.formatTime(record, '%Y-%m-%dT%H:%M:%S%z')
        return f'{instante} {record.levelname} {record.name} http={codigo} rota={nome} erro={falha}'
