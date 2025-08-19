"""
Testes unitários para o serviço de gestão de férias
"""
import pytest
from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import Mock, patch

from gestao_ferias.services import VacationService
from gestao_ferias.calculators import VacationCalculator
from gestao_ferias.models import VacationRequest, VacationPeriod
from tests.factories import EmployeeFactory, VacationRequestFactory, VacationPeriodFactory, UserFactory


@pytest.mark.unit
class TestVacationCalculator:
    """Testes para VacationCalculator"""
    
    def setup_method(self):
        """Setup para cada teste"""
        self.calculator = VacationCalculator()
    
    @pytest.mark.django_db
    def test_calculate_entitlement_full_year(self):
        """Testa cálculo de direito a férias - ano completo"""
        employee = EmployeeFactory(hire_date=date(2023, 1, 1))
        reference_date = date(2024, 1, 1)
        
        entitlement = self.calculator.calculate_entitlement(employee, reference_date)
        
        assert entitlement == 30  # 30 dias para ano completo
    
    @pytest.mark.django_db
    def test_calculate_entitlement_partial_year(self):
        """Testa cálculo de direito a férias - ano parcial"""
        employee = EmployeeFactory(hire_date=date(2023, 7, 1))  # 6 meses
        reference_date = date(2024, 1, 1)
        
        entitlement = self.calculator.calculate_entitlement(employee, reference_date)
        
        assert entitlement == 15  # 15 dias para 6 meses
    
    @pytest.mark.django_db
    def test_calculate_entitlement_less_than_month(self):
        """Testa cálculo de direito a férias - menos de um mês"""
        employee = EmployeeFactory(hire_date=date(2023, 12, 15))
        reference_date = date(2024, 1, 1)
        
        entitlement = self.calculator.calculate_entitlement(employee, reference_date)
        
        assert entitlement == 0  # Menos de um mês não gera direito
    
    @pytest.mark.django_db
    def test_calculate_vacation_pay_full_salary(self):
        """Testa cálculo de pagamento de férias - salário integral"""
        employee = EmployeeFactory(base_salary=Decimal('3000.00'))
        days = 30
        
        vacation_pay = self.calculator.calculate_vacation_pay(employee, days)
        
        # Salário + 1/3 constitucional
        expected = Decimal('3000.00') + (Decimal('3000.00') / 3)
        assert vacation_pay == expected.quantize(Decimal('0.01'))
    
    @pytest.mark.django_db
    def test_calculate_vacation_pay_partial(self):
        """Testa cálculo de pagamento de férias - parcial"""
        employee = EmployeeFactory(base_salary=Decimal('3000.00'))
        days = 15
        
        vacation_pay = self.calculator.calculate_vacation_pay(employee, days)
        
        # Proporcional aos dias + 1/3
        base_amount = (Decimal('3000.00') / 30) * 15
        constitutional_third = base_amount / 3
        expected = base_amount + constitutional_third
        assert vacation_pay == expected.quantize(Decimal('0.01'))
    
    @pytest.mark.django_db
    def test_check_availability_no_conflict(self):
        """Testa verificação de disponibilidade - sem conflito"""
        employee = EmployeeFactory()
        start_date = date.today() + timedelta(days=30)
        days = 15
        
        is_available = self.calculator.check_availability(employee, start_date, days)
        
        assert is_available is True
    
    @pytest.mark.django_db
    def test_check_availability_with_conflict(self):
        """Testa verificação de disponibilidade - com conflito"""
        employee = EmployeeFactory()
        start_date = date.today() + timedelta(days=30)
        
        # Cria férias existentes que conflitam
        VacationRequestFactory(
            employee=employee,
            start_date=start_date,
            end_date=start_date + timedelta(days=10),
            status='approved'
        )
        
        is_available = self.calculator.check_availability(employee, start_date, 15)
        
        assert is_available is False


