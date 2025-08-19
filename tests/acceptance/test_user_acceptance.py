"""
Testes de Aceitação do Usuário (UAT) - Sistema de Gestão de RH
Testes que simulam cenários reais de uso do sistema
"""

import pytest
from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from datetime import datetime, date, timedelta
import json

from authentication.models import UserProfile
from admissao.models import Employee, HiringProcess
from controle_ponto.models import TimeRecord
from folha_pagamento.models import PayrollPeriod, PayrollCalculation
from gestao_ferias.models import VacationRequest
from tests.factories.user_factory import UserFactory


class UserAcceptanceTestBase(TestCase):
    """Classe base para testes de aceitação"""
    
    def setUp(self):
        self.client = Client()
        
        # Criar usuários de teste para diferentes perfis
        self.admin_user = UserFactory(username='admin_test')
        self.admin_profile = UserProfile.objects.create(
            user=self.admin_user,
            role='admin',
            department='TI'
        )
        
        self.hr_user = UserFactory(username='rh_test')
        self.hr_profile = UserProfile.objects.create(
            user=self.hr_user,
            role='rh',
            department='Recursos Humanos'
        )
        
        self.manager_user = UserFactory(username='gestor_test')
        self.manager_profile = UserProfile.objects.create(
            user=self.manager_user,
            role='gestor',
            department='Vendas'
        )
        
        self.employee_user = UserFactory(username='funcionario_test')
        self.employee_profile = UserProfile.objects.create(
            user=self.employee_user,
            role='funcionario',
            department='Vendas'
        )
        
        # Criar funcionário associado
        self.employee = Employee.objects.create(
            user_profile=self.employee_profile,
            employee_code='EMP001',
            full_name='João Silva',
            cpf='12345678901',
            pis='12345678901',
            birth_date=date(1990, 1, 1),
            email='joao@empresa.com',
            phone='11999999999',
            hire_date=date.today() - timedelta(days=365),
            base_salary=5000.00,
            department='Vendas',
            position='Vendedor'
        )


