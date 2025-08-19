"""
Testes de Performance para Aceitação - Sistema de Gestão de RH
Validação de performance em cenários reais de uso
"""

import pytest
from django.test import TestCase, Client, TransactionTestCase
from django.contrib.auth.models import User
from django.urls import reverse
from django.db import transaction
from datetime import datetime, date, timedelta
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import json

from authentication.models import UserProfile
from admissao.models import Employee, HiringProcess
from controle_ponto.models import TimeRecord
from folha_pagamento.models import PayrollPeriod, PayrollCalculation
from gestao_ferias.models import VacationRequest
from tests.factories.user_factory import UserFactory


class PerformanceTestBase(TransactionTestCase):
    """Classe base para testes de performance"""
    
    def setUp(self):
        self.client = Client()
        
        # Criar usuário RH
        self.hr_user = UserFactory(username='rh_performance')
        self.hr_profile = UserProfile.objects.create(
            user=self.hr_user,
            role='rh',
            department='Recursos Humanos'
        )
        
        # Criar usuário funcionário
        self.employee_user = UserFactory(username='funcionario_performance')
        self.employee_profile = UserProfile.objects.create(
            user=self.employee_user,
            role='funcionario',
            department='Operacional'
        )
        
    def create_test_employees(self, count=100):
        """Criar funcionários de teste para performance"""
        employees = []
        
        for i in range(count):
            user = UserFactory(username=f'emp_perf_{i}')
            profile = UserProfile.objects.create(
                user=user,
                role='funcionario',
                department=f'Dept_{i % 10}'
            )
            
            employee = Employee.objects.create(
                user_profile=profile,
                employee_code=f'EMP{i:04d}',
                full_name=f'Funcionário {i}',
                cpf=f'{i:011d}',
                pis=f'{i:011d}',
                birth_date=date(1980 + (i % 40), 1 + (i % 12), 1 + (i % 28)),
                email=f'funcionario{i}@empresa.com',
                phone=f'119999{i:04d}',
                hire_date=date.today() - timedelta(days=i),
                base_salary=2000.00 + (i * 10),
                department=f'Dept_{i % 10}',
                position=f'Cargo_{i % 5}'
            )
            employees.append(employee)
            
        return employees
        
    def measure_response_time(self, url, method='GET', data=None, user=None):
        """Medir tempo de resposta de uma requisição"""
        if user:
            self.client.force_login(user)
            
        start_time = time.time()
        
        if method == 'GET':
            response = self.client.get(url, data or {})
        elif method == 'POST':
            response = self.client.post(url, data or {})
            
        end_time = time.time()
        
        return {
            'response_time': end_time - start_time,
            'status_code': response.status_code,
            'response': response
        }


class TestDashboardPerformance(PerformanceTestBase):
    """Testes de performance do dashboard"""
    
    def test_dashboard_load_time_with_many_employees(self):
        """Teste de tempo de carregamento do dashboard com muitos funcionários"""
        # Criar 500 funcionários
        employees = self.create_test_employees(500)
        
        # Criar alguns registros de ponto para hoje
        today = date.today()
        for i, employee in enumerate(employees[:50]):  # Apenas 50 para não sobrecarregar
            TimeRecord.objects.create(
                employee=employee,
                timestamp=datetime.combine(today, datetime.min.time().replace(hour=8)),
                record_type='entrada'
            )
            
        # Medir tempo de carregamento do dashboard
        result = self.measure_response_time(
            reverse('sistema_rh:dashboard'),
            user=self.hr_user
        )
        
        self.assertEqual(result['status_code'], 200)
        self.assertLess(
            result['response_time'], 
            3.0, 
            f"Dashboard demorou {result['response_time']:.2f}s com 500 funcionários (limite: 3s)"
        )
        
    def test_dashboard_concurrent_access(self):
        """Teste de acesso simultâneo ao dashboard"""
        # Criar funcionários
        self.create_test_employees(100)
        
        # Criar múltiplos usuários
        users = []
        for i in range(10):
            user = UserFactory(username=f'concurrent_user_{i}')
            UserProfile.objects.create(
                user=user,
                role='rh',
                department='RH'
            )
            users.append(user)
            
        def access_dashboard(user):
            client = Client()
            client.force_login(user)
            
            start_time = time.time()
            response = client.get(reverse('sistema_rh:dashboard'))
            end_time = time.time()
            
            return {
                'user': user.username,
                'response_time': end_time - start_time,
                'status_code': response.status_code
            }
            
        # Executar acessos simultâneos
        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(access_dashboard, user) for user in users]
            results = [future.result() for future in as_completed(futures)]
            
        # Verificar resultados
        for result in results:
            self.assertEqual(result['status_code'], 200)
            self.assertLess(
                result['response_time'],
                5.0,
                f"Acesso simultâneo por {result['user']} demorou {result['response_time']:.2f}s"
            )


