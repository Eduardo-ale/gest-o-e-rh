"""
Testes unitários para o serviço de folha de pagamento
"""
import pytest
from decimal import Decimal
from unittest.mock import Mock, patch
from datetime import date, datetime

from folha_pagamento.services import PayrollService, SalaryCalculator
from folha_pagamento.models import PayrollPeriod, PayrollCalculation
from tests.factories import EmployeeFactory, PayrollPeriodFactory, PayrollCalculationFactory


@pytest.mark.unit
class TestSalaryCalculator:
    """Testes para SalaryCalculator"""
    
    def setup_method(self):
        """Setup para cada teste"""
        self.calculator = SalaryCalculator()
    
    @pytest.mark.django_db
    def test_calculate_base_salary_monthly(self):
        """Testa cálculo de salário base mensal"""
        employee = EmployeeFactory(base_salary=Decimal('5000.00'))
        hours_worked = 160.0
        
        base_salary = self.calculator.calculate_base_salary(employee, hours_worked)
        
        assert base_salary == Decimal('5000.00')
    
    @pytest.mark.django_db
    def test_calculate_base_salary_hourly(self):
        """Testa cálculo de salário base por hora"""
        employee = EmployeeFactory(base_salary=Decimal('5000.00'))
        hours_worked = 120.0  # Menos que 160h
        
        base_salary = self.calculator.calculate_base_salary(employee, hours_worked)
        
        expected = Decimal('5000.00') * (Decimal('120.0') / Decimal('160.0'))
        assert base_salary == expected.quantize(Decimal('0.01'))
    
    @pytest.mark.django_db
    def test_calculate_overtime_50_percent(self):
        """Testa cálculo de hora extra 50%"""
        employee = EmployeeFactory(base_salary=Decimal('5000.00'))
        overtime_hours = 10.0
        
        overtime_amount = self.calculator.calculate_overtime(employee, overtime_hours)
        
        hourly_rate = Decimal('5000.00') / Decimal('160.0')
        expected = hourly_rate * Decimal('1.5') * Decimal('10.0')
        assert overtime_amount == expected.quantize(Decimal('0.01'))
    
    @pytest.mark.django_db
    def test_calculate_overtime_100_percent(self):
        """Testa cálculo de hora extra 100% (domingos e feriados)"""
        employee = EmployeeFactory(base_salary=Decimal('5000.00'))
        overtime_hours = 8.0
        
        overtime_amount = self.calculator.calculate_overtime(
            employee, overtime_hours, rate=2.0
        )
        
        hourly_rate = Decimal('5000.00') / Decimal('160.0')
        expected = hourly_rate * Decimal('2.0') * Decimal('8.0')
        assert overtime_amount == expected.quantize(Decimal('0.01'))
    
    @pytest.mark.django_db
    def test_calculate_inss_deduction(self):
        """Testa cálculo de desconto do INSS"""
        employee = EmployeeFactory()
        gross_salary = Decimal('5000.00')
        
        inss = self.calculator.calculate_inss(gross_salary)
        
        # INSS para salário de R$ 5000 (alíquota de 11%)
        expected = Decimal('5000.00') * Decimal('0.11')
        assert inss <= expected  # Pode ser menor devido ao teto
    
    @pytest.mark.django_db
    def test_calculate_irrf_deduction(self):
        """Testa cálculo de desconto do IRRF"""
        employee = EmployeeFactory()
        gross_salary = Decimal('5000.00')
        
        irrf = self.calculator.calculate_irrf(gross_salary)
        
        assert irrf >= Decimal('0.00')
        assert isinstance(irrf, Decimal)
    
    @pytest.mark.django_db
    def test_calculate_fgts(self):
        """Testa cálculo do FGTS"""
        employee = EmployeeFactory()
        gross_salary = Decimal('5000.00')
        
        fgts = self.calculator.calculate_fgts(gross_salary)
        
        expected = gross_salary * Decimal('0.08')
        assert fgts == expected


@pytest.mark.unit
class TestPayrollService:
    """Testes para PayrollService"""
    
    def setup_method(self):
        """Setup para cada teste"""
        self.payroll_service = PayrollService()
    
    @pytest.mark.django_db
    def test_create_payroll_period(self):
        """Testa criação de período de folha"""
        period_data = {
            'reference_month': 12,
            'reference_year': 2023,
            'start_date': date(2023, 12, 1),
            'end_date': date(2023, 12, 31)
        }
        
        period = self.payroll_service.create_payroll_period(period_data)
        
        assert period.reference_month == 12
        assert period.reference_year == 2023
        assert period.status == 'open'
    
    @pytest.mark.django_db
    def test_calculate_payroll_for_period(self):
        """Testa cálculo de folha para um período"""
        period = PayrollPeriodFactory()
        employees = [EmployeeFactory() for _ in range(3)]
        
        with patch('controle_ponto.services.TimeTrackingService.get_worked_hours') as mock_hours:
            mock_hours.return_value = {'regular': 160, 'overtime': 10}
            
            calculations = self.payroll_service.calculate_payroll(period)
            
            assert len(calculations) == 3
            for calc in calculations:
                assert calc.period == period
                assert calc.base_amount > 0
    
    @pytest.mark.django_db
    def test_generate_payslip(self):
        """Testa geração de contracheque"""
        calculation = PayrollCalculationFactory()
        
        with patch('folha_pagamento.pdf_generator.PayslipGenerator.generate') as mock_gen:
            mock_gen.return_value = b'PDF content'
            
            payslip_pdf = self.payroll_service.generate_payslip(calculation)
            
            assert payslip_pdf is not None
            mock_gen.assert_called_once_with(calculation)
    
    @pytest.mark.django_db
    def test_export_to_esocial(self):
        """Testa exportação para eSocial"""
        period = PayrollPeriodFactory()
        calculations = [PayrollCalculationFactory(period=period) for _ in range(2)]
        
        with patch('folha_pagamento.esocial_service.ESocialService.export_payroll') as mock_export:
            mock_export.return_value = b'XML content'
            
            esocial_data = self.payroll_service.export_to_esocial(period)
            
            assert esocial_data is not None
            mock_export.assert_called_once_with(period)
    
    @pytest.mark.django_db
    def test_close_payroll_period(self):
        """Testa fechamento de período de folha"""
        period = PayrollPeriodFactory(status='open')
        
        closed_period = self.payroll_service.close_payroll_period(period)
        
        assert closed_period.status == 'closed'
        assert closed_period.closed_at is not None
    
    @pytest.mark.django_db
    def test_reopen_payroll_period(self):
        """Testa reabertura de período de folha"""
        period = PayrollPeriodFactory(status='closed')
        
        reopened_period = self.payroll_service.reopen_payroll_period(period)
        
        assert reopened_period.status == 'open'
        assert reopened_period.closed_at is None
    
    @pytest.mark.django_db
    def test_validate_payroll_calculations(self):
        """Testa validação de cálculos de folha"""
        period = PayrollPeriodFactory()
        calculations = [PayrollCalculationFactory(period=period) for _ in range(3)]
        
        validation_result = self.payroll_service.validate_payroll_calculations(period)
        
        assert validation_result['is_valid'] is True
        assert validation_result['total_employees'] == 3
        assert validation_result['total_amount'] > 0