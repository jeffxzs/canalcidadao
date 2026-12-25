from django.apps import AppConfig


class CoreConfig(AppConfig):
    name = 'core'
    verbose_name = 'Atendimento municipal'

    def ready(self):
        from . import verificacoes  # noqa: F401
