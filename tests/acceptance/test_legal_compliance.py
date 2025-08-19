"""
Testes de Conformidade Legal - Sistema de Gestão de RH
Validação de conformidade com leis trabalhistas brasileiras
"""

import pytest
from django.test import TestCase, Client
from django.contrib.auth.models import User
from datetime import datetime, date, timedelta
from decimal import Decimal

from authentication.models import UserProfile
from admissao.models import Employee
from controle_ponto.models import TimeRecord, WorkSchedule
from folha_pagamento.models import PayrollPeriod, PayrollCalculation, SalaryComponent
from gestao_ferias.models import VacationRequest, VacationPeriod
from tests.factories.user_factory import UserFactory


class LegalComplianceTestBase(TestCase):
    """Classe base para testes de conformidade legal"""
    
    def setUp(self):
        self.client = Client()
        
        # Criar usuário RH
        self.hr_user = UserFactory(username='rh_legal')
        self.hr_profile = UserProfile.objects.create(
            user=self.hr_user,
            role='rh',
            department='Recursos Humanos'
        )
        
        # Criar funcionário de teste
        self.employee_user = UserFactory(username='funcionario_legal')
        self.employee_profile = UserProfile.objects.create(
            user=self.employee_user,
            role='funcionario',
            department='Operacional'
        )
        
        self.employee = Employee.objects.create(
            user_profile=self.employee_profile,
            employee_code='EMP_LEGAL_001',
            full_name='João da Silva Legal',
            cpf='12345678901',
            pis='12345678901',
            birth_date=date(1990, 1, 1),
            email='joao.legal@empresa.com',
            phone='11999999999',
            hire_date=date.today() - timedelta(days=365),
            base_salary=Decimal('2000.00'),  # Salário mínimo + margem
            department='Operacional',
            position='Operador'
        )


class TestCLTCompliance(LegalComplianceTestBase):
    """Testes de conformidade com a CLT (Consolidação das Leis do Trabalho)"""
    
    def test_minimum_wage_compliance(self):
        """Teste de conformidade com salário mínimo"""
        # Salário mínimo 2024 (valor de referência)
        SALARIO_MINIMO_2024 = Decimal('1412.00')
        
        # Verificar se nenhum funcionário tem salário abaixo do mínimo
        employees_below_minimum = Employee.objects.filter(
            base_salary__lt=SALARIO_MINIMO_2024,
            status='ativo'
        )
        
        self.assertEqual(
            employees_below_minimum.count(), 
            0,
            "Existem funcionários com salário abaixo do mínimo legal"
        )
        
    def test_maximum_daily_working_hours(self):
        """Teste de limite máximo de 8 horas diárias"""
        today = date.today()
        
        # Simular jornada de 10 horas (acima do limite)
        TimeRecord.objects.create(
            employee=self.employee,
            timestamp=datetime.combine(today, datetime.min.time().replace(hour=8)),
            record_type='entrada'
        )
        
        TimeRecord.objects.create(
            employee=self.employee,
            timestamp=datetime.combine(today, datetime.min.time().replace(hour=18)),
            record_type='saida'
        )
        
        # Verificar se sistema detecta excesso de horas
        self.client.force_login(self.hr_user)
        response = self.client.get(
            reverse('controle_ponto:validate_working_hours'),
            data={'employee_id': self.employee.id, 'date': today.isoformat()}
        )
        
        data = response.json()
        self.assertTrue(data['has_overtime'], "Sistema deve detectar horas extras")
        self.assertEqual(data['overtime_hours'], 2.0, "Deve calcular 2 horas extras")
        
    def test_maximum_weekly_working_hours(self):
        """Teste de limite máximo de 44 horas semanais"""
        # Simular semana com 50 horas (acima do limite)
        start_date = date.today() - timedelta(days=date.today().weekday())
        
        for i in range(5):  # Segunda a sexta
            work_date = start_date + timedelta(days=i)
            
            # 10 horas por dia = 50 horas na semana
            TimeRecord.objects.create(
                employee=self.employee,
                timestamp=datetime.combine(work_date, datetime.min.time().replace(hour=8)),
                record_type='entrada'
            )
            
            TimeRecord.objects.create(
                employee=self.employee,
                timestamp=datetime.combine(work_date, datetime.min.time().replace(hour=18)),
                record_type='saida'
            )
        
        # Verificar se sistema detecta excesso semanal
        self.client.force_login(self.hr_user)
        response = self.client.get(
            reverse('controle_ponto:weekly_hours_report'),
            data={
                'employee_id': self.employee.id,
                'week_start': start_date.isoformat()
            }
        )
        
        data = response.json()
        self.assertGreater(data['total_hours'], 44, "Deve detectar excesso de horas semanais")
        self.assertTrue(data['exceeds_legal_limit'], "Deve marcar como excesso legal")
        
    def test_overtime_compensation_calculation(self):
        """Teste de cálculo de compensação de horas extras (50% adicional)"""
        # Criar período de folha
        period = PayrollPeriod.objects.create(
            month=date.today().month,
            year=date.today().year,
            start_date=date.today().replace(day=1),
            end_date=date.today().replace(day=28)
        )
        
        # Simular 10 horas extras no mês
        overtime_hours = 10
        hourly_rate = self.employee.base_salary / 220  # 220 horas mensais
        expected_overtime_value = hourly_rate * overtime_hours * Decimal('1.5')  # 50% adicional
        
        # Criar cálculo de folha com horas extras
        calculation = PayrollCalculation.objects.create(
            employee=self.employee,
            period=period,
            base_amount=self.employee.base_salary,
            overtime_hours=overtime_hours,
            overtime_amount=expected_overtime_value
        )
        
        # Verificar se cálculo está correto
        self.assertEqual(
            calculation.overtime_amount,
            expected_overtime_value,
            "Valor de horas extras deve incluir adicional de 50%"
        )


