"""
Testes de integração para endpoints da API
"""
import pytest
from rest_framework import status
from rest_framework.test import APIClient
from django.urls import reverse
from django.contrib.auth.models import User

from tests.factories import (
    UserFactory, EmployeeFactory, PayrollPeriodFactory,
    TimeRecordFactory, VacationRequestFactory, HiringProcessFactory
)


@pytest.mark.integration
class TestAuthenticationAPI:
    """Testes de integração para API de autenticação"""
    
    @pytest.mark.django_db
    def test_login_success(self, api_client):
        """Testa login bem-sucedido"""
        user = UserFactory(username='testuser')
        user.set_password('testpass123')
        user.save()
        
        response = api_client.post('/api/auth/login/', {
            'username': 'testuser',
            'password': 'testpass123'
        })
        
        assert response.status_code == status.HTTP_200_OK
        assert 'access' in response.data
        assert 'refresh' in response.data
    
    @pytest.mark.django_db
    def test_login_invalid_credentials(self, api_client):
        """Testa login com credenciais inválidas"""
        response = api_client.post('/api/auth/login/', {
            'username': 'invalid',
            'password': 'invalid'
        })
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    @pytest.mark.django_db
    def test_refresh_token(self, api_client):
        """Testa renovação de token"""
        user = UserFactory()
        user.set_password('testpass123')
        user.save()
        
        # Primeiro faz login
        login_response = api_client.post('/api/auth/login/', {
            'username': user.username,
            'password': 'testpass123'
        })
        
        refresh_token = login_response.data['refresh']
        
        # Depois renova o token
        response = api_client.post('/api/auth/refresh/', {
            'refresh': refresh_token
        })
        
        assert response.status_code == status.HTTP_200_OK
        assert 'access' in response.data
    
    @pytest.mark.django_db
    def test_protected_endpoint_without_token(self, api_client):
        """Testa acesso a endpoint protegido sem token"""
        response = api_client.get('/api/employees/')
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    @pytest.mark.django_db
    def test_protected_endpoint_with_token(self, authenticated_client):
        """Testa acesso a endpoint protegido com token"""
        EmployeeFactory()
        
        response = authenticated_client.get('/api/employees/')
        
        assert response.status_code == status.HTTP_200_OK


@pytest.mark.integration
class TestEmployeeAPI:
    """Testes de integração para API de funcionários"""
    
    @pytest.mark.django_db
    def test_list_employees(self, authenticated_client):
        """Testa listagem de funcionários"""
        employees = [EmployeeFactory() for _ in range(3)]
        
        response = authenticated_client.get('/api/employees/')
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) == 3
    
    @pytest.mark.django_db
    def test_create_employee(self, authenticated_client):
        """Testa criação de funcionário"""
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
        
        response = authenticated_client.post('/api/employees/', employee_data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['full_name'] == 'João Silva'
    
    @pytest.mark.django_db
    def test_get_employee_detail(self, authenticated_client):
        """Testa detalhes de funcionário"""
        employee = EmployeeFactory()
        
        response = authenticated_client.get(f'/api/employees/{employee.id}/')
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['full_name'] == employee.full_name
    
    @pytest.mark.django_db
    def test_update_employee(self, authenticated_client):
        """Testa atualização de funcionário"""
        employee = EmployeeFactory()
        
        response = authenticated_client.patch(f'/api/employees/{employee.id}/', {
            'position': 'Coordenador'
        })
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['position'] == 'Coordenador'
    
    @pytest.mark.django_db
    def test_delete_employee(self, authenticated_client):
        """Testa exclusão de funcionário"""
        employee = EmployeeFactory()
        
        response = authenticated_client.delete(f'/api/employees/{employee.id}/')
        
        assert response.status_code == status.HTTP_204_NO_CONTENT


@pytest.mark.integration
class TestPayrollAPI:
    """Testes de integração para API de folha de pagamento"""
    
    @pytest.mark.django_db
    def test_list_payroll_periods(self, authenticated_client):
        """Testa listagem de períodos de folha"""
        periods = [PayrollPeriodFactory() for _ in range(2)]
        
        response = authenticated_client.get('/api/payroll/periods/')
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) == 2
    
    @pytest.mark.django_db
    def test_create_payroll_period(self, authenticated_client):
        """Testa criação de período de folha"""
        period_data = {
            'reference_month': 12,
            'reference_year': 2023,
            'start_date': '2023-12-01',
            'end_date': '2023-12-31'
        }
        
        response = authenticated_client.post('/api/payroll/periods/', period_data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['reference_month'] == 12
    
    @pytest.mark.django_db
    def test_calculate_payroll(self, authenticated_client):
        """Testa cálculo de folha"""
        period = PayrollPeriodFactory()
        employees = [EmployeeFactory() for _ in range(2)]
        
        response = authenticated_client.post(f'/api/payroll/periods/{period.id}/calculate/')
        
        assert response.status_code == status.HTTP_200_OK
        assert 'calculations' in response.data
    
    @pytest.mark.django_db
    def test_export_payroll_to_esocial(self, authenticated_client):
        """Testa exportação para eSocial"""
        period = PayrollPeriodFactory(status='closed')
        
        response = authenticated_client.get(f'/api/payroll/periods/{period.id}/export/esocial/')
        
        assert response.status_code == status.HTTP_200_OK
        assert response['Content-Type'] == 'application/xml'


@pytest.mark.integration
class TestTimeTrackingAPI:
    """Testes de integração para API de controle de ponto"""
    
    @pytest.mark.django_db
    def test_record_time(self, authenticated_client):
        """Testa registro de ponto"""
        employee = EmployeeFactory()
        
        response = authenticated_client.post('/api/timetracking/record/', {
            'employee_id': employee.id,
            'record_type': 'entry',
            'location': 'Escritório'
        })
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['record_type'] == 'entry'
    
    @pytest.mark.django_db
    def test_get_time_records(self, authenticated_client):
        """Testa obtenção de registros de ponto"""
        employee = EmployeeFactory()
        records = [TimeRecordFactory(employee=employee) for _ in range(3)]
        
        response = authenticated_client.get(f'/api/timetracking/records/?employee={employee.id}')
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) == 3
    
    @pytest.mark.django_db
    def test_generate_time_report(self, authenticated_client):
        """Testa geração de relatório de ponto"""
        employee = EmployeeFactory()
        
        response = authenticated_client.get(f'/api/timetracking/reports/?employee={employee.id}&start_date=2023-01-01&end_date=2023-01-31')
        
        assert response.status_code == status.HTTP_200_OK
        assert 'total_hours' in response.data