@pytest.mark.unit
class TestVacationService:
    """Testes para VacationService"""
    
    def setup_method(self):
        """Setup para cada teste"""
        self.vacation_service = VacationService()
    
    @pytest.mark.django_db
    def test_request_vacation_valid(self):
        """Testa solicitação de férias válida"""
        employee = EmployeeFactory()
        VacationPeriodFactory(employee=employee, days_remaining=30)
        
        request_data = {
            'start_date': date.today() + timedelta(days=30),
            'end_date': date.today() + timedelta(days=44),
            'reason': 'Férias anuais'
        }
        
        with patch.object(self.vacation_service.calculator, 'check_availability', return_value=True):
            request = self.vacation_service.request_vacation(employee, request_data)
            
            assert request.employee == employee
            assert request.days_requested == 15
            assert request.status == 'pending'
    
    @pytest.mark.django_db
    def test_request_vacation_insufficient_days(self):
        """Testa solicitação de férias com dias insuficientes"""
        employee = EmployeeFactory()
        VacationPeriodFactory(employee=employee, days_remaining=10)
        
        request_data = {
            'start_date': date.today() + timedelta(days=30),
            'end_date': date.today() + timedelta(days=44),  # 15 dias
            'reason': 'Férias anuais'
        }
        
        with pytest.raises(ValueError, match="Dias insuficientes"):
            self.vacation_service.request_vacation(employee, request_data)
    
    @pytest.mark.django_db
    def test_request_vacation_date_conflict(self):
        """Testa solicitação de férias com conflito de datas"""
        employee = EmployeeFactory()
        VacationPeriodFactory(employee=employee, days_remaining=30)
        
        request_data = {
            'start_date': date.today() + timedelta(days=30),
            'end_date': date.today() + timedelta(days=44),
            'reason': 'Férias anuais'
        }
        
        with patch.object(self.vacation_service.calculator, 'check_availability', return_value=False):
            with pytest.raises(ValueError, match="Conflito de datas"):
                self.vacation_service.request_vacation(employee, request_data)
    
    @pytest.mark.django_db
    def test_approve_vacation_request(self):
        """Testa aprovação de solicitação de férias"""
        request = VacationRequestFactory(status='pending', days_requested=15)
        approver = UserFactory()
        
        approved_request = self.vacation_service.approve_vacation(request, approver)
        
        assert approved_request.status == 'approved'
        assert approved_request.approved_by == approver
        assert approved_request.approved_at is not None
    
    @pytest.mark.django_db
    def test_reject_vacation_request(self):
        """Testa rejeição de solicitação de férias"""
        request = VacationRequestFactory(status='pending')
        approver = UserFactory()
        rejection_reason = "Período não disponível"
        
        rejected_request = self.vacation_service.reject_vacation(
            request, approver, rejection_reason
        )
        
        assert rejected_request.status == 'rejected'
        assert rejected_request.approved_by == approver
        assert rejected_request.rejection_reason == rejection_reason
    
    @pytest.mark.django_db
    def test_generate_vacation_documents(self):
        """Testa geração de documentos de férias"""
        request = VacationRequestFactory(status='approved')
        
        with patch('gestao_ferias.document_generator.VacationDocumentGenerator') as mock_gen:
            mock_gen.return_value.generate_vacation_notice.return_value = b'PDF content'
            mock_gen.return_value.generate_vacation_receipt.return_value = b'PDF content'
            
            documents = self.vacation_service.generate_vacation_documents(request)
            
            assert len(documents) >= 2  # Aviso e recibo
            assert all(doc['content'] for doc in documents)
    
    @pytest.mark.django_db
    def test_calculate_vacation_balance(self):
        """Testa cálculo de saldo de férias"""
        employee = EmployeeFactory()
        period = VacationPeriodFactory(
            employee=employee,
            days_earned=30,
            days_used=10
        )
        
        balance = self.vacation_service.calculate_vacation_balance(employee)
        
        assert balance['days_earned'] == 30
        assert balance['days_used'] == 10
        assert balance['days_remaining'] == 20
    
    @pytest.mark.django_db
    def test_schedule_collective_vacation(self):
        """Testa agendamento de férias coletivas"""
        employees = [EmployeeFactory() for _ in range(3)]
        start_date = date.today() + timedelta(days=60)
        end_date = start_date + timedelta(days=9)  # 10 dias
        
        for employee in employees:
            VacationPeriodFactory(employee=employee, days_remaining=30)
        
        requests = self.vacation_service.schedule_collective_vacation(
            employees, start_date, end_date, "Férias coletivas de fim de ano"
        )
        
        assert len(requests) == 3
        for request in requests:
            assert request.status == 'approved'
            assert request.days_requested == 10