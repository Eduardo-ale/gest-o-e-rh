"""
Testes de performance para APIs
"""
import pytest
import time
from django.test import TestCase
from rest_framework.test import APIClient
from django.contrib.auth.models import User

from tests.factories import UserFactory, EmployeeFactory, TimeRecordFactory


@pytest.mark.performance
class TestAPIPerformance:
    """Testes de performance para APIs"""
    
    @pytest.fixture
    def authenticated_client(self):
        """Cliente autenticado para testes"""
        client = APIClient()
        user = UserFactory()
        user.set_password('testpass123')
        user.save()
        
        response = client.post('/api/auth/login/', {
            'username': user.username,
            'password': 'testpass123'
        })
        
        token = response.data['access']
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        return client
    
    @pytest.mark.django_db
    def test_employee_list_api_performance(self, authenticated_client, benchmark):
        """Testa performance da API de listagem de funcionários"""
        # Cria 1000 funcionários
        employees = [EmployeeFactory() for _ in range(1000)]
        
        def get_employees():
            return authenticated_client.get('/api/employees/')
        
        response = benchmark(get_employees)
        
        assert response.status_code == 200
        assert benchmark.stats['mean'] < 2.0  # Menos de 2 segundos
    
    @pytest.mark.django_db
    def test_employee_creation_api_performance(self, authenticated_client, benchmark):
        """Testa performance da API de criação de funcionários"""
        employee_data = {
            'employee_code': 'EMP001',
            'full_name': 'João Silva',
            'cpf': '12345678901',
            'pis': '12345678901',
            'email': 'joao@company.com',
            'phone': '11999999999',
            'hire_date': '2023-01-01',
            'base_salary': '5000.00',
            'department': 'TI',
            'position': 'Desenvolvedor'
        }
        
        def create_employee():
            return authenticated_client.post('/api/employees/', employee_data)
        
        response = benchmark(create_employee)
        
        assert response.status_code == 201
        assert benchmark.stats['mean'] < 1.0  # Menos de 1 segundo
    
    @pytest.mark.django_db
    def test_time_records_api_performance(self, authenticated_client, benchmark):
        """Testa performance da API de registros de ponto"""
        employee = EmployeeFactory()
        # Cria 1000 registros de ponto
        records = [TimeRecordFactory(employee=employee) for _ in range(1000)]
        
        def get_time_records():
            return authenticated_client.get(f'/api/timetracking/records/?employee={employee.id}')
        
        response = benchmark(get_time_records)
        
        assert response.status_code == 200
        assert benchmark.stats['mean'] < 3.0  # Menos de 3 segundos
    
    @pytest.mark.django_db
    def test_api_pagination_performance(self, authenticated_client):
        """Testa performance da paginação da API"""
        # Cria 5000 funcionários
        employees = [EmployeeFactory() for _ in range(5000)]
        
        # Testa primeira página
        start_time = time.time()
        response = authenticated_client.get('/api/employees/?page=1&page_size=50')
        first_page_time = time.time() - start_time
        
        assert response.status_code == 200
        assert len(response.data['results']) == 50
        assert first_page_time < 1.0
        
        # Testa página do meio
        start_time = time.time()
        response = authenticated_client.get('/api/employees/?page=50&page_size=50')
        middle_page_time = time.time() - start_time
        
        assert response.status_code == 200
        assert middle_page_time < 2.0
        
        # Testa última página
        start_time = time.time()
        response = authenticated_client.get('/api/employees/?page=100&page_size=50')
        last_page_time = time.time() - start_time
        
        assert response.status_code == 200
        assert last_page_time < 2.0
    
    @pytest.mark.django_db
    def test_api_filtering_performance(self, authenticated_client):
        """Testa performance de filtros da API"""
        # Cria funcionários com diferentes departamentos
        departments = ['TI', 'RH', 'Financeiro', 'Vendas', 'Marketing']
        for dept in departments:
            [EmployeeFactory(department=dept) for _ in range(200)]
        
        # Testa filtro por departamento
        start_time = time.time()
        response = authenticated_client.get('/api/employees/?department=TI')
        filter_time = time.time() - start_time
        
        assert response.status_code == 200
        assert len(response.data['results']) == 200
        assert filter_time < 1.0
        
        # Testa filtro por múltiplos campos
        start_time = time.time()
        response = authenticated_client.get('/api/employees/?department=TI&status=active')
        multi_filter_time = time.time() - start_time
        
        assert response.status_code == 200
        assert multi_filter_time < 1.5
    
    @pytest.mark.django_db
    def test_api_search_performance(self, authenticated_client):
        """Testa performance de busca da API"""
        # Cria funcionários com nomes variados
        names = [f'João Silva {i}' for i in range(1000)]
        for name in names:
            EmployeeFactory(full_name=name)
        
        # Testa busca por nome
        start_time = time.time()
        response = authenticated_client.get('/api/employees/?search=João Silva 500')
        search_time = time.time() - start_time
        
        assert response.status_code == 200
        assert search_time < 2.0
        
        # Testa busca parcial
        start_time = time.time()
        response = authenticated_client.get('/api/employees/?search=João')
        partial_search_time = time.time() - start_time
        
        assert response.status_code == 200
        assert partial_search_time < 3.0


