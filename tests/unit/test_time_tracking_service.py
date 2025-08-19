"""
Testes unitários para o serviço de controle de ponto
"""
import pytest
from datetime import datetime, date, time, timedelta
from unittest.mock import Mock, patch

from controle_ponto.services import TimeTrackingService, TimeValidator
from controle_ponto.models import TimeRecord, WorkSchedule
from tests.factories import EmployeeFactory, TimeRecordFactory, WorkScheduleFactory


@pytest.mark.unit
class TestTimeTrackingService:
    """Testes para TimeTrackingService"""
    
    def setup_method(self):
        """Setup para cada teste"""
        self.time_service = TimeTrackingService()
    
    @pytest.mark.django_db
    def test_record_time_entry(self):
        """Testa registro de entrada"""
        employee = EmployeeFactory()
        timestamp = datetime.now()
        
        record = self.time_service.record_time(
            employee, timestamp, 'entry', location='Escritório'
        )
        
        assert record.employee == employee
        assert record.record_type == 'entry'
        assert record.timestamp == timestamp
        assert record.location == 'Escritório'
    
    @pytest.mark.django_db
    def test_record_time_exit(self):
        """Testa registro de saída"""
        employee = EmployeeFactory()
        # Primeiro registra entrada
        entry_time = datetime.now().replace(hour=8, minute=0)
        self.time_service.record_time(employee, entry_time, 'entry')
        
        # Depois registra saída
        exit_time = datetime.now().replace(hour=18, minute=0)
        record = self.time_service.record_time(employee, exit_time, 'exit')
        
        assert record.record_type == 'exit'
        assert record.timestamp == exit_time
    
    @pytest.mark.django_db
    def test_calculate_worked_hours_full_day(self):
        """Testa cálculo de horas trabalhadas em dia completo"""
        employee = EmployeeFactory()
        test_date = date.today()
        
        # Cria registros de um dia completo
        TimeRecordFactory(
            employee=employee,
            timestamp=datetime.combine(test_date, time(8, 0)),
            record_type='entry'
        )
        TimeRecordFactory(
            employee=employee,
            timestamp=datetime.combine(test_date, time(12, 0)),
            record_type='break_start'
        )
        TimeRecordFactory(
            employee=employee,
            timestamp=datetime.combine(test_date, time(13, 0)),
            record_type='break_end'
        )
        TimeRecordFactory(
            employee=employee,
            timestamp=datetime.combine(test_date, time(18, 0)),
            record_type='exit'
        )
        
        worked_hours = self.time_service.calculate_worked_hours(employee, test_date)
        
        assert worked_hours['total_hours'] == 9.0  # 8h + 1h extra
        assert worked_hours['regular_hours'] == 8.0
        assert worked_hours['overtime_hours'] == 1.0
        assert worked_hours['break_time'] == 1.0
    
    @pytest.mark.django_db
    def test_calculate_worked_hours_partial_day(self):
        """Testa cálculo de horas trabalhadas em meio período"""
        employee = EmployeeFactory()
        test_date = date.today()
        
        # Registros de meio período
        TimeRecordFactory(
            employee=employee,
            timestamp=datetime.combine(test_date, time(8, 0)),
            record_type='entry'
        )
        TimeRecordFactory(
            employee=employee,
            timestamp=datetime.combine(test_date, time(12, 0)),
            record_type='exit'
        )
        
        worked_hours = self.time_service.calculate_worked_hours(employee, test_date)
        
        assert worked_hours['total_hours'] == 4.0
        assert worked_hours['regular_hours'] == 4.0
        assert worked_hours['overtime_hours'] == 0.0
    
    @pytest.mark.django_db
    def test_generate_time_report_by_employee(self):
        """Testa geração de relatório por funcionário"""
        employee = EmployeeFactory()
        start_date = date.today() - timedelta(days=7)
        end_date = date.today()
        
        # Cria alguns registros
        for i in range(5):
            test_date = start_date + timedelta(days=i)
            TimeRecordFactory(
                employee=employee,
                timestamp=datetime.combine(test_date, time(8, 0)),
                record_type='entry'
            )
            TimeRecordFactory(
                employee=employee,
                timestamp=datetime.combine(test_date, time(18, 0)),
                record_type='exit'
            )
        
        report = self.time_service.generate_time_report({
            'employee': employee,
            'start_date': start_date,
            'end_date': end_date
        })
        
        assert report['employee'] == employee
        assert report['total_days'] == 5
        assert report['total_hours'] > 0
    
    @pytest.mark.django_db
    def test_sync_with_device(self):
        """Testa sincronização com dispositivo"""
        device_id = 'DEVICE_001'
        
        with patch('controle_ponto.device_services.DeviceService.get_records') as mock_get:
            mock_get.return_value = [
                {
                    'employee_code': 'EMP001',
                    'timestamp': datetime.now(),
                    'type': 'entry'
                }
            ]
            
            employee = EmployeeFactory(employee_code='EMP001')
            
            records = self.time_service.sync_with_device(device_id)
            
            assert len(records) == 1
            mock_get.assert_called_once_with(device_id)


