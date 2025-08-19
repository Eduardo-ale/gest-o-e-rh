"""
Configuração do app de integrações externas
"""
from django.apps import AppConfig


class IntegrationsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'sistema_rh.integrations'
    verbose_name = 'Integrações Externas'
    
    def ready(self):
        """Configurações executadas quando o app está pronto"""
        # Importar sinais se necessário
        pass