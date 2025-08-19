"""
Testes de integração para operações de banco de dados
"""
import pytest
from django.db import transaction
from django.db.utils import IntegrityError
from datetime import date, datetime, timedelta

from authentication.models import Employee
from folha_pagamento.models import PayrollPeriod, PayrollCalculation
from controle_ponto.models import TimeRecord
from gestao_ferias.models import VacationRequest, VacationPeriod
from admissao.models import HiringProcess
from tests.factories import (
    EmployeeFactory, PayrollPeriodFactory, PayrollCalculationFactory,
    TimeRecordFactory, VacationRequestFactory, VacationPeriodFactory,
    HiringProcessFactory
)


@pytest.mark.integration
class TestEmployeeModel:
    """Testes de integração para modelo Employee"""
    
    @pytest.mark.django_db
    def test_create_employee_with_all_fields(self):
        """Testa criação de funcionário com todos os campos"""
        employee = EmployeeFactory(
            full_name='João Silva',
            cpf='12345678901',
            email='joao@company.com'
        )
        
        assert employee.id is not None
        assert employee.full_name == 'João Silva'
        assert employee.status == 'active'
    
    @pytest.mark.django_db
    def test_employee_cpf_unique_constraint(self):
        """Testa constraint de CPF único"""
        EmployeeFactory(cpf='12345678901')
        
        with pytest.raises(IntegrityError):
            EmployeeFactory(cpf='12345678901')
    
    @pytest.mark.django_db
    def test_employee_pis_unique_constraint(self):
        """Testa constraint de PIS único"""
        EmployeeFactory(pis='12345678901')
        
        with pytest.raises(IntegrityError):
            EmployeeFactory(pis='12345678901')
    
    @pytest.mark.django_db
    def test_employee_soft_delete(self):
        """Testa exclusão lógica de funcionário"""
        employee = EmployeeFactory()
        
        employee.status = 'inactive'
        employee.termination_date = date.today()
        employee.save()
        
        assert employee.status == 'inactive'
        assert employee.termination_date is not None
    
    @pytest.mark.django_db
    def test_employee_cascade_relationships(self):
        """Testa relacionamentos em cascata"""
        employee = EmployeeFactory()
        
        # Cria registros relacionados
        time_record = TimeRecordFactory(employee=employee)
        payroll_calc = PayrollCalculationFactory(employee=employee)
        vacation_request = VacationRequestFactory(employee=employee)
        
        # Verifica se os relacionamentos existem
        assert time_record.employee == employee
        assert payroll_calc.employee == employee
        assert vacation_request.employee == employee


@pytest.mark.integration
class TestPayrollOperations:
    """Testes de integração para operações de folha de pagamento"""
    
    @pytest.mark.django_db
    def test_payroll_period_lifecycle(self):
        """Testa ciclo de vida do período de folha"""
        # Cria período
        period = PayrollPeriodFactory(status='open')
        assert period.status == 'open'
        
        # Adiciona cálculos
        employees = [EmployeeFactory() for _ in range(3)]
        calculations = []
        for employee in employees:
            calc = PayrollCalculationFactory(employee=employee, period=period)
            calculations.append(calc)
        
        # Verifica cálculos
        assert period.payrollcalculation_set.count() == 3
        
        # Fecha período
        period.status = 'closed'
        period.closed_at = datetime.now()
        period.save()
        
        assert period.status == 'closed'
        assert period.closed_at is not None
    
    @pytest.mark.django_db
    def test_payroll_calculation_aggregations(self):
        """Testa agregações de cálculos de folha"""
        period = PayrollPeriodFactory()
        
        # Cria cálculos com valores conhecidos
        PayrollCalculationFactory(
            period=period,
            base_amount=5000.00,
            overtime_amount=500.00,
            deductions=800.00
        )
        PayrollCalculationFactory(
            period=period,
            base_amount=3000.00,
            overtime_amount=200.00,
            deductions=400.00
        )
        
        # Testa agregações
        from django.db.models import Sum
        totals = period.payrollcalculation_set.aggregate(
            total_base=Sum('base_amount'),
            total_overtime=Sum('overtime_amount'),
            total_deductions=Sum('deductions')
        )
        
        assert totals['total_base'] == 8000.00
        assert totals['total_overtime'] == 700.00
        assert totals['total_deductions'] == 1200.00
    
    @pytest.mark.django_db
    def test_payroll_transaction_rollback(self):
        """Testa rollback de transação em erro"""
        period = PayrollPeriodFactory()
        
        try:
            with transaction.atomic():
                # Cria cálculo válido
                PayrollCalculationFactory(period=period)
                
                # Força erro para testar rollback
                raise Exception("Erro simulado")
                
        except Exception:
            pass
        
        # Verifica se não foi salvo devido ao rollback
        assert period.payrollcalculation_set.count() == 0


