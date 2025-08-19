"""
Testes de performance e benchmarks do sistema
"""
import time
import statistics
from typing import Dict, List, Any, Callable
from django.test import TestCase, TransactionTestCase
from django.test.utils import override_settings
from django.db import connection
from django.core.cache import cache
from django.contrib.auth.models import User
from authentication.models import Employee
from controle_ponto.models import TimeRecord
from folha_pagamento.models import PayrollCalculation, PayrollPeriod
from gestao_ferias.models import VacationRequest
import logging

logger = logging.getLogger(__name__)


class PerformanceTestCase(TestCase):
    """Classe base para testes de performance"""
    
    def setUp(self):
        """Configuração inicial dos testes"""
        self.performance_data = {}
        cache.clear()
    
    def measure_time(self, func: Callable, *args, **kwargs) -> Dict[str, Any]:
        """Mede tempo de execução de uma função"""
        start_time = time.time()
        initial_queries = len(connection.queries)
        
        result = func(*args, **kwargs)
        
        end_time = time.time()
        final_queries = len(connection.queries)
        
        return {
            'result': result,
            'execution_time': end_time - start_time,
            'query_count': final_queries - initial_queries,
            'queries': connection.queries[initial_queries:final_queries]
        }
    
    def benchmark_function(self, func: Callable, iterations: int = 10, 
                          *args, **kwargs) -> Dict[str, Any]:
        """Executa benchmark de uma função"""
        times = []
        query_counts = []
        
        for _ in range(iterations):
            cache.clear()  # Limpa cache entre execuções
            connection.queries_log.clear()
            
            measurement = self.measure_time(func, *args, **kwargs)
            times.append(measurement['execution_time'])
            query_counts.append(measurement['query_count'])
        
        return {
            'iterations': iterations,
            'avg_time': statistics.mean(times),
            'min_time': min(times),
            'max_time': max(times),
            'std_dev': statistics.stdev(times) if len(times) > 1 else 0,
            'avg_queries': statistics.mean(query_counts),
            'total_time': sum(times),
        }


class DatabasePerformanceTests(PerformanceTestCase):
    """Testes de performance do banco de dados"""
    
    @classmethod
    def setUpTestData(cls):
        """Cria dados de teste"""
        # Cria usuários e funcionários
        cls.users = []
        cls.employees = []
        
        for i in range(100):
            user = User.objects.create_user(
                username=f'user{i}',
                email=f'user{i}@test.com',
                first_name=f'User{i}',
                last_name='Test'
            )
            cls.users.append(user)
            
            employee = Employee.objects.create(
                user=user,
                employee_code=f'EMP{i:03d}',
                status='active',
                base_salary=5000.00
            )
            cls.employees.append(employee)
    
    def test_employee_list_performance(self):
        """Testa performance da listagem de funcionários"""
        def get_employees():
            return list(Employee.objects.select_related('user').all())
        
        benchmark = self.benchmark_function(get_employees, iterations=5)
        
        # Assertions de performance
        self.assertLess(benchmark['avg_time'], 0.5, 
                       f"Listagem de funcionários muito lenta: {benchmark['avg_time']:.3f}s")
        self.assertLess(benchmark['avg_queries'], 5,
                       f"Muitas queries na listagem: {benchmark['avg_queries']}")
        
        logger.info(f"Employee list performance: {benchmark}")
    
    def test_employee_detail_performance(self):
        """Testa performance dos detalhes do funcionário"""
        employee = self.employees[0]
        
        def get_employee_detail():
            return Employee.objects.select_related('user').get(id=employee.id)
        
        benchmark = self.benchmark_function(get_employee_detail, iterations=10)
        
        self.assertLess(benchmark['avg_time'], 0.1,
                       f"Detalhe do funcionário muito lento: {benchmark['avg_time']:.3f}s")
        self.assertLessEqual(benchmark['avg_queries'], 2,
                            f"Muitas queries no detalhe: {benchmark['avg_queries']}")
        
        logger.info(f"Employee detail performance: {benchmark}")
    
    def test_bulk_operations_performance(self):
        """Testa performance de operações em lote"""
        def bulk_create_time_records():
            records = []
            for employee in self.employees[:10]:
                for day in range(1, 31):
                    records.append(TimeRecord(
                        employee=employee,
                        timestamp=f'2024-01-{day:02d} 08:00:00',
                        record_type='entry'
                    ))
            return TimeRecord.objects.bulk_create(records)
        
        benchmark = self.benchmark_function(bulk_create_time_records, iterations=3)
        
        self.assertLess(benchmark['avg_time'], 2.0,
                       f"Bulk create muito lento: {benchmark['avg_time']:.3f}s")
        
        logger.info(f"Bulk operations performance: {benchmark}")


