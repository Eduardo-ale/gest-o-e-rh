"""
Comando para executar testes de performance
"""
from django.core.management.base import BaseCommand
from sistema_rh.performance_tests import run_performance_suite, LoadTestRunner
from sistema_rh.cache_service import cache_service
from sistema_rh.storage import compress_static_files
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Executa testes de performance do sistema'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--type',
            choices=['all', 'database', 'cache', 'pagination', 'load'],
            default='all',
            help='Tipo de teste a executar'
        )
        
        parser.add_argument(
            '--compress-assets',
            action='store_true',
            help='Comprime assets estáticos após os testes'
        )
        
        parser.add_argument(
            '--load-users',
            type=int,
            default=10,
            help='Número de usuários simultâneos para teste de carga'
        )
        
        parser.add_argument(
            '--load-duration',
            type=int,
            default=60,
            help='Duração do teste de carga em segundos'
        )
    
    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS('Iniciando testes de performance...')
        )
        
        test_type = options['type']
        
        if test_type in ['all', 'database', 'cache', 'pagination']:
            self.stdout.write('Executando testes unitários de performance...')
            success = run_performance_suite()
            
            if success:
                self.stdout.write(
                    self.style.SUCCESS('Testes unitários de performance concluídos com sucesso!')
                )
            else:
                self.stdout.write(
                    self.style.ERROR('Alguns testes de performance falharam!')
                )
        
        if test_type in ['all', 'load']:
            self.stdout.write('Executando testes de carga...')
            self._run_load_tests(options['load_users'], options['load_duration'])
        
        if options['compress_assets']:
            self.stdout.write('Comprimindo assets estáticos...')
            compress_static_files()
            self.stdout.write(
                self.style.SUCCESS('Compressão de assets concluída!')
            )
        
        self.stdout.write(
            self.style.SUCCESS('Testes de performance finalizados!')
        )
    
    def _run_load_tests(self, concurrent_users, duration):
        """Executa testes de carga"""
        load_runner = LoadTestRunner()
        
        # Teste de listagem de funcionários
        def test_employee_list():
            from authentication.models import Employee
            list(Employee.objects.select_related('user').all()[:20])
        
        # Teste de cache
        def test_cache_operations():
            cache_service.set('load_test_key', {'data': 'test'}, 300)
            cache_service.get('load_test_key')
        
        tests = [
            ('employee_list', test_employee_list),
            ('cache_operations', test_cache_operations),
        ]
        
        for test_name, test_func in tests:
            self.stdout.write(f'Executando teste de carga: {test_name}')
            
            result = load_runner.run_load_test(
                test_name, test_func, concurrent_users, duration
            )
            
            self.stdout.write(
                f'  Requests/s: {result["requests_per_second"]:.2f}, '
                f'Tempo médio: {result["avg_response_time"]:.3f}s'
            )
        
        # Gera relatório
        report = load_runner.generate_report()
        self.stdout.write('\n' + report)