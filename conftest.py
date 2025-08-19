"""
Configuração global para testes do sistema de RH
"""
import pytest
import os
import django
from django.conf import settings
from django.test import override_settings
from django.core.management import call_command
from django.db import transaction
from unittest.mock import patch
import factory
from faker import Faker

# Configurar Django para testes
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings_test')
django.setup()

fake = Faker('pt_BR')

@pytest.fixture(scope='session')
def django_db_setup():
    """Configuração do banco de dados para testes"""
    settings.DATABASES['default'] = {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': ':memory:',
    }

@pytest.fixture(autouse=True)
def enable_db_access_for_all_tests(db):
    """Permite acesso ao banco para todos os testes"""
    pass

@pytest.fixture
def api_client():
    """Cliente para testes de API"""
    from rest_framework.test import APIClient
    return APIClient()

@pytest.fixture
def authenticated_client(api_client, user):
    """Cliente autenticado para testes de API"""
    from rest_framework_simplejwt.tokens import RefreshToken
    refresh = RefreshToken.for_user(user)
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    return api_client

@pytest.fixture
def user():
    """Usuário padrão para testes"""
    from django.contrib.auth.models import User
    return User.objects.create_user(
        username='testuser',
        email='test@example.com',
        password='testpass123'
    )

@pytest.fixture
def admin_user():
    """Usuário administrador para testes"""
    from django.contrib.auth.models import User
    return User.objects.create_superuser(
        username='admin',
        email='admin@example.com',
        password='adminpass123'
    )

@pytest.fixture
def employee():
    """Funcionário padrão para testes"""
    from authentication.models import Employee
    return Employee.objects.create(
        employee_code='EMP001',
        full_name='João Silva',
        cpf='12345678901',
        pis='12345678901',
        email='joao@example.com',
        phone='11999999999',
        hire_date='2023-01-01',
        base_salary=5000.00,
        department='TI',
        position='Desenvolvedor'
    )

@pytest.fixture
def mock_external_apis():
    """Mock para APIs externas"""
    with patch('sistema_rh.integrations.banking_client.BankingClient.validate_account') as mock_bank, \
         patch('sistema_rh.integrations.government_client.GovernmentClient.validate_cpf') as mock_gov:
        mock_bank.return_value = True
        mock_gov.return_value = True
        yield {
            'banking': mock_bank,
            'government': mock_gov
        }

@pytest.fixture
def sample_payroll_data():
    """Dados de exemplo para folha de pagamento"""
    return {
        'base_salary': 5000.00,
        'overtime_hours': 10,
        'overtime_rate': 1.5,
        'benefits': 500.00,
        'deductions': 800.00
    }

@pytest.fixture
def sample_time_records():
    """Registros de ponto de exemplo"""
    from datetime import datetime, time
    return [
        {'timestamp': datetime.combine(datetime.today(), time(8, 0)), 'type': 'entry'},
        {'timestamp': datetime.combine(datetime.today(), time(12, 0)), 'type': 'break_start'},
        {'timestamp': datetime.combine(datetime.today(), time(13, 0)), 'type': 'break_end'},
        {'timestamp': datetime.combine(datetime.today(), time(18, 0)), 'type': 'exit'},
    ]

@pytest.fixture(scope='session')
def celery_config():
    """Configuração do Celery para testes"""
    return {
        'broker_url': 'memory://',
        'result_backend': 'cache+memory://',
        'task_always_eager': True,
        'task_eager_propagates': True,
    }

@pytest.fixture
def redis_mock():
    """Mock do Redis para testes"""
    import fakeredis
    return fakeredis.FakeStrictRedis()

# Configurações para testes de performance
@pytest.fixture
def performance_test_data():
    """Dados para testes de performance"""
    return {
        'employee_count': 1000,
        'time_records_per_employee': 30,
        'payroll_periods': 12
    }

# Markers personalizados
def pytest_configure(config):
    """Configuração personalizada do pytest"""
    config.addinivalue_line("markers", "unit: marca testes unitários")
    config.addinivalue_line("markers", "integration: marca testes de integração")
    config.addinivalue_line("markers", "e2e: marca testes end-to-end")
    config.addinivalue_line("markers", "performance: marca testes de performance")
    config.addinivalue_line("markers", "slow: marca testes lentos")
    config.addinivalue_line("markers", "external: marca testes que precisam de serviços externos")

def pytest_collection_modifyitems(config, items):
    """Modifica itens coletados para adicionar markers automáticos"""
    for item in items:
        # Adiciona marker 'unit' para testes em arquivos test_unit_*
        if 'test_unit_' in item.nodeid:
            item.add_marker(pytest.mark.unit)
        # Adiciona marker 'integration' para testes em arquivos test_integration_*
        elif 'test_integration_' in item.nodeid:
            item.add_marker(pytest.mark.integration)
        # Adiciona marker 'e2e' para testes em arquivos test_e2e_*
        elif 'test_e2e_' in item.nodeid:
            item.add_marker(pytest.mark.e2e)
        # Adiciona marker 'performance' para testes em arquivos test_performance_*
        elif 'test_performance_' in item.nodeid:
            item.add_marker(pytest.mark.performance)