class CachePerformanceTests(PerformanceTestCase):
    """Testes de performance do sistema de cache"""
    
    def setUp(self):
        super().setUp()
        from sistema_rh.cache_service import cache_service
        self.cache_service = cache_service
    
    def test_cache_hit_performance(self):
        """Testa performance de cache hits"""
        key = 'test_key'
        value = {'data': 'test_value', 'number': 123}
        
        # Armazena no cache
        self.cache_service.set(key, value)
        
        def get_from_cache():
            return self.cache_service.get(key)
        
        benchmark = self.benchmark_function(get_from_cache, iterations=100)
        
        self.assertLess(benchmark['avg_time'], 0.001,
                       f"Cache hit muito lento: {benchmark['avg_time']:.6f}s")
        
        logger.info(f"Cache hit performance: {benchmark}")
    
    def test_cache_miss_performance(self):
        """Testa performance de cache misses"""
        def get_nonexistent_key():
            return self.cache_service.get('nonexistent_key')
        
        benchmark = self.benchmark_function(get_nonexistent_key, iterations=50)
        
        self.assertLess(benchmark['avg_time'], 0.01,
                       f"Cache miss muito lento: {benchmark['avg_time']:.6f}s")
        
        logger.info(f"Cache miss performance: {benchmark}")


class PaginationPerformanceTests(PerformanceTestCase):
    """Testes de performance da paginação"""
    
    @classmethod
    def setUpTestData(cls):
        """Cria dados para teste de paginação"""
        cls.users = []
        for i in range(1000):  # Mais dados para testar paginação
            user = User.objects.create_user(
                username=f'paguser{i}',
                email=f'paguser{i}@test.com'
            )
            cls.users.append(user)
    
    def test_first_page_performance(self):
        """Testa performance da primeira página"""
        from sistema_rh.pagination import OptimizedPageNumberPagination
        from django.http import HttpRequest
        
        def get_first_page():
            request = HttpRequest()
            request.GET = {'page': '1', 'page_size': '20'}
            
            paginator = OptimizedPageNumberPagination()
            queryset = User.objects.all()
            return paginator.paginate_queryset(queryset, request)
        
        benchmark = self.benchmark_function(get_first_page, iterations=10)
        
        self.assertLess(benchmark['avg_time'], 0.1,
                       f"Primeira página muito lenta: {benchmark['avg_time']:.3f}s")
        
        logger.info(f"First page performance: {benchmark}")
    
    def test_last_page_performance(self):
        """Testa performance da última página"""
        from sistema_rh.pagination import OptimizedPageNumberPagination
        from django.http import HttpRequest
        
        def get_last_page():
            request = HttpRequest()
            request.GET = {'page': '50', 'page_size': '20'}  # Última página
            
            paginator = OptimizedPageNumberPagination()
            queryset = User.objects.all()
            return paginator.paginate_queryset(queryset, request)
        
        benchmark = self.benchmark_function(get_last_page, iterations=10)
        
        self.assertLess(benchmark['avg_time'], 0.2,
                       f"Última página muito lenta: {benchmark['avg_time']:.3f}s")
        
        logger.info(f"Last page performance: {benchmark}")