class TestPayrollPerformance(PerformanceTestBase):
    """Testes de performance da folha de pagamento"""
    
    def test_payroll_calculation_performance(self):
        """Teste de performance do cálculo de folha para muitos funcionários"""
        # Criar 1000 funcionários
        employees = self.create_test_employees(1000)
        
        # Criar período de folha
        period = PayrollPeriod.objects.create(
            month=date.today().month,
            year=date.today().year,
            start_date=date.today().replace(day=1),
            end_date=date.today().replace(day=28),
            status='aberto'
        )
        
        # Medir tempo de processamento da folha
        start_time = time.time()
        
        result = self.measure_response_time(
            reverse('folha_pagamento:process_payroll', args=[period.id]),
            method='POST',
            user=self.hr_user
        )
        
        end_time = time.time()
        processing_time = end_time - start_time
        
        # Verificar se processamento foi bem-sucedido
        self.assertIn(result['status_code'], [200, 202])  # 202 para processamento assíncrono
        
        # Verificar se tempo está dentro do aceitável (máximo 30 segundos para 1000 funcionários)
        self.assertLess(
            processing_time,
            30.0,
            f"Processamento de folha para 1000 funcionários demorou {processing_time:.2f}s"
        )
        
    def test_payslip_generation_batch_performance(self):
        """Teste de performance de geração em lote de contracheques"""
        # Criar funcionários e cálculos
        employees = self.create_test_employees(200)
        
        period = PayrollPeriod.objects.create(
            month=date.today().month,
            year=date.today().year,
            start_date=date.today().replace(day=1),
            end_date=date.today().replace(day=28)
        )
        
        # Criar cálculos de folha
        calculations = []
        for employee in employees:
            calculation = PayrollCalculation.objects.create(
                employee=employee,
                period=period,
                base_amount=employee.base_salary,
                overtime_amount=200.00,
                deductions=300.00,
                net_amount=employee.base_salary - 100.00
            )
            calculations.append(calculation)
            
        # Medir tempo de geração em lote
        result = self.measure_response_time(
            reverse('folha_pagamento:generate_payslips_batch'),
            method='POST',
            data={'period_id': period.id},
            user=self.hr_user
        )
        
        self.assertIn(result['status_code'], [200, 202])
        self.assertLess(
            result['response_time'],
            15.0,
            f"Geração de 200 contracheques demorou {result['response_time']:.2f}s"
        )