class TestAdmissionWorkflow(UserAcceptanceTestBase):
    """Testes do fluxo completo de admissão"""
    
    def test_complete_hiring_process(self):
        """Teste do processo completo de contratação"""
        # Login como RH
        self.client.force_login(self.hr_user)
        
        # 1. Iniciar processo de contratação
        hiring_data = {
            'candidate_name': 'Maria Santos',
            'position': 'Analista',
            'department': 'Marketing',
            'expected_start_date': (date.today() + timedelta(days=30)).isoformat(),
            'base_salary': 4500.00
        }
        
        response = self.client.post(
            reverse('admissao:create_hiring_process'),
            data=hiring_data
        )
        self.assertEqual(response.status_code, 201)
        
        hiring_process = HiringProcess.objects.get(candidate_name='Maria Santos')
        
        # 2. Completar checklist de documentos
        documents_data = {
            'cpf': '98765432100',
            'rg': '123456789',
            'pis': '98765432100',
            'ctps': '12345/001',
            'titulo_eleitor': '123456789012',
            'certificado_reservista': 'CR123456',
            'comprovante_residencia': True,
            'foto_3x4': True
        }
        
        response = self.client.post(
            reverse('admissao:update_documents', args=[hiring_process.id]),
            data=documents_data
        )
        self.assertEqual(response.status_code, 200)
        
        # 3. Finalizar contratação
        response = self.client.post(
            reverse('admissao:complete_hiring', args=[hiring_process.id])
        )
        self.assertEqual(response.status_code, 200)
        
        # Verificar se funcionário foi criado
        employee = Employee.objects.filter(cpf='98765432100').first()
        self.assertIsNotNone(employee)
        self.assertEqual(employee.full_name, 'Maria Santos')
        
    def test_document_validation_errors(self):
        """Teste de validação de documentos inválidos"""
        self.client.force_login(self.hr_user)
        
        # Tentar criar processo com CPF inválido
        hiring_data = {
            'candidate_name': 'Pedro Oliveira',
            'position': 'Assistente',
            'department': 'Financeiro',
            'cpf': '11111111111',  # CPF inválido
            'base_salary': 3000.00
        }
        
        response = self.client.post(
            reverse('admissao:create_hiring_process'),
            data=hiring_data
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('CPF inválido', response.json()['errors']['cpf'])


class TestTimeTrackingWorkflow(UserAcceptanceTestBase):
    """Testes do fluxo de controle de ponto"""
    
    def test_daily_time_tracking_cycle(self):
        """Teste do ciclo completo de registro de ponto diário"""
        # Login como funcionário
        self.client.force_login(self.employee_user)
        
        today = date.today()
        
        # 1. Registrar entrada
        response = self.client.post(
            reverse('controle_ponto:record_time'),
            data={
                'record_type': 'entrada',
                'timestamp': f'{today} 08:00:00'
            }
        )
        self.assertEqual(response.status_code, 201)
        
        # 2. Registrar saída para almoço
        response = self.client.post(
            reverse('controle_ponto:record_time'),
            data={
                'record_type': 'saida_almoco',
                'timestamp': f'{today} 12:00:00'
            }
        )
        self.assertEqual(response.status_code, 201)
        
        # 3. Registrar volta do almoço
        response = self.client.post(
            reverse('controle_ponto:record_time'),
            data={
                'record_type': 'volta_almoco',
                'timestamp': f'{today} 13:00:00'
            }
        )
        self.assertEqual(response.status_code, 201)
        
        # 4. Registrar saída
        response = self.client.post(
            reverse('controle_ponto:record_time'),
            data={
                'record_type': 'saida',
                'timestamp': f'{today} 18:00:00'
            }
        )
        self.assertEqual(response.status_code, 201)
        
        # Verificar registros criados
        records = TimeRecord.objects.filter(
            employee=self.employee,
            timestamp__date=today
        ).order_by('timestamp')
        
        self.assertEqual(records.count(), 4)
        self.assertEqual(records[0].record_type, 'entrada')
        self.assertEqual(records[3].record_type, 'saida')
        
    def test_overtime_calculation(self):
        """Teste de cálculo de horas extras"""
        self.client.force_login(self.employee_user)
        
        today = date.today()
        
        # Registrar jornada com hora extra
        TimeRecord.objects.create(
            employee=self.employee,
            timestamp=datetime.combine(today, datetime.min.time().replace(hour=8)),
            record_type='entrada'
        )
        
        TimeRecord.objects.create(
            employee=self.employee,
            timestamp=datetime.combine(today, datetime.min.time().replace(hour=20)),  # 20h = hora extra
            record_type='saida'
        )
        
        # Consultar relatório de horas
        response = self.client.get(
            reverse('controle_ponto:daily_report'),
            data={'date': today.isoformat()}
        )
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        
        # Verificar cálculo de horas extras (considerando 1h de almoço)
        self.assertEqual(data['total_hours'], 11.0)  # 12h - 1h almoço
        self.assertEqual(data['overtime_hours'], 3.0)  # 11h - 8h normais


class TestPayrollWorkflow(UserAcceptanceTestBase):
    """Testes do fluxo de folha de pagamento"""
    
    def test_monthly_payroll_processing(self):
        """Teste do processamento mensal da folha"""
        # Login como RH
        self.client.force_login(self.hr_user)
        
        # Criar período de folha
        period = PayrollPeriod.objects.create(
            month=date.today().month,
            year=date.today().year,
            start_date=date.today().replace(day=1),
            end_date=date.today().replace(day=28),
            status='aberto'
        )
        
        # Processar folha
        response = self.client.post(
            reverse('folha_pagamento:process_payroll', args=[period.id])
        )
        self.assertEqual(response.status_code, 200)
        
        # Verificar se cálculo foi criado
        calculation = PayrollCalculation.objects.filter(
            employee=self.employee,
            period=period
        ).first()
        
        self.assertIsNotNone(calculation)
        self.assertGreater(calculation.base_amount, 0)
        
    def test_payslip_generation(self):
        """Teste de geração de contracheque"""
        self.client.force_login(self.hr_user)
        
        # Criar cálculo de folha
        period = PayrollPeriod.objects.create(
            month=date.today().month,
            year=date.today().year,
            start_date=date.today().replace(day=1),
            end_date=date.today().replace(day=28)
        )
        
        calculation = PayrollCalculation.objects.create(
            employee=self.employee,
            period=period,
            base_amount=5000.00,
            overtime_amount=500.00,
            deductions=800.00,
            net_amount=4700.00
        )
        
        # Gerar contracheque
        response = self.client.get(
            reverse('folha_pagamento:generate_payslip', args=[calculation.id])
        )
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')


class TestVacationWorkflow(UserAcceptanceTestBase):
    """Testes do fluxo de gestão de férias"""
    
    def test_vacation_request_approval_flow(self):
        """Teste do fluxo completo de solicitação e aprovação de férias"""
        # 1. Funcionário solicita férias
        self.client.force_login(self.employee_user)
        
        vacation_data = {
            'start_date': (date.today() + timedelta(days=30)).isoformat(),
            'end_date': (date.today() + timedelta(days=59)).isoformat(),
            'days_requested': 30,
            'reason': 'Férias anuais'
        }
        
        response = self.client.post(
            reverse('gestao_ferias:request_vacation'),
            data=vacation_data
        )
        self.assertEqual(response.status_code, 201)
        
        vacation_request = VacationRequest.objects.get(employee=self.employee)
        
        # 2. Gestor aprova férias
        self.client.force_login(self.manager_user)
        
        response = self.client.post(
            reverse('gestao_ferias:approve_vacation', args=[vacation_request.id]),
            data={'approved': True, 'comments': 'Aprovado'}
        )
        self.assertEqual(response.status_code, 200)
        
        # Verificar aprovação
        vacation_request.refresh_from_db()
        self.assertEqual(vacation_request.status, 'aprovado')
        self.assertEqual(vacation_request.approved_by, self.manager_user)


class TestReportsAndDashboard(UserAcceptanceTestBase):
    """Testes de relatórios e dashboard"""
    
    def test_management_dashboard_access(self):
        """Teste de acesso ao dashboard gerencial"""
        # Login como gestor
        self.client.force_login(self.manager_user)
        
        response = self.client.get(reverse('relatorios_gerenciais:dashboard'))
        self.assertEqual(response.status_code, 200)
        
        # Verificar se dados essenciais estão presentes
        self.assertContains(response, 'Indicadores de RH')
        self.assertContains(response, 'Absenteísmo')
        self.assertContains(response, 'Turnover')
        
    def test_report_export_functionality(self):
        """Teste de exportação de relatórios"""
        self.client.force_login(self.hr_user)
        
        # Exportar relatório de funcionários
        response = self.client.get(
            reverse('relatorios_gerenciais:export_employees'),
            data={'format': 'excel'}
        )
        
        self.assertEqual(response.status_code, 200)
        self.assertIn('application/vnd.openxmlformats', response['Content-Type'])


class TestSystemSecurity(UserAcceptanceTestBase):
    """Testes de segurança do sistema"""
    
    def test_unauthorized_access_prevention(self):
        """Teste de prevenção de acesso não autorizado"""
        # Tentar acessar área administrativa sem login
        response = self.client.get(reverse('admin:index'))
        self.assertEqual(response.status_code, 302)  # Redirect para login
        
        # Tentar acessar API sem autenticação
        response = self.client.get(reverse('folha_pagamento:api_payroll_list'))
        self.assertEqual(response.status_code, 401)
        
    def test_role_based_access_control(self):
        """Teste de controle de acesso baseado em perfis"""
        # Funcionário não deve acessar área de RH
        self.client.force_login(self.employee_user)
        
        response = self.client.get(reverse('folha_pagamento:process_payroll_view'))
        self.assertEqual(response.status_code, 403)  # Forbidden
        
        # RH deve ter acesso
        self.client.force_login(self.hr_user)
        
        response = self.client.get(reverse('folha_pagamento:process_payroll_view'))
        self.assertEqual(response.status_code, 200)


class TestSystemPerformance(UserAcceptanceTestBase):
    """Testes de performance do sistema"""
    
    def test_page_load_times(self):
        """Teste de tempo de carregamento das páginas"""
        self.client.force_login(self.hr_user)
        
        import time
        
        # Testar páginas principais
        pages_to_test = [
            reverse('sistema_rh:dashboard'),
            reverse('admissao:hiring_list'),
            reverse('controle_ponto:time_records'),
            reverse('folha_pagamento:payroll_list'),
            reverse('gestao_ferias:vacation_list'),
            reverse('relatorios_gerenciais:dashboard')
        ]
        
        for page_url in pages_to_test:
            start_time = time.time()
            response = self.client.get(page_url)
            end_time = time.time()
            
            load_time = end_time - start_time
            
            self.assertEqual(response.status_code, 200)
            self.assertLess(load_time, 3.0, f"Página {page_url} demorou {load_time:.2f}s para carregar")


class TestDataIntegrity(UserAcceptanceTestBase):
    """Testes de integridade de dados"""
    
    def test_data_consistency_across_modules(self):
        """Teste de consistência de dados entre módulos"""
        # Criar funcionário via admissão
        hiring_process = HiringProcess.objects.create(
            candidate_name='Ana Costa',
            position='Analista',
            department='TI',
            cpf='11122233344',
            pis='11122233344',
            status='concluido'
        )
        
        employee = Employee.objects.create(
            hiring_process=hiring_process,
            employee_code='EMP002',
            full_name='Ana Costa',
            cpf='11122233344',
            pis='11122233344',
            birth_date=date(1985, 5, 15),
            email='ana@empresa.com',
            hire_date=date.today(),
            base_salary=6000.00,
            department='TI',
            position='Analista'
        )
        
        # Verificar se funcionário aparece em todos os módulos
        self.client.force_login(self.hr_user)
        
        # Deve aparecer na lista de funcionários
        response = self.client.get(reverse('admissao:employee_list'))
        self.assertContains(response, 'Ana Costa')
        
        # Deve estar disponível para registro de ponto
        response = self.client.get(reverse('controle_ponto:employee_list'))
        self.assertContains(response, 'Ana Costa')
        
        # Deve estar na folha de pagamento
        response = self.client.get(reverse('folha_pagamento:employee_list'))
        self.assertContains(response, 'Ana Costa')


if __name__ == '__main__':
    pytest.main([__file__])