@pytest.mark.integration
class TestTimeTrackingOperations:
    """Testes de integração para operações de controle de ponto"""
    
    @pytest.mark.django_db
    def test_time_record_sequence_validation(self):
        """Testa validação de sequência de registros"""
        employee = EmployeeFactory()
        today = date.today()
        
        # Sequência válida
        entry = TimeRecordFactory(
            employee=employee,
            timestamp=datetime.combine(today, datetime.min.time().replace(hour=8)),
            record_type='entry'
        )
        
        break_start = TimeRecordFactory(
            employee=employee,
            timestamp=datetime.combine(today, datetime.min.time().replace(hour=12)),
            record_type='break_start'
        )
        
        break_end = TimeRecordFactory(
            employee=employee,
            timestamp=datetime.combine(today, datetime.min.time().replace(hour=13)),
            record_type='break_end'
        )
        
        exit_record = TimeRecordFactory(
            employee=employee,
            timestamp=datetime.combine(today, datetime.min.time().replace(hour=18)),
            record_type='exit'
        )
        
        # Verifica sequência
        records = TimeRecord.objects.filter(
            employee=employee,
            timestamp__date=today
        ).order_by('timestamp')
        
        assert records[0].record_type == 'entry'
        assert records[1].record_type == 'break_start'
        assert records[2].record_type == 'break_end'
        assert records[3].record_type == 'exit'
    
    @pytest.mark.django_db
    def test_time_record_daily_aggregation(self):
        """Testa agregação diária de registros"""
        employee = EmployeeFactory()
        
        # Cria registros para vários dias
        for i in range(5):
            test_date = date.today() - timedelta(days=i)
            TimeRecordFactory(
                employee=employee,
                timestamp=datetime.combine(test_date, datetime.min.time().replace(hour=8)),
                record_type='entry'
            )
            TimeRecordFactory(
                employee=employee,
                timestamp=datetime.combine(test_date, datetime.min.time().replace(hour=18)),
                record_type='exit'
            )
        
        # Testa agregação por dia
        from django.db.models import Count
        daily_counts = TimeRecord.objects.filter(employee=employee).extra(
            select={'day': 'date(timestamp)'}
        ).values('day').annotate(count=Count('id'))
        
        assert len(daily_counts) == 5
        for day_count in daily_counts:
            assert day_count['count'] == 2  # entrada + saída


@pytest.mark.integration
class TestVacationOperations:
    """Testes de integração para operações de férias"""
    
    @pytest.mark.django_db
    def test_vacation_period_calculation(self):
        """Testa cálculo de período de férias"""
        employee = EmployeeFactory(hire_date=date(2023, 1, 1))
        
        # Cria período aquisitivo
        period = VacationPeriodFactory(
            employee=employee,
            start_date=date(2023, 1, 1),
            end_date=date(2023, 12, 31),
            days_earned=30
        )
        
        # Cria solicitação de férias
        request = VacationRequestFactory(
            employee=employee,
            start_date=date(2024, 1, 15),
            end_date=date(2024, 1, 29),
            days_requested=15,
            status='approved'
        )
        
        # Atualiza período com dias usados
        period.days_used = 15
        period.days_remaining = 15
        period.save()
        
        assert period.days_remaining == 15
        assert period.days_used == request.days_requested
    
    @pytest.mark.django_db
    def test_vacation_conflict_detection(self):
        """Testa detecção de conflito de férias"""
        employee = EmployeeFactory()
        
        # Primeira solicitação
        VacationRequestFactory(
            employee=employee,
            start_date=date(2024, 1, 15),
            end_date=date(2024, 1, 29),
            status='approved'
        )
        
        # Segunda solicitação conflitante
        conflicting_request = VacationRequestFactory.build(
            employee=employee,
            start_date=date(2024, 1, 20),  # Sobrepõe com a primeira
            end_date=date(2024, 2, 3)
        )
        
        # Verifica se há conflito
        existing_requests = VacationRequest.objects.filter(
            employee=employee,
            status='approved',
            start_date__lte=conflicting_request.end_date,
            end_date__gte=conflicting_request.start_date
        )
        
        assert existing_requests.exists()


@pytest.mark.integration
class TestHiringOperations:
    """Testes de integração para operações de admissão"""
    
    @pytest.mark.django_db
    def test_hiring_process_workflow(self):
        """Testa fluxo completo de processo de contratação"""
        # Cria processo inicial
        process = HiringProcessFactory(status='in_progress')
        
        # Atualiza documentos
        process.documents_checklist['cpf'] = True
        process.documents_checklist['rg'] = True
        process.save()
        
        # Assina contrato
        process.contract_signed = True
        process.save()
        
        # Completa todos os documentos
        for doc in process.documents_checklist:
            process.documents_checklist[doc] = True
        
        # Finaliza onboarding
        process.onboarding_completed = True
        process.status = 'completed'
        process.save()
        
        assert process.status == 'completed'
        assert process.contract_signed is True
        assert process.onboarding_completed is True
        assert all(process.documents_checklist.values())
    
    @pytest.mark.django_db
    def test_hiring_to_employee_conversion(self):
        """Testa conversão de processo de contratação para funcionário"""
        process = HiringProcessFactory(
            candidate_name='João Silva',
            candidate_cpf='12345678901',
            position='Desenvolvedor',
            department='TI',
            salary_offer=5000.00,
            status='completed'
        )
        
        # Simula criação de funcionário a partir do processo
        employee = EmployeeFactory(
            full_name=process.candidate_name,
            cpf=process.candidate_cpf,
            position=process.position,
            department=process.department,
            base_salary=process.salary_offer
        )
        
        assert employee.full_name == process.candidate_name
        assert employee.cpf == process.candidate_cpf
        assert employee.position == process.position
        assert employee.base_salary == process.salary_offer