@pytest.mark.integration
class TestVacationAPI:
    """Testes de integração para API de férias"""
    
    @pytest.mark.django_db
    def test_request_vacation(self, authenticated_client):
        """Testa solicitação de férias"""
        employee = EmployeeFactory()
        
        response = authenticated_client.post('/api/vacation/requests/', {
            'employee_id': employee.id,
            'start_date': '2024-01-15',
            'end_date': '2024-01-29',
            'reason': 'Férias anuais'
        })
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['status'] == 'pending'
    
    @pytest.mark.django_db
    def test_approve_vacation(self, authenticated_client):
        """Testa aprovação de férias"""
        request = VacationRequestFactory(status='pending')
        
        response = authenticated_client.post(f'/api/vacation/requests/{request.id}/approve/')
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['status'] == 'approved'
    
    @pytest.mark.django_db
    def test_reject_vacation(self, authenticated_client):
        """Testa rejeição de férias"""
        request = VacationRequestFactory(status='pending')
        
        response = authenticated_client.post(f'/api/vacation/requests/{request.id}/reject/', {
            'reason': 'Período não disponível'
        })
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['status'] == 'rejected'


@pytest.mark.integration
class TestHiringAPI:
    """Testes de integração para API de admissão"""
    
    @pytest.mark.django_db
    def test_create_hiring_process(self, authenticated_client):
        """Testa criação de processo de contratação"""
        process_data = {
            'candidate_name': 'Maria Silva',
            'candidate_email': 'maria@email.com',
            'candidate_phone': '11888888888',
            'candidate_cpf': '98765432100',
            'position': 'Analista',
            'department': 'RH',
            'salary_offer': '4000.00',
            'start_date': '2024-02-01'
        }
        
        response = authenticated_client.post('/api/hiring/processes/', process_data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['candidate_name'] == 'Maria Silva'
    
    @pytest.mark.django_db
    def test_update_document_status(self, authenticated_client):
        """Testa atualização de status de documento"""
        process = HiringProcessFactory()
        
        response = authenticated_client.patch(f'/api/hiring/processes/{process.id}/documents/', {
            'document_type': 'cpf',
            'status': True
        })
        
        assert response.status_code == status.HTTP_200_OK
    
    @pytest.mark.django_db
    def test_complete_onboarding(self, authenticated_client):
        """Testa conclusão de onboarding"""
        process = HiringProcessFactory(
            documents_checklist={doc: True for doc in [
                'cpf', 'rg', 'ctps', 'pis', 'titulo_eleitor',
                'certificado_reservista', 'comprovante_residencia',
                'foto_3x4', 'diploma', 'certidao_nascimento'
            ]},
            contract_signed=True
        )
        
        response = authenticated_client.post(f'/api/hiring/processes/{process.id}/complete/')
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['status'] == 'completed'