class TestTimeTrackingPerformance(PerformanceTestBase):
    """Testes de performance do controle de ponto"""
    
    def test_time_record_insertion_performance(self):
        """Teste de performance de inserção de registros de ponto"""
        employees = self.create_test_employees(100)
        
        # Simular registros simultâneos de ponto
        def record_time_for_employee(employee):
            client = Client()
            user = employee.user_profile.user
            client.force_login(user)
            
            start_time = time.time()
            response = client.post(
                reverse('controle_ponto:record_time'),
                data={
                    'record_type': 'entrada',
                    'timestamp': datetime.now().isoformat()
                }
            )
            end_time = time.time()
            
            return {
                'employee': employee.employee_code,
                'response_time': end_time - start_time,
                'status_code': response.status_code
            }
            
        # Executar registros simultâneos
        with ThreadPoolExecutor(max_workers=20) as executor:
            futures = [
                executor.submit(record_time_for_employee, emp) 
                for emp in employees[:50]  # 50 registros simultâneos
            ]
            results = [future.result() for future in as_completed(futures)]
            
        # Verificar resultados
        successful_records = [r for r in results if r['status_code'] == 201]
        avg_response_time = sum(r['response_time'] for r in successful_records) / len(successful_records)
        
        self.assertGreaterEqual(len(successful_records), 45)  # Pelo menos 90% de sucesso
        self.assertLess(
            avg_response_time,
            1.0,
            f"Tempo médio de registro de ponto: {avg_response_time:.2f}s"
        )
        
    def test_time_report_generation_performance(self):
        """Teste de performance de geração de relatórios de ponto"""
        employees = self.create_test_employees(100)
        
        # Criar registros de ponto para o último mês
        start_date = date.today() - timedelta(days=30)
        
        for employee in employees:
            for day in range(30):
                work_date = start_date + timedelta(days=day)
                
                # Pular fins de semana
                if work_date.weekday() >= 5:
                    continue
                    
                # Criar registros do dia
                TimeRecord.objects.create(
                    employee=employee,
                    timestamp=datetime.combine(work_date, datetime.min.time().replace(hour=8)),
                    record_type='entrada'
                )
                
                TimeRecord.objects.create(
                    employee=employee,
                    timestamp=datetime.combine(work_date, datetime.min.time().replace(hour=17)),
                    record_type='saida'
                )
                
        # Medir tempo de geração de relatório mensal
        result = self.measure_response_time(
            reverse('controle_ponto:monthly_report'),
            data={
                'month': date.today().month,
                'year': date.today().year,
                'format': 'json'
            },
            user=self.hr_user
        )
        
        self.assertEqual(result['status_code'], 200)
        self.assertLess(
            result['response_time'],
            10.0,
            f"Relatório mensal para 100 funcionários demorou {result['response_time']:.2f}s"
        )


class TestDatabasePerformance(PerformanceTestBase):
    """Testes de performance do banco de dados"""
    
    def test_employee_search_performance(self):
        """Teste de performance de busca de funcionários"""
        # Criar muitos funcionários
        employees = self.create_test_employees(2000)
        
        # Testar diferentes tipos de busca
        search_terms = [
            'Funcionário 1',  # Busca por nome
            'EMP0001',        # Busca por código
            '00000000001',    # Busca por CPF
            'Dept_1'          # Busca por departamento
        ]
        
        for term in search_terms:
            result = self.measure_response_time(
                reverse('admissao:search_employees'),
                data={'q': term},
                user=self.hr_user
            )
            
            self.assertEqual(result['status_code'], 200)
            self.assertLess(
                result['response_time'],
                2.0,
                f"Busca por '{term}' em 2000 funcionários demorou {result['response_time']:.2f}s"
            )
            
    def test_pagination_performance(self):
        """Teste de performance de paginação"""
        # Criar muitos funcionários
        self.create_test_employees(1000)
        
        # Testar diferentes páginas
        pages_to_test = [1, 5, 10, 20]
        
        for page in pages_to_test:
            result = self.measure_response_time(
                reverse('admissao:employee_list'),
                data={'page': page, 'per_page': 50},
                user=self.hr_user
            )
            
            self.assertEqual(result['status_code'], 200)
            self.assertLess(
                result['response_time'],
                1.5,
                f"Página {page} da lista de funcionários demorou {result['response_time']:.2f}s"
            )


