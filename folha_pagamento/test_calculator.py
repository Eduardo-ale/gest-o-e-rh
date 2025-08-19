from django.test import TestCase
from django.contrib.auth.models import User
from decimal import Decimal
from datetime import date

from .services import SalaryCalculator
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
        # Primeira faixa: 1412.00 * 7.5% = 105.90
        # Segunda faixa: (2666.68 - 1412.00) * 9% = 112.92
        # Terceira faixa: (3000.00 - 2666.68) * 12% = 40.00
        # Total: 258.82
        expected = Decimal('258.82')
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