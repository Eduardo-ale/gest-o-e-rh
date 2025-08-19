from django.test import TestCase, TransactionTestCase
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.utils import timezone
from decimal import Decimal
from datetime import date, datetime
import json

from .models import (
    PayrollPeriod, PayrollCalculation, PayrollCalculationItem,
    SalaryComponent, Payslip
)
from .services import PayrollService, SalaryCalculator
from authentication.models import Employee, UserProfile


class SalaryCalculatorTestCase(TestCase):
    """Testes para a classe SalaryCalculator"""
    
    def setUp(self):
        self.calculator = SalaryCalculator()
        
        # Cria usuário e funcionário de teste
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.profile, created = UserProfile.objects.get_or_create(
            user=self.user,
            defaults={
                'employee_code': 'EMP001',
                'profile_type': 'colaborador'
            }
        )
        
        self.employee = Employee.objects.create(
            user_profile=self.profile,
            employee_code='EMP001',
            full_name='João Silva',
            cpf='123.456.789-01',
            pis='123.45678.90-1',
            birth_date=date(1990, 1, 1),
            gender='M',
            marital_status='solteiro',
            email='joao@example.com',
            phone='11999999999',
            hire_date=date(2023, 1, 1),
            base_salary=Decimal('3000.00'),
            department='TI',
            position='Desenvolvedor'
        )
    
    def test_calculate_base_salary_full_hours(self):
        """Testa cálculo do salário base com horas completas"""
        result = self.calculator.calculate_base_salary(
            self.employee, 
            Decimal('220.00'), 
            Decimal('220.00')
        )
        self.assertEqual(result, Decimal('3000.00'))
    
    def test_calculate_base_salary_partial_hours(self):
        """Testa cálculo do salário base com horas parciais"""
        result = self.calculator.calculate_base_salary(
            self.employee, 
            Decimal('110.00'), 
            Decimal('220.00')
        )
        self.assertEqual(result, Decimal('1500.00'))
    
    def test_calculate_overtime(self):
        """Testa cálculo de horas extras"""
        result = self.calculator.calculate_overtime(
            self.employee, 
            Decimal('10.00')
        )
        # 3000 / 220 * 10 * 1.5 = 204.55 (arredondado)
        expected = Decimal('204.55')
        self.assertEqual(result, expected)
    
    def test_calculate_inss_first_bracket(self):
        """Testa cálculo do INSS na primeira faixa"""
        result = self.calculator.calculate_inss(Decimal('1000.00'))
        expected = Decimal('75.00')  # 1000 * 7.5%
        self.assertEqual(result, expected)
    
    def test_calculate_inss_multiple_brackets(self):
        """Testa cálculo do INSS em múltiplas faixas"""
        result = self.calculator.calculate_inss(Decimal('3000.00'))
        # Primeira faixa: 1412 * 7.5% = 105.90
        # Segunda faixa: (3000 - 1412) * 9% = 142.92
        # Total: 248.82
        expected = Decimal('248.82')
        self.assertEqual(result, expected)
    
    def test_calculate_irrf_exempt(self):
        """Testa cálculo do IRRF para faixa isenta"""
        result = self.calculator.calculate_irrf(
            Decimal('2000.00'), 
            Decimal('150.00')
        )
        # Base: 2000 - 150 = 1850 (isento)
        self.assertEqual(result, Decimal('0.00'))
    
    def test_calculate_irrf_taxable(self):
        """Testa cálculo do IRRF para faixa tributável"""
        result = self.calculator.calculate_irrf(
            Decimal('3000.00'), 
            Decimal('225.00')
        )
        # Base: 3000 - 225 = 2775
        # IRRF: (2775 * 7.5%) - 158.40 = 49.73
        expected = Decimal('49.73')
        self.assertEqual(result, expected)
    
    def test_calculate_fgts(self):
        """Testa cálculo do FGTS"""
        result = self.calculator.calculate_fgts(Decimal('3000.00'))
        expected = Decimal('240.00')  # 3000 * 8%
        self.assertEqual(result, expected)


class SalaryComponentTestCase(TestCase):
    """Testes para o modelo SalaryComponent"""
    
    def test_create_salary_component(self):
        """Testa criação de componente salarial"""
        component = SalaryComponent.objects.create(
            code='VT',
            name='Vale Transporte',
            type='desconto',
            calculation_type='percentual',
            default_value=Decimal('6.00')
        )
        
        self.assertEqual(component.code, 'VT')
        self.assertEqual(component.type, 'desconto')
        self.assertTrue(component.is_active)
    
    def test_unique_code_constraint(self):
        """Testa restrição de código único"""
        SalaryComponent.objects.create(
            code='VT',
            name='Vale Transporte',
            type='desconto',
            calculation_type='fixo'
        )
        
        with self.assertRaises(Exception):
            SalaryComponent.objects.create(
                code='VT',
                name='Outro Componente',
                type='provento',
                calculation_type='fixo'
            )


