"""
Testes de performance para folha de pagamento
"""
import pytest
import time
from django.test import TestCase
from django.db import connection
from django.test.utils import override_settings

from folha_pagamento.services import PayrollService
from tests.factories import EmployeeFactory, PayrollPeriodFactory


@pytest.mark.performance
class TestPayrollPerformance:
    """Testes de performance para folha de pagamento"""
    
    @pytest.mark.django_db
    def test_payroll_calculation_performance_100_employees(self, benchmark):
        """Testa performance de cálculo para 100 funcionários"""
        # Setup
        period = PayrollPeriodFactory()
        employees = [EmployeeFactory() for _ in range(100)]
        payroll_service = PayrollService()
        
        # Benchmark do cálculo
        def calculate_payroll():
            return payroll_service.calculate_payroll(period)
        
        result = benchmark(calculate_payroll)
        
        # Verificações
        assert len(result) == 100
        assert benchmark.stats['mean'] < 5.0  # Menos de 5 segundos
    
    @pytest.mark.django_db
    def test_payroll_calculation_performance_1000_employees(self, benchmark):
        """Testa performance de cálculo para 1000 funcionários"""
        # Setup
        period = PayrollPeriodFactory()
        employees = [EmployeeFactory() for _ in range(1000)]
        payroll_service = PayrollService()
        
        # Benchmark do cálculo
        def calculate_payroll():
            return payroll_service.calculate_payroll(period)
        
        result = benchmark(calculate_payroll)
        
        # Verificações
        assert len(result) == 1000
        assert benchmark.stats['mean'] < 30.0  # Menos de 30 segundos
    
    @pytest.mark.django_db
    def test_payroll_export_performance(self, benchmark):
        """Testa performance de exportação de folha"""
        # Setup
        period = PayrollPeriodFactory()
        employees = [EmployeeFactory() for _ in range(500)]
        payroll_service = PayrollService()
        
        # Calcula folha primeiro
        payroll_service.calculate_payroll(period)
        
        # Benchmark da exportação
        def export_payroll():
            return payroll_service.export_to_esocial(period)
        
        result = benchmark(export_payroll)
        
        # Verificações
        assert result is not None
        assert benchmark.stats['mean'] < 10.0  # Menos de 10 segundos
    
    @pytest.mark.django_db
    def test_database_queries_optimization(self):
        """Testa otimização de queries do banco"""
        period = PayrollPeriodFactory()
        employees = [EmployeeFactory() for _ in range(50)]
        payroll_service = PayrollService()
        
        # Conta queries antes da otimização
        with self.assertNumQueries(expected_num=None) as context:
            payroll_service.calculate_payroll(period)
        
        # Verifica se número de queries está otimizado
        # Para 50 funcionários, não deveria passar de 10 queries
        assert len(context.captured_queries) <= 10
    
    @pytest.mark.django_db
    def test_memory_usage_large_payroll(self):
        """Testa uso de memória em folha grande"""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Cria folha grande
        period = PayrollPeriodFactory()
        employees = [EmployeeFactory() for _ in range(1000)]
        payroll_service = PayrollService()
        
        # Calcula folha
        payroll_service.calculate_payroll(period)
        
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = final_memory - initial_memory
        
        # Verifica se aumento de memória está controlado
        assert memory_increase < 500  # Menos de 500MB de aumento


@pytest.mark.performance
class TestPayrollStressTest:
    """Testes de stress para folha de pagamento"""
    
    @pytest.mark.django_db
    @pytest.mark.slow
    def test_concurrent_payroll_calculations(self):
        """Testa cálculos simultâneos de folha"""
        import threading
        import queue
        
        # Setup
        periods = [PayrollPeriodFactory() for _ in range(5)]
        for period in periods:
            [EmployeeFactory() for _ in range(100)]
        
        payroll_service = PayrollService()
        results_queue = queue.Queue()
        
        def calculate_period(period):
            try:
                start_time = time.time()
                result = payroll_service.calculate_payroll(period)
                end_time = time.time()
                results_queue.put({
                    'period': period.id,
                    'duration': end_time - start_time,
                    'success': True,
                    'count': len(result)
                })
            except Exception as e:
                results_queue.put({
                    'period': period.id,
                    'success': False,
                    'error': str(e)
                })
        
        # Executa threads simultâneas
        threads = []
        for period in periods:
            thread = threading.Thread(target=calculate_period, args=(period,))
            threads.append(thread)
            thread.start()
        
        # Aguarda conclusão
        for thread in threads:
            thread.join()
        
        # Verifica resultados
        results = []
        while not results_queue.empty():
            results.append(results_queue.get())
        
        assert len(results) == 5
        assert all(result['success'] for result in results)
        assert all(result['duration'] < 10.0 for result in results)
    
    @pytest.mark.django_db
    @pytest.mark.slow
    def test_payroll_calculation_scalability(self):
        """Testa escalabilidade do cálculo de folha"""
        payroll_service = PayrollService()
        results = []
        
        # Testa com diferentes quantidades de funcionários
        employee_counts = [10, 50, 100, 500, 1000]
        
        for count in employee_counts:
            period = PayrollPeriodFactory()
            employees = [EmployeeFactory() for _ in range(count)]
            
            start_time = time.time()
            calculations = payroll_service.calculate_payroll(period)
            end_time = time.time()
            
            duration = end_time - start_time
            results.append({
                'employee_count': count,
                'duration': duration,
                'calculations_count': len(calculations)
            })
        
        # Verifica escalabilidade linear (aproximadamente)
        for i in range(1, len(results)):
            prev_result = results[i-1]
            curr_result = results[i]
            
            # Razão de funcionários
            employee_ratio = curr_result['employee_count'] / prev_result['employee_count']
            
            # Razão de tempo (deve ser próxima à razão de funcionários)
            time_ratio = curr_result['duration'] / prev_result['duration']
            
            # Aceita até 50% de overhead adicional
            assert time_ratio <= employee_ratio * 1.5
    
    @pytest.mark.django_db
    def test_payroll_calculation_with_high_load(self):
        """Testa cálculo sob alta carga"""
        # Simula alta carga no sistema
        period = PayrollPeriodFactory()
        employees = [EmployeeFactory() for _ in range(2000)]
        payroll_service = PayrollService()
        
        # Executa múltiplas operações simultâneas
        start_time = time.time()
        
        # Cálculo principal
        calculations = payroll_service.calculate_payroll(period)
        
        # Operações adicionais para simular carga
        for _ in range(10):
            payroll_service.validate_payroll_calculations(period)
        
        end_time = time.time()
        total_duration = end_time - start_time
        
        # Verificações
        assert len(calculations) == 2000
        assert total_duration < 60.0  # Menos de 1 minuto
        
        # Verifica integridade dos dados
        assert all(calc.net_amount > 0 for calc in calculations)
        assert all(calc.employee_id is not None for calc in calculations)