class QueryOptimizationTests(PerformanceTestCase):
    """Testes de otimização de queries"""
    
    @classmethod
    def setUpTestData(cls):
        """Cria dados para teste de queries"""
        cls.employees = []
        for i in range(50):
            user = User.objects.create_user(
                username=f'queryuser{i}',
                email=f'queryuser{i}@test.com'
            )
            employee = Employee.objects.create(
                user=user,
                employee_code=f'QRY{i:03d}',
                status='active'
            )
            cls.employees.append(employee)
    
    def test_n_plus_one_problem(self):
        """Testa se há problemas de N+1 queries"""
        def get_employees_with_users_bad():
            employees = Employee.objects.all()
            return [(emp.id, emp.user.username) for emp in employees]
        
        def get_employees_with_users_good():
            employees = Employee.objects.select_related('user').all()
            return [(emp.id, emp.user.username) for emp in employees]
        
        bad_benchmark = self.benchmark_function(get_employees_with_users_bad, iterations=3)
        good_benchmark = self.benchmark_function(get_employees_with_users_good, iterations=3)
        
        # A versão otimizada deve usar menos queries
        self.assertLess(good_benchmark['avg_queries'], bad_benchmark['avg_queries'],
                       "Otimização select_related não está funcionando")
        
        # E deve ser mais rápida
        self.assertLess(good_benchmark['avg_time'], bad_benchmark['avg_time'],
                       "Versão otimizada não é mais rápida")
        
        logger.info(f"N+1 problem test - Bad: {bad_benchmark}, Good: {good_benchmark}")


class LoadTestRunner:
    """Executor de testes de carga"""
    
    def __init__(self):
        self.results = {}
    
    def run_load_test(self, test_name: str, test_func: Callable, 
                     concurrent_users: int = 10, duration: int = 60):
        """Executa teste de carga"""
        import threading
        import queue
        
        results_queue = queue.Queue()
        start_time = time.time()
        
        def worker():
            worker_results = []
            while time.time() - start_time < duration:
                try:
                    start = time.time()
                    test_func()
                    end = time.time()
                    worker_results.append(end - start)
                except Exception as e:
                    logger.error(f"Erro no teste de carga: {e}")
                
                time.sleep(0.1)  # Pequena pausa entre requests
            
            results_queue.put(worker_results)
        
        # Inicia threads
        threads = []
        for _ in range(concurrent_users):
            thread = threading.Thread(target=worker)
            thread.start()
            threads.append(thread)
        
        # Aguarda conclusão
        for thread in threads:
            thread.join()
        
        # Coleta resultados
        all_times = []
        while not results_queue.empty():
            all_times.extend(results_queue.get())
        
        if all_times:
            self.results[test_name] = {
                'concurrent_users': concurrent_users,
                'duration': duration,
                'total_requests': len(all_times),
                'avg_response_time': statistics.mean(all_times),
                'min_response_time': min(all_times),
                'max_response_time': max(all_times),
                'requests_per_second': len(all_times) / duration,
                'std_dev': statistics.stdev(all_times) if len(all_times) > 1 else 0,
            }
        
        return self.results[test_name]
    
    def generate_report(self) -> str:
        """Gera relatório dos testes de performance"""
        report = "=== RELATÓRIO DE PERFORMANCE ===\n\n"
        
        for test_name, results in self.results.items():
            report += f"Teste: {test_name}\n"
            report += f"  Usuários simultâneos: {results['concurrent_users']}\n"
            report += f"  Duração: {results['duration']}s\n"
            report += f"  Total de requests: {results['total_requests']}\n"
            report += f"  Requests por segundo: {results['requests_per_second']:.2f}\n"
            report += f"  Tempo médio de resposta: {results['avg_response_time']:.3f}s\n"
            report += f"  Tempo mínimo: {results['min_response_time']:.3f}s\n"
            report += f"  Tempo máximo: {results['max_response_time']:.3f}s\n"
            report += f"  Desvio padrão: {results['std_dev']:.3f}s\n"
            report += "\n"
        
        return report


def run_performance_suite():
    """Executa suite completa de testes de performance"""
    import django
    from django.test.utils import get_runner
    from django.conf import settings
    
    django.setup()
    
    # Configura runner de testes
    TestRunner = get_runner(settings)
    test_runner = TestRunner(verbosity=2, interactive=False)
    
    # Lista de testes de performance
    test_modules = [
        'sistema_rh.performance_tests.DatabasePerformanceTests',
        'sistema_rh.performance_tests.CachePerformanceTests',
        'sistema_rh.performance_tests.PaginationPerformanceTests',
        'sistema_rh.performance_tests.QueryOptimizationTests',
    ]
    
    # Executa testes
    failures = test_runner.run_tests(test_modules)
    
    if failures:
        logger.error(f"Testes de performance falharam: {failures} falhas")
    else:
        logger.info("Todos os testes de performance passaram!")
    
    return failures == 0