class PayrollPeriodTestCase(TestCase):
    """Testes para o modelo PayrollPeriod"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='admin',
            email='admin@example.com',
            password='admin123'
        )
    
    def test_create_payroll_period(self):
        """Testa criação de período de folha"""
        period = PayrollPeriod.objects.create(
            name='Janeiro 2024',
            reference_month=1,
            reference_year=2024,
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 31),
            payment_date=date(2024, 2, 5),
            created_by=self.user
        )
        
        self.assertEqual(period.reference_month, 1)
        self.assertEqual(period.reference_year, 2024)
        self.assertEqual(period.status, 'aberto')
        self.assertFalse(period.is_closed)
    
    def test_unique_month_year_constraint(self):
        """Testa restrição de mês/ano único"""
        PayrollPeriod.objects.create(
            name='Janeiro 2024',
            reference_month=1,
            reference_year=2024,
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 31),
            payment_date=date(2024, 2, 5),
            created_by=self.user
        )
        
        with self.assertRaises(Exception):
            PayrollPeriod.objects.create(
                name='Janeiro 2024 - Duplicado',
                reference_month=1,
                reference_year=2024,
                start_date=date(2024, 1, 1),
                end_date=date(2024, 1, 31),
                payment_date=date(2024, 2, 5),
                created_by=self.user
            )
    
    def test_date_validation(self):
        """Testa validação de datas"""
        period = PayrollPeriod(
            name='Teste',
            reference_month=1,
            reference_year=2024,
            start_date=date(2024, 1, 31),  # Data de início posterior à de fim
            end_date=date(2024, 1, 1),
            payment_date=date(2024, 2, 5),
            created_by=self.user
        )
        
        with self.assertRaises(ValidationError):
            period.clean()


class PayrollServiceTestCase(TransactionTestCase):
    """Testes para o serviço de folha de pagamento"""
    
    def setUp(self):
        # Cria usuário administrador
        self.admin_user = User.objects.create_user(
            username='admin',
            email='admin@example.com',
            password='admin123'
        )
        
        # Cria usuário funcionário
        self.user = User.objects.create_user(
            username='employee',
            email='employee@example.com',
            password='emp123'
        )
        
        self.profile, created = UserProfile.objects.get_or_create(
            user=self.user,
            defaults={
                'employee_code': 'EMP001',
                'profile_type': 'colaborador'
            }
        )
        
        # Cria funcionário
        self.employee = Employee.objects.create(
            user_profile=self.profile,
            employee_code='EMP001',
            full_name='João Silva',
            cpf='123.456.789-01',
            pis='123.45678.90-1',
            birth_date=date(1990, 1, 1),
            gender='M',
            marital_status='solteiro',
            email='joao@example.com',
            phone='11999999999',
            hire_date=date(2023, 1, 1),
            base_salary=Decimal('3000.00'),
            department='TI',
            position='Desenvolvedor'
        )
        
        # Cria período de folha
        self.period = PayrollPeriod.objects.create(
            name='Janeiro 2024',
            reference_month=1,
            reference_year=2024,
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 31),
            payment_date=date(2024, 2, 5),
            created_by=self.admin_user
        )
        
        # Cria componentes salariais básicos
        self.base_component = SalaryComponent.objects.create(
            code='SAL_BASE',
            name='Salário Base',
            type='provento',
            calculation_type='fixo',
            is_mandatory=True,
            order=1
        )
        
        self.vt_component = SalaryComponent.objects.create(
            code='VT',
            name='Vale Transporte',
            type='desconto',
            calculation_type='percentual',
            default_value=Decimal('6.00'),
            order=10
        )
        
        self.service = PayrollService()
    
    def test_calculate_employee_payroll(self):
        """Testa cálculo de folha para um funcionário"""
        calculations = self.service.calculate_payroll(
            period=self.period,
            employee_ids=[str(self.employee.id)],
            user=self.admin_user
        )
        
        self.assertEqual(len(calculations), 1)
        calculation = calculations[0]
        
        self.assertEqual(calculation.employee, self.employee)
        self.assertEqual(calculation.period, self.period)
        self.assertEqual(calculation.status, 'calculado')
        self.assertGreater(calculation.gross_amount, Decimal('0'))
        self.assertGreater(calculation.net_amount, Decimal('0'))
        self.assertGreater(calculation.inss_amount, Decimal('0'))
    
    def test_generate_payslip(self):
        """Testa geração de contracheque"""
        # Primeiro calcula a folha
        calculations = self.service.calculate_payroll(
            period=self.period,
            employee_ids=[str(self.employee.id)],
            user=self.admin_user
        )
        
        calculation = calculations[0]
        
        # Gera contracheque
        payslip = self.service.generate_payslip(calculation, self.admin_user)
        
        self.assertEqual(payslip.calculation, calculation)
        self.assertIsNotNone(payslip.payslip_number)
        self.assertEqual(payslip.generated_by, self.admin_user)
    
    def test_export_to_esocial(self):
        """Testa exportação para eSocial"""
        # Calcula folha
        self.service.calculate_payroll(
            period=self.period,
            user=self.admin_user
        )
        
        # Fecha período
        self.period.status = 'fechado'
        self.period.save()
        
        # Exporta
        export_data = self.service.export_to_esocial(self.period)
        
        self.assertIsInstance(export_data, bytes)
        
        # Verifica se é JSON válido
        data = json.loads(export_data.decode('utf-8'))
        self.assertIn('periodo', data)
        self.assertIn('funcionarios', data)
        self.assertEqual(len(data['funcionarios']), 1)
    
    def test_calculate_closed_period_error(self):
        """Testa erro ao calcular período fechado"""
        self.period.status = 'fechado'
        self.period.save()
        
        with self.assertRaises(ValidationError):
            self.service.calculate_payroll(
                period=self.period,
                user=self.admin_user
            )
    
    def test_generate_payslip_not_calculated_error(self):
        """Testa erro ao gerar contracheque sem cálculo"""
        calculation = PayrollCalculation.objects.create(
            period=self.period,
            employee=self.employee,
            base_salary=self.employee.base_salary,
            status='calculando'
        )
        
        with self.assertRaises(ValidationError):
            self.service.generate_payslip(calculation, self.admin_user)


class PayrollCalculationTestCase(TestCase):
    """Testes para o modelo PayrollCalculation"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.admin_user = User.objects.create_user(
            username='admin',
            email='admin@example.com',
            password='admin123'
        )
        
        self.profile = UserProfile.objects.create(
            user=self.user,
            employee_code='EMP001',
            profile_type='colaborador'
        )
        
        self.employee = Employee.objects.create(
            user_profile=self.profile,
            employee_code='EMP001',
            full_name='João Silva',
            cpf='123.456.789-01',
            pis='123.45678.90-1',
            birth_date=date(1990, 1, 1),
            gender='M',
            marital_status='solteiro',
            email='joao@example.com',
            phone='11999999999',
            hire_date=date(2023, 1, 1),
            base_salary=Decimal('3000.00'),
            department='TI',
            position='Desenvolvedor'
        )
        
        self.period = PayrollPeriod.objects.create(
            name='Janeiro 2024',
            reference_month=1,
            reference_year=2024,
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 31),
            payment_date=date(2024, 2, 5),
            created_by=self.admin_user
        )
    
    def test_create_payroll_calculation(self):
        """Testa criação de cálculo de folha"""
        calculation = PayrollCalculation.objects.create(
            period=self.period,
            employee=self.employee,
            base_salary=self.employee.base_salary,
            worked_hours=Decimal('220.00'),
            gross_amount=Decimal('3000.00'),
            net_amount=Decimal('2500.00'),
            status='calculado'
        )
        
        self.assertEqual(calculation.employee, self.employee)
        self.assertEqual(calculation.period, self.period)
        self.assertTrue(calculation.is_calculated)
    
    def test_unique_period_employee_constraint(self):
        """Testa restrição de período/funcionário único"""
        PayrollCalculation.objects.create(
            period=self.period,
            employee=self.employee,
            base_salary=self.employee.base_salary
        )
        
        with self.assertRaises(Exception):
            PayrollCalculation.objects.create(
                period=self.period,
                employee=self.employee,
                base_salary=self.employee.base_salary
            )