@pytest.mark.performance
class TestAPIStressTest:
    """Testes de stress para APIs"""
    
    @pytest.mark.django_db
    @pytest.mark.slow
    def test_concurrent_api_requests(self):
        """Testa requisições simultâneas à API"""
        import threading
        import queue
        
        # Setup
        client = APIClient()
        user = UserFactory()
        user.set_password('testpass123')
        user.save()
        
        # Login
        response = client.post('/api/auth/login/', {
            'username': user.username,
            'password': 'testpass123'
        })
        token = response.data['access']
        
        # Cria funcionários para teste
        employees = [EmployeeFactory() for _ in range(100)]
        
        results_queue = queue.Queue()
        
        def make_request():
            test_client = APIClient()
            test_client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
            
            try:
                start_time = time.time()
                response = test_client.get('/api/employees/')
                end_time = time.time()
                
                results_queue.put({
                    'status_code': response.status_code,
                    'duration': end_time - start_time,
                    'success': True
                })
            except Exception as e:
                results_queue.put({
                    'success': False,
                    'error': str(e)
                })
        
        # Executa 50 requisições simultâneas
        threads = []
        for _ in range(50):
            thread = threading.Thread(target=make_request)
            threads.append(thread)
            thread.start()
        
        # Aguarda conclusão
        for thread in threads:
            thread.join()
        
        # Verifica resultados
        results = []
        while not results_queue.empty():
            results.append(results_queue.get())
        
        assert len(results) == 50
        assert all(result['success'] for result in results)
        assert all(result['status_code'] == 200 for result in results if result['success'])
        
        # Verifica se tempo médio está aceitável
        avg_duration = sum(r['duration'] for r in results if r['success']) / len(results)
        assert avg_duration < 5.0
    
    @pytest.mark.django_db
    def test_api_rate_limiting(self):
        """Testa limitação de taxa da API"""
        client = APIClient()
        user = UserFactory()
        user.set_password('testpass123')
        user.save()
        
        # Login
        response = client.post('/api/auth/login/', {
            'username': user.username,
            'password': 'testpass123'
        })
        token = response.data['access']
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        
        # Faz muitas requisições rapidamente
        responses = []
        for _ in range(100):
            response = client.get('/api/employees/')
            responses.append(response.status_code)
        
        # Verifica se não há muitos erros de rate limiting
        success_count = sum(1 for status in responses if status == 200)
        rate_limit_count = sum(1 for status in responses if status == 429)
        
        # Pelo menos 80% das requisições devem ser bem-sucedidas
        assert success_count >= 80
        
        # Se houver rate limiting, deve ser controlado
        if rate_limit_count > 0:
            assert rate_limit_count < 20  # Menos de 20% bloqueadas