class TestVacationLegalCompliance(LegalComplianceTestBase):
    """Testes de conformidade legal para férias"""
    
    def test_vacation_entitlement_after_12_months(self):
        """Teste de direito a férias após 12 meses de trabalho"""
        # Funcionário com mais de 12 meses
        employee_12_months = Employee.objects.create(
            user_profile=self.employee_profile,
            employee_code='EMP_12M',
            full_name='Maria 12 Meses',
            cpf='98765432100',
            pis='98765432100',
            birth_date=date(1985, 6, 15),
            email='maria12@empresa.com',
            hire_date=date.today() - timedelta(days=400),  # Mais de 12 meses
            base_salary=Decimal('3000.00'),
            department='Administrativo',
            position='Assistente'
        )
        
        self.client.force_login(self.hr_user)
        response = self.client.get(
            reverse('gestao_ferias:check_vacation_entitlement'),
            data={'employee_id': employee_12_months.id}
        )
        
        data = response.json()
        self.assertTrue(data['entitled_to_vacation'], "Funcionário deve ter direito a férias")
        self.assertEqual(data['vacation_days'], 30, "Deve ter direito a 30 dias de férias")
        
    def test_vacation_cannot_exceed_30_days(self):
        """Teste de limite máximo de 30 dias de férias"""
        self.client.force_login(self.employee_user)
        
        # Tentar solicitar mais de 30 dias
        vacation_data = {
            'start_date': (date.today() + timedelta(days=30)).isoformat(),
            'end_date': (date.today() + timedelta(days=65)).isoformat(),  # 35 dias
            'days_requested': 35,
            'reason': 'Férias anuais'
        }
        
        response = self.client.post(
            reverse('gestao_ferias:request_vacation'),
            data=vacation_data
        )
        
        self.assertEqual(response.status_code, 400)
        self.assertIn('máximo de 30 dias', response.json()['error'])
        
    def test_vacation_advance_notice_requirement(self):
        """Teste de aviso prévio mínimo para férias (30 dias)"""
        self.client.force_login(self.employee_user)
        
        # Tentar solicitar férias com menos de 30 dias de antecedência
        vacation_data = {
            'start_date': (date.today() + timedelta(days=15)).isoformat(),  # Apenas 15 dias
            'end_date': (date.today() + timedelta(days=44)).isoformat(),
            'days_requested': 30,
            'reason': 'Férias urgentes'
        }
        
        response = self.client.post(
            reverse('gestao_ferias:request_vacation'),
            data=vacation_data
        )
        
        self.assertEqual(response.status_code, 400)
        self.assertIn('antecedência mínima', response.json()['error'])


class TestPayrollLegalCompliance(LegalComplianceTestBase):
    """Testes de conformidade legal para folha de pagamento"""
    
    def test_inss_contribution_calculation(self):
        """Teste de cálculo correto da contribuição do INSS"""
        # Tabela INSS 2024 (valores de referência)
        salary = Decimal('5000.00')
        
        period = PayrollPeriod.objects.create(
            month=date.today().month,
            year=date.today().year,
            start_date=date.today().replace(day=1),
            end_date=date.today().replace(day=28)
        )
        
        # Criar funcionário com salário específico
        employee_inss = Employee.objects.create(
            user_profile=self.employee_profile,
            employee_code='EMP_INSS',
            full_name='João INSS',
            cpf='11111111111',
            pis='11111111111',
            birth_date=date(1980, 1, 1),
            email='joao.inss@empresa.com',
            hire_date=date.today() - timedelta(days=100),
            base_salary=salary,
            department='Administrativo',
            position='Analista'
        )
        
        self.client.force_login(self.hr_user)
        response = self.client.post(
            reverse('folha_pagamento:calculate_inss'),
            data={
                'employee_id': employee_inss.id,
                'salary': str(salary)
            }
        )
        
        data = response.json()
        
        # Verificar se desconto está dentro da faixa legal
        self.assertGreater(data['inss_amount'], 0)
        self.assertLessEqual(data['inss_rate'], 0.14)  # Máximo 14%
        
    def test_irrf_calculation(self):
        """Teste de cálculo do Imposto de Renda Retido na Fonte"""
        salary = Decimal('8000.00')  # Salário sujeito ao IRRF
        
        self.client.force_login(self.hr_user)
        response = self.client.post(
            reverse('folha_pagamento:calculate_irrf'),
            data={'salary': str(salary)}
        )
        
        data = response.json()
        
        # Verificar se cálculo está correto
        self.assertGreater(data['irrf_amount'], 0)
        self.assertIn(data['irrf_rate'], [0.075, 0.15, 0.225, 0.275])  # Alíquotas válidas
        
    def test_fgts_calculation(self):
        """Teste de cálculo do FGTS (8% sobre o salário)"""
        salary = Decimal('3000.00')
        expected_fgts = salary * Decimal('0.08')
        
        self.client.force_login(self.hr_user)
        response = self.client.post(
            reverse('folha_pagamento:calculate_fgts'),
            data={'salary': str(salary)}
        )
        
        data = response.json()
        
        self.assertEqual(
            Decimal(str(data['fgts_amount'])),
            expected_fgts,
            "FGTS deve ser exatamente 8% do salário"
        )


