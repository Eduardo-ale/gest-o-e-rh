"""
Comando para testar todas as integrações externas
"""
from django.core.management.base import BaseCommand
from sistema_rh.integrations.integration_service import integration_service


class Command(BaseCommand):
    help = 'Testa todas as integrações externas do sistema'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--integration',
            type=str,
            help='Nome da integração específica para testar (banking, government, all)',
            default='all'
        )
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='Exibe informações detalhadas dos testes'
        )
    
    def handle(self, *args, **options):
        integration = options['integration']
        verbose = options['verbose']
        
        self.stdout.write(
            self.style.SUCCESS('=== Teste de Integrações Externas ===')
        )
        
        if integration == 'all':
            self.test_all_integrations(verbose)
        elif integration == 'banking':
            self.test_banking_integration(verbose)
        elif integration == 'government':
            self.test_government_integration(verbose)
        else:
            self.stdout.write(
                self.style.ERROR(f'Integração desconhecida: {integration}')
            )
            return
        
        self.stdout.write(
            self.style.SUCCESS('=== Teste Concluído ===')
        )
    
    def test_all_integrations(self, verbose=False):
        """Testa todas as integrações"""
        self.stdout.write('Testando todas as integrações...')
        
        try:
            results = integration_service.test_all_integrations()
            
            # Exibir resultados
            self.display_test_results(results, verbose)
            
            # Status geral
            if results['overall_status'] == 'success':
                self.stdout.write(
                    self.style.SUCCESS('✓ Todas as integrações estão funcionando')
                )
            elif results['overall_status'] == 'warning':
                self.stdout.write(
                    self.style.WARNING('⚠ Algumas integrações têm problemas')
                )
            else:
                self.stdout.write(
                    self.style.ERROR('✗ Falhas críticas nas integrações')
                )
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Erro ao testar integrações: {str(e)}')
            )
    
    def test_banking_integration(self, verbose=False):
        """Testa apenas integração bancária"""
        self.stdout.write('Testando integração bancária...')
        
        try:
            # Teste básico de validação bancária
            test_data = {
                'bank_code': '001',
                'agency': '0001',
                'account': '00000-0'
            }
            
            result = integration_service.validate_employee_banking_data(test_data)
            
            if not result.get('errors'):
                self.stdout.write(
                    self.style.SUCCESS('✓ Integração bancária respondendo')
                )
            else:
                self.stdout.write(
                    self.style.WARNING('⚠ Integração bancária com problemas')
                )
                
            if verbose:
                self.stdout.write(f'Detalhes: {result}')
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'✗ Erro na integração bancária: {str(e)}')
            )
    
    def test_government_integration(self, verbose=False):
        """Testa integrações governamentais"""
        self.stdout.write('Testando integrações governamentais...')
        
        try:
            # Verificar status de saúde das integrações governamentais
            health_status = integration_service.get_integrations_health_status()
            
            gov_integrations = [
                i for i in health_status.get('integrations', [])
                if i['name'] in ['esocial_api', 'receita_federal_api']
            ]
            
            if gov_integrations:
                healthy_count = sum(1 for i in gov_integrations if i['status'] == 'HEALTHY')
                
                if healthy_count == len(gov_integrations):
                    self.stdout.write(
                        self.style.SUCCESS('✓ Todas as integrações governamentais saudáveis')
                    )
                elif healthy_count > 0:
                    self.stdout.write(
                        self.style.WARNING(f'⚠ {healthy_count}/{len(gov_integrations)} integrações saudáveis')
                    )
                else:
                    self.stdout.write(
                        self.style.ERROR('✗ Nenhuma integração governamental saudável')
                    )
                    
                if verbose:
                    for integration in gov_integrations:
                        status_icon = '✓' if integration['status'] == 'HEALTHY' else '✗'
                        self.stdout.write(f'  {status_icon} {integration["name"]}: {integration["status"]}')
            else:
                self.stdout.write(
                    self.style.WARNING('⚠ Integrações governamentais não configuradas')
                )
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'✗ Erro nas integrações governamentais: {str(e)}')
            )
    
    def display_test_results(self, results, verbose=False):
        """Exibe resultados dos testes"""
        
        # Integração bancária
        banking_status = results.get('banking', {})
        banking_icon = self.get_status_icon(banking_status.get('status'))
        self.stdout.write(f'{banking_icon} Integração Bancária: {banking_status.get("status", "unknown")}')
        
        if verbose and banking_status.get('details'):
            self.stdout.write(f'  Detalhes: {banking_status["details"]}')
        
        # Integrações governamentais
        gov_status = results.get('government', {})
        gov_icon = self.get_status_icon(gov_status.get('status'))
        self.stdout.write(f'{gov_icon} Integrações Governamentais: {gov_status.get("status", "unknown")}')
        
        if verbose and gov_status.get('details'):
            self.stdout.write(f'  Detalhes: {gov_status["details"]}')
        
        # Erro geral se houver
        if 'error' in results:
            self.stdout.write(
                self.style.ERROR(f'Erro geral: {results["error"]}')
            )
    
    def get_status_icon(self, status):
        """Retorna ícone baseado no status"""
        icons = {
            'success': '✓',
            'warning': '⚠',
            'error': '✗',
            'unknown': '?'
        }
        return icons.get(status, '?')