class TestMemoryUsagePerformance(PerformanceTestBase):
    """Testes de uso de memória"""
    
    def test_large_dataset_memory_usage(self):
        """Teste de uso de memória com grandes volumes de dados"""
        import psutil
        import os
        
        # Medir memória inicial
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Criar grande volume de dados
        employees = self.create_test_employees(1000)
        
        # Criar registros de ponto para todos
        today = date.today()
        for employee in employees:
            TimeRecord.objects.create(
                employee=employee,
                timestamp=datetime.combine(today, datetime.min.time().replace(hour=8)),
                record_type='entrada'
            )
            
        # Medir memória após criação dos dados
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = final_memory - initial_memory
        
        # Verificar se aumento de memória está dentro do aceitável
        self.assertLess(
            memory_increase,
            500,  # Máximo 500MB de aumento
            f"Aumento de memória: {memory_increase:.2f}MB"
        )
        
    def test_query_optimization(self):
        """Teste de otimização de queries"""
        from django.test.utils import override_settings
        from django.db import connection
        
        # Criar dados de teste
        employees = self.create_test_employees(100)
        
        # Resetar contador de queries
        connection.queries_log.clear()
        
        with override_settings(DEBUG=True):
            # Executar operação que pode gerar N+1 queries
            result = self.measure_response_time(
                reverse('admissao:employee_list'),
                user=self.hr_user
            )
            
            # Verificar número de queries
            num_queries = len(connection.queries)
            
            self.assertEqual(result['status_code'], 200)
            self.assertLess(
                num_queries,
                20,  # Máximo 20 queries para listar funcionários
                f"Lista de funcionários executou {num_queries} queries"
            )


class TestCachePerformance(PerformanceTestBase):
    """Testes de performance do cache"""
    
    def test_dashboard_cache_effectiveness(self):
        """Teste de efetividade do cache no dashboard"""
        # Criar dados
        self.create_test_employees(200)
        
        # Primeira requisição (sem cache)
        result1 = self.measure_response_time(
            reverse('sistema_rh:dashboard'),
            user=self.hr_user
        )
        
        # Segunda requisição (com cache)
        result2 = self.measure_response_time(
            reverse('sistema_rh:dashboard'),
            user=self.hr_user
        )
        
        # Cache deve melhorar performance
        improvement = result1['response_time'] - result2['response_time']
        improvement_percentage = (improvement / result1['response_time']) * 100
        
        self.assertGreater(
            improvement_percentage,
            20,  # Pelo menos 20% de melhoria
            f"Cache melhorou performance em apenas {improvement_percentage:.1f}%"
        )
        
    def test_report_cache_performance(self):
        """Teste de performance do cache de relatórios"""
        employees = self.create_test_employees(100)
        
        # Criar dados para relatório
        period = PayrollPeriod.objects.create(
            month=date.today().month,
            year=date.today().year,
            start_date=date.today().replace(day=1),
            end_date=date.today().replace(day=28)
        )
        
        for employee in employees:
            PayrollCalculation.objects.create(
                employee=employee,
                period=period,
                base_amount=employee.base_salary,
                net_amount=employee.base_salary - 200
            )
            
        # Primeira geração do relatório
        result1 = self.measure_response_time(
            reverse('relatorios_gerenciais:payroll_summary'),
            data={'period_id': period.id},
            user=self.hr_user
        )
        
        # Segunda geração (deve usar cache)
        result2 = self.measure_response_time(
            reverse('relatorios_gerenciais:payroll_summary'),
            data={'period_id': period.id},
            user=self.hr_user
        )
        
        # Verificar melhoria de performance
        self.assertLess(
            result2['response_time'],
            result1['response_time'] * 0.5,  # Pelo menos 50% mais rápido
            f"Cache não melhorou significativamente: {result1['response_time']:.2f}s -> {result2['response_time']:.2f}s"
        )


if __name__ == '__main__':
    pytest.main([__file__])