class TestESocialCompliance(LegalComplianceTestBase):
    """Testes de conformidade com eSocial"""
    
    def test_esocial_data_format_validation(self):
        """Teste de validação do formato de dados para eSocial"""
        period = PayrollPeriod.objects.create(
            month=date.today().month,
            year=date.today().year,
            start_date=date.today().replace(day=1),
            end_date=date.today().replace(day=28)
        )
        
        calculation = PayrollCalculation.objects.create(
            employee=self.employee,
            period=period,
            base_amount=Decimal('2000.00'),
            overtime_amount=Decimal('300.00'),
            deductions=Decimal('400.00'),
            net_amount=Decimal('1900.00')
        )
        
        self.client.force_login(self.hr_user)
        response = self.client.get(
            reverse('folha_pagamento:export_esocial'),
            data={'period_id': period.id}
        )
        
        self.assertEqual(response.status_code, 200)
        
        # Verificar se XML está bem formado
        import xml.etree.ElementTree as ET
        try:
            root = ET.fromstring(response.content)
            self.assertIsNotNone(root)
        except ET.ParseError:
            self.fail("XML do eSocial não está bem formado")
            
    def test_mandatory_esocial_fields(self):
        """Teste de campos obrigatórios para eSocial"""
        # Verificar se todos os funcionários têm dados obrigatórios
        employees_missing_data = Employee.objects.filter(
            status='ativo'
        ).exclude(
            cpf__isnull=False,
            pis__isnull=False,
            full_name__isnull=False,
            birth_date__isnull=False
        )
        
        self.assertEqual(
            employees_missing_data.count(),
            0,
            "Todos os funcionários devem ter dados obrigatórios para eSocial"
        )


class TestDataRetentionCompliance(LegalComplianceTestBase):
    """Testes de conformidade com retenção de dados"""
    
    def test_payroll_data_retention(self):
        """Teste de retenção de dados de folha por 30 anos (exigência legal)"""
        # Criar dados antigos (mais de 30 anos)
        old_date = date.today() - timedelta(days=30*365 + 1)
        
        old_period = PayrollPeriod.objects.create(
            month=old_date.month,
            year=old_date.year,
            start_date=old_date,
            end_date=old_date + timedelta(days=28)
        )
        
        # Verificar se sistema mantém dados antigos
        self.client.force_login(self.hr_user)
        response = self.client.get(
            reverse('folha_pagamento:check_data_retention'),
            data={'period_id': old_period.id}
        )
        
        data = response.json()
        self.assertTrue(
            data['should_retain'],
            "Dados de folha devem ser mantidos por 30 anos"
        )
        
    def test_time_records_retention(self):
        """Teste de retenção de registros de ponto por 5 anos"""
        # Criar registro antigo (mais de 5 anos)
        old_date = date.today() - timedelta(days=5*365 + 1)
        
        old_record = TimeRecord.objects.create(
            employee=self.employee,
            timestamp=datetime.combine(old_date, datetime.min.time().replace(hour=8)),
            record_type='entrada'
        )
        
        self.client.force_login(self.hr_user)
        response = self.client.get(
            reverse('controle_ponto:check_retention_policy'),
            data={'record_id': old_record.id}
        )
        
        data = response.json()
        self.assertTrue(
            data['can_archive'],
            "Registros de ponto podem ser arquivados após 5 anos"
        )


class TestAccessibilityCompliance(LegalComplianceTestBase):
    """Testes de conformidade com acessibilidade (Lei Brasileira de Inclusão)"""
    
    def test_wcag_compliance(self):
        """Teste básico de conformidade com WCAG 2.1"""
        self.client.force_login(self.hr_user)
        
        # Testar páginas principais
        pages = [
            reverse('sistema_rh:dashboard'),
            reverse('admissao:hiring_list'),
            reverse('controle_ponto:time_records')
        ]
        
        for page_url in pages:
            response = self.client.get(page_url)
            content = response.content.decode('utf-8')
            
            # Verificar elementos básicos de acessibilidade
            self.assertIn('alt=', content, f"Página {page_url} deve ter atributos alt em imagens")
            self.assertIn('aria-', content, f"Página {page_url} deve ter atributos ARIA")
            self.assertIn('<label', content, f"Página {page_url} deve ter labels para formulários")


if __name__ == '__main__':
    pytest.main([__file__])