class PayslipTestCase(TestCase):
    """Testes para o modelo Payslip"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.admin_user = User.objects.create_user(
            username='admin',
            email='admin@example.com',
            password='admin123'
        )
        
        self.profile = UserProfile.objects.create(
            user=self.user,
            employee_code='EMP001',
            profile_type='colaborador'
        )
        
        self.employee = Employee.objects.create(
            user_profile=self.profile,
            employee_code='EMP001',
            full_name='João Silva',
            cpf='123.456.789-01',
            pis='123.45678.90-1',
            birth_date=date(1990, 1, 1),
            gender='M',
            marital_status='solteiro',
            email='joao@example.com',
            phone='11999999999',
            hire_date=date(2023, 1, 1),
            base_salary=Decimal('3000.00'),
            department='TI',
            position='Desenvolvedor'
        )
        
        self.period = PayrollPeriod.objects.create(
            name='Janeiro 2024',
            reference_month=1,
            reference_year=2024,
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 31),
            payment_date=date(2024, 2, 5),
            created_by=self.admin_user
        )
        
        self.calculation = PayrollCalculation.objects.create(
            period=self.period,
            employee=self.employee,
            base_salary=self.employee.base_salary,
            status='calculado'
        )
    
    def test_create_payslip(self):
        """Testa criação de contracheque"""
        payslip = Payslip.objects.create(
            calculation=self.calculation,
            generated_by=self.admin_user
        )
        
        self.assertEqual(payslip.calculation, self.calculation)
        self.assertIsNotNone(payslip.payslip_number)
        self.assertEqual(payslip.generated_by, self.admin_user)
        self.assertFalse(payslip.sent_to_employee)
    
    def test_payslip_number_generation(self):
        """Testa geração automática do número do contracheque"""
        payslip = Payslip.objects.create(
            calculation=self.calculation,
            generated_by=self.admin_user
        )
        
        expected_number = f"{self.period.reference_year}{self.period.reference_month:02d}-{self.employee.employee_code}"
        self.assertEqual(payslip.payslip_number, expected_number)
