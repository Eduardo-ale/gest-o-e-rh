"""
Comando para aquecer cache das integrações
"""
from django.core.management.base import BaseCommand
from sistema_rh.integrations.integration_service import integration_service


class Command(BaseCommand):
    help = 'Aquece o cache das integrações externas'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--integration',
            type=str,
            help='Nome da integração específica (banking, government, all)',
            default='all'
        )
    
    def handle(self, *args, **options):
        integration = options['integration']
        
        self.stdout.write(
            self.style.SUCCESS('=== Aquecimento de Cache ===')
        )
        
        try:
            if integration == 'all':
                self.stdout.write('Aquecendo cache de todas as integrações...')
                integration_service.warm_integration_caches()
                self.stdout.write(
                    self.style.SUCCESS('✓ Cache aquecido com sucesso')
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f'Aquecimento específico para {integration} não implementado')
                )
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Erro ao aquecer cache: {str(e)}')
            )