@pytest.mark.unit
class TestTimeValidator:
    """Testes para TimeValidator"""
    
    def setup_method(self):
        """Setup para cada teste"""
        self.validator = TimeValidator()
    
    @pytest.mark.django_db
    def test_validate_time_record_valid_sequence(self):
        """Testa validação de sequência válida de registros"""
        employee = EmployeeFactory()
        
        # Registro de entrada válido
        entry_record = TimeRecordFactory(
            employee=employee,
            record_type='entry',
            timestamp=datetime.now().replace(hour=8, minute=0)
        )
        
        result = self.validator.validate_time_record(entry_record)
        
        assert result['is_valid'] is True
        assert len(result['errors']) == 0
    
    @pytest.mark.django_db
    def test_validate_time_record_duplicate_entry(self):
        """Testa validação de entrada duplicada"""
        employee = EmployeeFactory()
        timestamp = datetime.now().replace(hour=8, minute=0)
        
        # Primeiro registro
        TimeRecordFactory(
            employee=employee,
            record_type='entry',
            timestamp=timestamp
        )
        
        # Segundo registro duplicado
        duplicate_record = TimeRecordFactory.build(
            employee=employee,
            record_type='entry',
            timestamp=timestamp + timedelta(minutes=1)
        )
        
        result = self.validator.validate_time_record(duplicate_record)
        
        assert result['is_valid'] is False
        assert 'duplicate_entry' in result['errors']
    
    @pytest.mark.django_db
    def test_validate_time_record_exit_without_entry(self):
        """Testa validação de saída sem entrada"""
        employee = EmployeeFactory()
        
        exit_record = TimeRecordFactory.build(
            employee=employee,
            record_type='exit',
            timestamp=datetime.now().replace(hour=18, minute=0)
        )
        
        result = self.validator.validate_time_record(exit_record)
        
        assert result['is_valid'] is False
        assert 'missing_entry' in result['errors']
    
    @pytest.mark.django_db
    def test_check_schedule_compliance_on_time(self):
        """Testa conformidade com horário - pontual"""
        employee = EmployeeFactory()
        WorkScheduleFactory(
            employee=employee,
            day_of_week=0,  # Segunda-feira
            start_time=time(8, 0),
            end_time=time(18, 0)
        )
        
        test_date = date.today()
        # Assume que é segunda-feira
        
        TimeRecordFactory(
            employee=employee,
            timestamp=datetime.combine(test_date, time(8, 0)),
            record_type='entry'
        )
        
        is_compliant = self.validator.check_schedule_compliance(employee, test_date)
        
        assert is_compliant is True
    
    @pytest.mark.django_db
    def test_check_schedule_compliance_late(self):
        """Testa conformidade com horário - atraso"""
        employee = EmployeeFactory()
        WorkScheduleFactory(
            employee=employee,
            day_of_week=0,
            start_time=time(8, 0),
            end_time=time(18, 0)
        )
        
        test_date = date.today()
        
        TimeRecordFactory(
            employee=employee,
            timestamp=datetime.combine(test_date, time(8, 30)),  # 30 min atrasado
            record_type='entry'
        )
        
        is_compliant = self.validator.check_schedule_compliance(employee, test_date)
        
        assert is_compliant is False
    
    @pytest.mark.django_db
    def test_calculate_overtime_hours(self):
        """Testa cálculo de horas extras"""
        employee = EmployeeFactory()
        start_date = date.today() - timedelta(days=7)
        end_date = date.today()
        
        # Cria registros com horas extras
        for i in range(5):
            test_date = start_date + timedelta(days=i)
            TimeRecordFactory(
                employee=employee,
                timestamp=datetime.combine(test_date, time(8, 0)),
                record_type='entry'
            )
            TimeRecordFactory(
                employee=employee,
                timestamp=datetime.combine(test_date, time(19, 0)),  # 1h extra
                record_type='exit'
            )
        
        overtime = self.validator.calculate_overtime(employee, (start_date, end_date))
        
        assert overtime['total_overtime_hours'] == 5.0  # 1h por dia x 5 dias
        assert overtime['overtime_50_percent'] == 5.0
        assert overtime['overtime_100_percent'] == 0.0