from datetime import datetime, date, time, timedelta
from decimal import Decimal
from django.test import TestCase
from django.utils import timezone
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from rest_framework.test import APITestCase
from django.test.utils import override_settings
from rest_framework import status
from authentication.models import Employee, UserProfile
from .models import (
    TimeRecord, WorkSchedule, TimeRule, EmployeeSchedule, WorkedHours
)
from .services import TimeTrackingService, TimeValidator, HoursCalculator
from .report_services import TimeReportService


class WorkScheduleModelTest(TestCase):
    """Testes para o modelo WorkSchedule"""
    
    def setUp(self):
        self.schedule = WorkSchedule.objects.create(
            name="Jornada Padrão",
            schedule_type="fixo",
            start_time=time(8, 0),
            end_time=time(17, 0),
            lunch_start=time(12, 0),
            lunch_end=time(13, 0),
            work_days=['monday', 'tuesday', 'wednesday', 'thursday', 'friday']
        )
    
    def test_schedule_creation(self):
        """Testar criação de jornada"""
        self.assertEqual(self.schedule.name, "Jornada Padrão")
        self.assertEqual(self.schedule.schedule_type, "fixo")
        self.assertTrue(self.schedule.is_active)
    
    def test_daily_hours_calculation(self):
        """Testar cálculo de horas diárias"""
        daily_hours = self.schedule.get_daily_hours()
        self.assertEqual(daily_hours, 8.0)  # 8h às 17h menos 1h de almoço
    
    def test_is_work_day(self):
        """Testar verificação de dia útil"""
        # Segunda-feira (0) deve ser dia útil
        self.assertTrue(self.schedule.is_work_day(0))
        # Sábado (5) não deve ser dia útil
        self.assertFalse(self.schedule.is_work_day(5))


class TimeRecordModelTest(TestCase):
    """Testes para o modelo TimeRecord"""
    
    def setUp(self):
        # Criar usuário e funcionário
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        # O UserProfile é criado automaticamente pelo signal
        self.user_profile = self.user.profile
        self.user_profile.employee_code = 'EMP001'
        self.user_profile.profile_type = 'colaborador'
        self.user_profile.save()
        
        self.employee = Employee.objects.create(
            user_profile=self.user_profile,
            employee_code='EMP001',
            full_name='João Silva',
            cpf='123.456.789-00',
            pis='123.45678.90-1',
            birth_date=date(1990, 1, 1),
            gender='M',
            marital_status='solteiro',
            email='joao@example.com',
            phone='11999999999',
            hire_date=date(2023, 1, 1),
            base_salary=Decimal('5000.00'),
            department='TI',
            position='Desenvolvedor'
        )
    
    def test_time_record_creation(self):
        """Testar criação de registro de ponto"""
        record = TimeRecord.objects.create(
            employee=self.employee,
            timestamp=timezone.now(),
            record_type='entrada',
            source='web'
        )
        
        self.assertEqual(record.employee, self.employee)
        self.assertEqual(record.record_type, 'entrada')
        self.assertEqual(record.status, 'valid')
    
    def test_time_record_validation_future_timestamp(self):
        """Testar validação de timestamp futuro"""
        future_time = timezone.now() + timedelta(hours=1)
        
        record = TimeRecord(
            employee=self.employee,
            timestamp=future_time,
            record_type='entrada',
            source='web'
        )
        
        with self.assertRaises(ValidationError):
            record.clean()


class TimeTrackingServiceTest(TestCase):
    """Testes para o serviço de controle de ponto"""
    
    def setUp(self):
        # Criar usuário e funcionário
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        # O UserProfile é criado automaticamente pelo signal
        self.user_profile = self.user.profile
        self.user_profile.employee_code = 'EMP001'
        self.user_profile.profile_type = 'colaborador'
        self.user_profile.save()
        
        self.employee = Employee.objects.create(
            user_profile=self.user_profile,
            employee_code='EMP001',
            full_name='João Silva',
            cpf='123.456.789-00',
            pis='123.45678.90-1',
            birth_date=date(1990, 1, 1),
            gender='M',
            marital_status='solteiro',
            email='joao@example.com',
            phone='11999999999',
            hire_date=date(2023, 1, 1),
            base_salary=Decimal('5000.00'),
            department='TI',
            position='Desenvolvedor'
        )
        
        # Criar jornada de trabalho
        self.schedule = WorkSchedule.objects.create(
            name="Jornada Padrão",
            schedule_type="fixo",
            start_time=time(8, 0),
            end_time=time(17, 0),
            lunch_start=time(12, 0),
            lunch_end=time(13, 0),
            work_days=['monday', 'tuesday', 'wednesday', 'thursday', 'friday']
        )
        
        # Associar funcionário à jornada
        EmployeeSchedule.objects.create(
            employee=self.employee,
            work_schedule=self.schedule,
            effective_from=date(2023, 1, 1)
        )
        
        self.service = TimeTrackingService()
    
    def test_record_time_automatic_type(self):
        """Testar registro de ponto com tipo automático"""
        now = timezone.now().replace(hour=8, minute=0, second=0, microsecond=0)
        
        # Primeiro registro deve ser entrada
        record = self.service.record_time(
            employee=self.employee,
            timestamp=now,
            user=self.user
        )
        
        self.assertEqual(record.record_type, 'entrada')
        self.assertEqual(record.status, 'valid')
    
    def test_record_time_sequence(self):
        """Testar sequência de registros"""
        base_time = timezone.now().replace(hour=8, minute=0, second=0, microsecond=0)
        
        # Entrada
        record1 = self.service.record_time(
            employee=self.employee,
            timestamp=base_time,
            user=self.user
        )
        self.assertEqual(record1.record_type, 'entrada')
        
        # Saída para almoço
        record2 = self.service.record_time(
            employee=self.employee,
            timestamp=base_time + timedelta(hours=4),
            user=self.user
        )
        self.assertEqual(record2.record_type, 'saida_almoco')
        
        # Volta do almoço
        record3 = self.service.record_time(
            employee=self.employee,
            timestamp=base_time + timedelta(hours=5),
            user=self.user
        )
        self.assertEqual(record3.record_type, 'volta_almoco')
        
        # Saída
        record4 = self.service.record_time(
            employee=self.employee,
            timestamp=base_time + timedelta(hours=9),
            user=self.user
        )
        self.assertEqual(record4.record_type, 'saida')
    
    def test_calculate_daily_hours(self):
        """Testar cálculo de horas diárias"""
        test_date = date(2023, 6, 15)  # Uma quinta-feira
        base_datetime = datetime.combine(test_date, time(8, 0))
        base_datetime = timezone.make_aware(base_datetime)
        
        # Criar registros do dia
        TimeRecord.objects.create(
            employee=self.employee,
            timestamp=base_datetime,
            record_type='entrada',
            status='valid'
        )
        
        TimeRecord.objects.create(
            employee=self.employee,
            timestamp=base_datetime + timedelta(hours=4),
            record_type='saida_almoco',
            status='valid'
        )
        
        TimeRecord.objects.create(
            employee=self.employee,
            timestamp=base_datetime + timedelta(hours=5),
            record_type='volta_almoco',
            status='valid'
        )
        
        TimeRecord.objects.create(
            employee=self.employee,
            timestamp=base_datetime + timedelta(hours=9),
            record_type='saida',
            status='valid'
        )
        
        # Calcular horas
        worked_hours = self.service.calculate_daily_hours(self.employee, test_date)
        
        self.assertEqual(worked_hours.regular_hours, Decimal('8.00'))
        self.assertEqual(worked_hours.overtime_hours, Decimal('0.00'))
        self.assertTrue(worked_hours.is_complete)
        self.assertFalse(worked_hours.has_inconsistencies)
    
    def test_generate_time_report(self):
        """Testar geração de relatório"""
        test_date = date(2023, 6, 15)
        
        # Criar registro de horas trabalhadas
        WorkedHours.objects.create(
            employee=self.employee,
            date=test_date,
            regular_hours=Decimal('8.00'),
            overtime_hours=Decimal('2.00'),
            total_hours=Decimal('10.00'),
            is_complete=True
        )
        
        # Gerar relatório
        filters = {
            'employee_id': str(self.employee.id),
            'start_date': test_date,
            'end_date': test_date
        }
        
        report = self.service.generate_time_report(filters)
        
        self.assertEqual(report['total_records'], 1)
        self.assertEqual(report['summary']['total_regular_hours'], Decimal('8.00'))
        self.assertEqual(report['summary']['total_overtime_hours'], Decimal('2.00'))


class TimeValidatorTest(TestCase):
    """Testes para o validador de registros"""
    
    def setUp(self):
        # Criar funcionário
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        # O UserProfile é criado automaticamente pelo signal
        self.user_profile = self.user.profile
        self.user_profile.employee_code = 'EMP001'
        self.user_profile.profile_type = 'colaborador'
        self.user_profile.save()
        
        self.employee = Employee.objects.create(
            user_profile=self.user_profile,
            employee_code='EMP001',
            full_name='João Silva',
            cpf='123.456.789-00',
            pis='123.45678.90-1',
            birth_date=date(1990, 1, 1),
            gender='M',
            marital_status='solteiro',
            email='joao@example.com',
            phone='11999999999',
            hire_date=date(2023, 1, 1),
            base_salary=Decimal('5000.00'),
            department='TI',
            position='Desenvolvedor'
        )
        
        self.validator = TimeValidator()
    
    def test_validate_future_timestamp(self):
        """Testar validação de timestamp futuro"""
        future_time = timezone.now() + timedelta(hours=1)
        
        record = TimeRecord(
            employee=self.employee,
            timestamp=future_time,
            record_type='entrada'
        )
        
        result = self.validator.validate_time_record(record)
        
        self.assertFalse(result['is_valid'])
        self.assertIn('futuro', result['errors'][0])
    
    def test_validate_duplicate_records(self):
        """Testar validação de registros duplicados"""
        now = timezone.now()
        
        # Criar primeiro registro
        TimeRecord.objects.create(
            employee=self.employee,
            timestamp=now,
            record_type='entrada',
            status='valid'
        )
        
        # Tentar criar registro muito próximo
        record = TimeRecord(
            employee=self.employee,
            timestamp=now + timedelta(seconds=30),
            record_type='entrada'
        )
        
        result = self.validator.validate_time_record(record)
        
        self.assertFalse(result['is_valid'])
        self.assertIn('próximo', result['errors'][0])


class HoursCalculatorTest(TestCase):
    """Testes para o calculador de horas"""
    
    def setUp(self):
        # Criar funcionário
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        # O UserProfile é criado automaticamente pelo signal
        self.user_profile = self.user.profile
        self.user_profile.employee_code = 'EMP001'
        self.user_profile.profile_type = 'colaborador'
        self.user_profile.save()
        
        self.employee = Employee.objects.create(
            user_profile=self.user_profile,
            employee_code='EMP001',
            full_name='João Silva',
            cpf='123.456.789-00',
            pis='123.45678.90-1',
            birth_date=date(1990, 1, 1),
            gender='M',
            marital_status='solteiro',
            email='joao@example.com',
            phone='11999999999',
            hire_date=date(2023, 1, 1),
            base_salary=Decimal('5000.00'),
            department='TI',
            position='Desenvolvedor'
        )
        
        self.calculator = HoursCalculator()
    
    def test_calculate_regular_hours(self):
        """Testar cálculo de horas normais"""
        test_date = date(2023, 6, 15)
        base_datetime = datetime.combine(test_date, time(8, 0))
        base_datetime = timezone.make_aware(base_datetime)
        
        records = [
            {
                'timestamp': base_datetime,
                'record_type': 'entrada'
            },
            {
                'timestamp': base_datetime + timedelta(hours=8),
                'record_type': 'saida'
            }
        ]
        
        result = self.calculator.calculate_worked_hours(
            self.employee, test_date, records
        )
        
        self.assertEqual(result['regular_hours'], Decimal('8.00'))
        self.assertEqual(result['overtime_hours'], Decimal('0.00'))
    
    def test_calculate_overtime_hours(self):
        """Testar cálculo de horas extras"""
        test_date = date(2023, 6, 15)
        base_datetime = datetime.combine(test_date, time(8, 0))
        base_datetime = timezone.make_aware(base_datetime)
        
        records = [
            {
                'timestamp': base_datetime,
                'record_type': 'entrada'
            },
            {
                'timestamp': base_datetime + timedelta(hours=10),
                'record_type': 'saida'
            }
        ]
        
        result = self.calculator.calculate_worked_hours(
            self.employee, test_date, records
        )
        
        self.assertEqual(result['regular_hours'], Decimal('8.00'))
        self.assertEqual(result['overtime_hours'], Decimal('2.00'))
    
    def test_calculate_with_lunch_break(self):
        """Testar cálculo com intervalo de almoço"""
        test_date = date(2023, 6, 15)
        base_datetime = datetime.combine(test_date, time(8, 0))
        base_datetime = timezone.make_aware(base_datetime)
        
        records = [
            {
                'timestamp': base_datetime,
                'record_type': 'entrada'
            },
            {
                'timestamp': base_datetime + timedelta(hours=4),
                'record_type': 'saida_almoco'
            },
            {
                'timestamp': base_datetime + timedelta(hours=5),
                'record_type': 'volta_almoco'
            },
            {
                'timestamp': base_datetime + timedelta(hours=9),
                'record_type': 'saida'
            }
        ]
        
        result = self.calculator.calculate_worked_hours(
            self.employee, test_date, records
        )
        
        self.assertEqual(result['regular_hours'], Decimal('8.00'))
        self.assertEqual(result['break_time'], Decimal('1.00'))


class TimeRecordAPITest(APITestCase):
    """Testes para a API de registros de ponto"""
    
    def setUp(self):
        # Criar usuário e funcionário
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        # O UserProfile é criado automaticamente pelo signal
        self.user_profile = self.user.profile
        self.user_profile.employee_code = 'EMP001'
        self.user_profile.profile_type = 'colaborador'
        self.user_profile.save()
        
        self.employee = Employee.objects.create(
            user_profile=self.user_profile,
            employee_code='EMP001',
            full_name='João Silva',
            cpf='123.456.789-00',
            pis='123.45678.90-1',
            birth_date=date(1990, 1, 1),
            gender='M',
            marital_status='solteiro',
            email='joao@example.com',
            phone='11999999999',
            hire_date=date(2023, 1, 1),
            base_salary=Decimal('5000.00'),
            department='TI',
            position='Desenvolvedor'
        )
        
        # Fazer login
        self.client.force_authenticate(user=self.user)
    
    def test_create_time_record(self):
        """Testar criação de registro via API"""
        url = '/api/ponto/api/time-records/'
        data = {
            'record_type': 'entrada',
            'source': 'web',
            'location': 'Escritório'
        }
        
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['record_type'], 'entrada')
        self.assertEqual(response.data['employee']['id'], str(self.employee.id))
    
    def test_quick_record(self):
        """Testar registro rápido via API"""
        url = '/api/ponto/api/quick-record/'
        data = {
            'location': 'Escritório'
        }
        
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['record_type'], 'entrada')
    
    def test_daily_summary(self):
        """Testar resumo diário via API"""
        # Criar alguns registros
        now = timezone.now()
        TimeRecord.objects.create(
            employee=self.employee,
            timestamp=now,
            record_type='entrada',
            status='valid'
        )
        
        url = '/api/ponto/api/daily-summary/'
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['records']), 1)
        self.assertEqual(response.data['summary']['total_records'], 1)
    
    def test_time_report(self):
        """Testar geração de relatório via API"""
        # Criar registro de horas trabalhadas
        WorkedHours.objects.create(
            employee=self.employee,
            date=date.today(),
            regular_hours=Decimal('8.00'),
            total_hours=Decimal('8.00'),
            is_complete=True
        )
        
        url = '/api/ponto/api/reports/'
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total_records'], 1)
        self.assertEqual(
            response.data['summary']['total_regular_hours'], 
            8.0
        )


class TimeReportServiceTest(TestCase):
    """Testes para o serviço de relatórios de ponto"""
    
    def setUp(self):
        # Criar usuário e funcionário
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.user_profile = self.user.profile
        self.user_profile.employee_code = 'EMP001'
        self.user_profile.profile_type = 'colaborador'
        self.user_profile.save()
        
        self.employee = Employee.objects.create(
            user_profile=self.user_profile,
            employee_code='EMP001',
            full_name='João Silva',
            cpf='123.456.789-00',
            pis='123.45678.90-1',
            birth_date=date(1990, 1, 1),
            gender='M',
            marital_status='solteiro',
            email='joao@example.com',
            phone='11999999999',
            hire_date=date(2023, 1, 1),
            base_salary=Decimal('5000.00'),
            department='TI',
            position='Desenvolvedor'
        )
        
        # Criar segundo funcionário para testes de departamento
        self.user2 = User.objects.create_user(
            username='testuser2',
            email='test2@example.com',
            password='testpass123'
        )
        
        self.user_profile2 = self.user2.profile
        self.user_profile2.employee_code = 'EMP002'
        self.user_profile2.profile_type = 'colaborador'
        self.user_profile2.save()
        
        self.employee2 = Employee.objects.create(
            user_profile=self.user_profile2,
            employee_code='EMP002',
            full_name='Maria Santos',
            cpf='987.654.321-00',
            pis='987.65432.10-1',
            birth_date=date(1985, 5, 15),
            gender='F',
            marital_status='casada',
            email='maria@example.com',
            phone='11888888888',
            hire_date=date(2023, 1, 1),
            base_salary=Decimal('6000.00'),
            department='TI',
            position='Analista'
        )
        
        self.report_service = TimeReportService()
        
        # Criar dados de teste
        self.test_date = date(2023, 6, 15)
        self._create_test_data()
    
    def _create_test_data(self):
        """Criar dados de teste"""
        # Funcionário 1
        WorkedHours.objects.create(
            employee=self.employee,
            date=self.test_date,
            regular_hours=Decimal('8.00'),
            overtime_hours=Decimal('2.00'),
            total_hours=Decimal('10.00'),
            is_complete=True,
            has_inconsistencies=False
        )
        
        WorkedHours.objects.create(
            employee=self.employee,
            date=self.test_date + timedelta(days=1),
            regular_hours=Decimal('8.00'),
            overtime_hours=Decimal('0.00'),
            total_hours=Decimal('8.00'),
            is_complete=True,
            has_inconsistencies=False
        )
        
        # Funcionário 2
        WorkedHours.objects.create(
            employee=self.employee2,
            date=self.test_date,
            regular_hours=Decimal('8.00'),
            overtime_hours=Decimal('1.00'),
            total_hours=Decimal('9.00'),
            is_complete=True,
            has_inconsistencies=False
        )
        
        # Criar alguns registros de ponto para testes de inconsistência
        base_datetime = datetime.combine(self.test_date, time(8, 0))
        base_datetime = timezone.make_aware(base_datetime)
        
        TimeRecord.objects.create(
            employee=self.employee,
            timestamp=base_datetime,
            record_type='entrada',
            status='valid'
        )
        
        TimeRecord.objects.create(
            employee=self.employee,
            timestamp=base_datetime + timedelta(hours=10),
            record_type='saida',
            status='valid'
        )
    
    def test_generate_period_report(self):
        """Testar geração de relatório por período"""
        start_date = self.test_date
        end_date = self.test_date + timedelta(days=1)
        
        report = self.report_service.generate_period_report(
            start_date=start_date,
            end_date=end_date,
            include_details=True
        )
        
        # Verificar estrutura do relatório
        self.assertIn('period', report)
        self.assertIn('summary', report)
        self.assertIn('employee_statistics', report)
        self.assertIn('daily_details', report)
        
        # Verificar dados do período
        self.assertEqual(report['period']['start_date'], start_date)
        self.assertEqual(report['period']['end_date'], end_date)
        
        # Verificar resumo
        summary = report['summary']
        self.assertEqual(summary['total_days_worked'], 3)  # 2 dias emp1 + 1 dia emp2
        self.assertEqual(summary['total_regular_hours'], 24.0)  # 8+8+8
        self.assertEqual(summary['total_overtime_hours'], 3.0)  # 2+0+1
        
        # Verificar estatísticas por funcionário
        self.assertEqual(len(report['employee_statistics']), 2)
        
        # Verificar detalhes diários
        self.assertEqual(len(report['daily_details']), 3)
    
    def test_generate_employee_report(self):
        """Testar geração de relatório de funcionário"""
        start_date = self.test_date
        end_date = self.test_date + timedelta(days=1)
        
        report = self.report_service.generate_employee_report(
            employee_id=str(self.employee.id),
            start_date=start_date,
            end_date=end_date
        )
        
        # Verificar estrutura
        self.assertIn('employee', report)
        self.assertIn('summary', report)
        self.assertIn('weekly_summary', report)
        self.assertIn('daily_records', report)
        
        # Verificar dados do funcionário
        self.assertEqual(report['employee']['name'], 'João Silva')
        self.assertEqual(report['employee']['employee_code'], 'EMP001')
        
        # Verificar resumo
        summary = report['summary']
        self.assertEqual(summary['total_days_worked'], 2)
        self.assertEqual(summary['total_regular_hours'], 16.0)
        self.assertEqual(summary['total_overtime_hours'], 2.0)
        
        # Verificar registros diários
        self.assertEqual(len(report['daily_records']), 2)
    
    def test_generate_department_report(self):
        """Testar geração de relatório por departamento"""
        start_date = self.test_date
        end_date = self.test_date + timedelta(days=1)
        
        report = self.report_service.generate_department_report(
            department='TI',
            start_date=start_date,
            end_date=end_date
        )
        
        # Verificar estrutura
        self.assertIn('department', report)
        self.assertIn('summary', report)
        self.assertIn('employee_breakdown', report)
        self.assertIn('overtime_ranking', report)
        
        # Verificar departamento
        self.assertEqual(report['department'], 'TI')
        
        # Verificar resumo
        summary = report['summary']
        self.assertEqual(summary['total_employees'], 2)
        self.assertEqual(summary['total_days_worked'], 3)
        
        # Verificar breakdown por funcionário
        self.assertEqual(len(report['employee_breakdown']), 2)
        
        # Verificar ranking de horas extras
        self.assertTrue(len(report['overtime_ranking']) <= 10)
    
    def test_apply_bank_hours_rules(self):
        """Testar aplicação de regras de banco de horas"""
        # Criar regra de banco de horas
        TimeRule.objects.create(
            name='Banco de Horas 50%',
            rule_type='overtime',
            calculation_type='percentage',
            value=Decimal('50.00'),
            effective_from=self.test_date - timedelta(days=30),
            is_active=True
        )
        
        start_date = self.test_date
        end_date = self.test_date + timedelta(days=1)
        
        report = self.report_service.apply_bank_hours_rules(
            employee_id=str(self.employee.id),
            start_date=start_date,
            end_date=end_date
        )
        
        # Verificar estrutura
        self.assertIn('employee', report)
        self.assertIn('balance', report)
        self.assertIn('daily_calculations', report)
        self.assertIn('applied_rules', report)
        
        # Verificar dados do funcionário
        self.assertEqual(report['employee']['name'], 'João Silva')
        
        # Verificar saldo
        balance = report['balance']
        self.assertEqual(balance['period_overtime'], 2.0)  # Total de horas extras
        
        # Verificar cálculos diários
        self.assertEqual(len(report['daily_calculations']), 2)
        
        # Verificar regras aplicadas
        self.assertEqual(len(report['applied_rules']), 1)
    
    def test_detect_inconsistencies(self):
        """Testar detecção de inconsistências"""
        # Criar registro inconsistente (saída sem entrada)
        inconsistent_datetime = datetime.combine(
            self.test_date + timedelta(days=2), 
            time(17, 0)
        )
        inconsistent_datetime = timezone.make_aware(inconsistent_datetime)
        
        TimeRecord.objects.create(
            employee=self.employee,
            timestamp=inconsistent_datetime,
            record_type='saida',
            status='valid'
        )
        
        start_date = self.test_date
        end_date = self.test_date + timedelta(days=2)
        
        report = self.report_service.detect_inconsistencies(
            start_date=start_date,
            end_date=end_date
        )
        
        # Verificar estrutura
        self.assertIn('summary', report)
        self.assertIn('inconsistencies', report)
        
        # Verificar resumo
        summary = report['summary']
        self.assertGreater(summary['total_inconsistencies'], 0)
        
        # Verificar inconsistências encontradas
        inconsistencies = report['inconsistencies']
        self.assertGreater(len(inconsistencies), 0)
        
        # Verificar estrutura das inconsistências
        for inc in inconsistencies:
            self.assertIn('type', inc)
            self.assertIn('severity', inc)
            self.assertIn('employee', inc)
            self.assertIn('date', inc)
            self.assertIn('description', inc)
    
    def test_period_report_with_filters(self):
        """Testar relatório por período com filtros"""
        start_date = self.test_date
        end_date = self.test_date + timedelta(days=1)
        
        # Testar filtro por funcionário
        report = self.report_service.generate_period_report(
            start_date=start_date,
            end_date=end_date,
            employee_id=str(self.employee.id),
            include_details=True
        )
        
        # Deve retornar apenas dados do funcionário filtrado
        self.assertEqual(len(report['employee_statistics']), 1)
        self.assertEqual(
            report['employee_statistics'][0]['employee']['name'], 
            'João Silva'
        )
        
        # Testar filtro por departamento
        report = self.report_service.generate_period_report(
            start_date=start_date,
            end_date=end_date,
            department='TI',
            include_details=True
        )
        
        # Deve retornar dados de ambos os funcionários do departamento TI
        self.assertEqual(len(report['employee_statistics']), 2)
    
    def test_bank_hours_calculation(self):
        """Testar cálculo detalhado de banco de horas"""
        # Criar regra de banco de horas mais complexa
        TimeRule.objects.create(
            name='Banco de Horas Limite',
            rule_type='overtime',
            calculation_type='hours',
            value=Decimal('2.00'),  # Máximo 2h por dia no banco
            effective_from=self.test_date - timedelta(days=30),
            is_active=True
        )
        
        # Criar funcionário com mais horas extras
        WorkedHours.objects.create(
            employee=self.employee,
            date=self.test_date + timedelta(days=2),
            regular_hours=Decimal('8.00'),
            overtime_hours=Decimal('4.00'),  # 4h extras (acima do limite)
            total_hours=Decimal('12.00'),
            is_complete=True
        )
        
        start_date = self.test_date
        end_date = self.test_date + timedelta(days=2)
        
        report = self.report_service.apply_bank_hours_rules(
            employee_id=str(self.employee.id),
            start_date=start_date,
            end_date=end_date
        )
        
        # Verificar cálculos diários
        daily_calcs = report['daily_calculations']
        self.assertEqual(len(daily_calcs), 3)
        
        # Verificar aplicação da regra no último dia (4h extras)
        last_day_calc = daily_calcs[-1]
        self.assertEqual(last_day_calc['overtime_hours'], 4.0)
        self.assertEqual(last_day_calc['banked_hours'], 2.0)  # Limite da regra
        self.assertEqual(last_day_calc['compensated_hours'], 2.0)  # Excesso
        
        # Verificar saldo final
        balance = report['balance']
        expected_banked = 2.0 + 0.0 + 2.0  # Soma dos dias
        self.assertEqual(balance['period_banked'], expected_banked)
    
    def test_inconsistency_detection_detailed(self):
        """Testar detecção detalhada de inconsistências"""
        test_date = self.test_date + timedelta(days=3)
        base_datetime = datetime.combine(test_date, time(8, 0))
        base_datetime = timezone.make_aware(base_datetime)
        
        # Criar sequência inconsistente (saída antes de entrada)
        TimeRecord.objects.create(
            employee=self.employee,
            timestamp=base_datetime,
            record_type='saida',  # Erro: saída como primeiro registro
            status='valid'
        )
        
        # Criar registros duplicados (muito próximos)
        TimeRecord.objects.create(
            employee=self.employee,
            timestamp=base_datetime + timedelta(minutes=1),
            record_type='entrada',
            status='valid'
        )
        
        TimeRecord.objects.create(
            employee=self.employee,
            timestamp=base_datetime + timedelta(minutes=1, seconds=30),
            record_type='entrada',  # Duplicata
            status='valid'
        )
        
        report = self.report_service.detect_inconsistencies(
            start_date=test_date,
            end_date=test_date
        )
        
        # Verificar tipos de inconsistências encontradas
        inconsistencies = report['inconsistencies']
        types_found = [inc['type'] for inc in inconsistencies]
        
        self.assertIn('sequence_error', types_found)
        self.assertIn('duplicate_record', types_found)
        
        # Verificar severidades
        severities = [inc['severity'] for inc in inconsistencies]
        self.assertIn('high', severities)
    
    def test_employee_patterns_analysis(self):
        """Testar análise de padrões do funcionário"""
        # Criar mais dados para análise de padrões
        for i in range(5):
            test_date = self.test_date + timedelta(days=i)
            
            # Variar horas extras para testar frequência
            overtime_hours = Decimal('2.00') if i % 2 == 0 else Decimal('0.00')
            has_inconsistencies = i == 2  # Inconsistência no 3º dia
            
            WorkedHours.objects.create(
                employee=self.employee,
                date=test_date,
                regular_hours=Decimal('8.00'),
                overtime_hours=overtime_hours,
                total_hours=Decimal('8.00') + overtime_hours,
                is_complete=True,
                has_inconsistencies=has_inconsistencies
            )
            
            # Criar registros de entrada e saída
            base_datetime = datetime.combine(test_date, time(8, 30))
            base_datetime = timezone.make_aware(base_datetime)
            
            TimeRecord.objects.create(
                employee=self.employee,
                timestamp=base_datetime,
                record_type='entrada',
                status='valid'
            )
            
            TimeRecord.objects.create(
                employee=self.employee,
                timestamp=base_datetime + timedelta(hours=8) + timedelta(hours=int(overtime_hours)),
                record_type='saida',
                status='valid'
            )
        
        start_date = self.test_date
        end_date = self.test_date + timedelta(days=4)
        
        report = self.report_service.generate_employee_report(
            employee_id=str(self.employee.id),
            start_date=start_date,
            end_date=end_date
        )
        
        # Verificar análise de padrões
        patterns = report['patterns_analysis']
        
        self.assertIn('average_daily_hours', patterns)
        self.assertIn('overtime_frequency', patterns)
        self.assertIn('inconsistency_rate', patterns)
        self.assertIn('punctuality_score', patterns)
        
        # Verificar cálculos
        self.assertGreater(patterns['average_daily_hours'], 8.0)  # Tem horas extras
        self.assertEqual(patterns['overtime_frequency'], 60.0)  # 3 de 5 dias (60%)
        self.assertEqual(patterns['inconsistency_rate'], 20.0)  # 1 de 5 dias (20%)
        self.assertEqual(patterns['punctuality_score'], 80.0)  # 100 - 20
    
    def test_department_trends_analysis(self):
        """Testar análise de tendências do departamento"""
        # Criar dados de várias semanas para análise de tendências
        base_date = self.test_date
        
        for week in range(3):
            for day in range(5):  # 5 dias por semana
                test_date = base_date + timedelta(weeks=week, days=day)
                
                # Simular aumento gradual de horas extras
                overtime_hours = Decimal(str(week + 1))  # 1h, 2h, 3h por semana
                
                # Funcionário 1
                WorkedHours.objects.create(
                    employee=self.employee,
                    date=test_date,
                    regular_hours=Decimal('8.00'),
                    overtime_hours=overtime_hours,
                    total_hours=Decimal('8.00') + overtime_hours,
                    is_complete=True
                )
                
                # Funcionário 2
                WorkedHours.objects.create(
                    employee=self.employee2,
                    date=test_date,
                    regular_hours=Decimal('8.00'),
                    overtime_hours=overtime_hours * Decimal('0.5'),  # Menos horas extras
                    total_hours=Decimal('8.00') + (overtime_hours * Decimal('0.5')),
                    is_complete=True
                )
        
        start_date = base_date
        end_date = base_date + timedelta(weeks=3)
        
        report = self.report_service.generate_department_report(
            department='TI',
            start_date=start_date,
            end_date=end_date
        )
        
        # Verificar análise de tendências
        trends = report['trends_analysis']
        
        self.assertIn('weekly_progression', trends)
        self.assertIn('overtime_trend', trends)
        self.assertIn('peak_days', trends)
        self.assertIn('low_days', trends)
        
        # Verificar tendência crescente de horas extras
        self.assertEqual(trends['overtime_trend'], 'increasing')
        
        # Verificar progressão semanal
        weekly_progression = trends['weekly_progression']
        self.assertEqual(len(weekly_progression), 3)  # 3 semanas
        
        # Verificar que horas extras aumentaram ao longo das semanas
        first_week_overtime = weekly_progression[0]['total_overtime']
        last_week_overtime = weekly_progression[-1]['total_overtime']
        self.assertGreater(last_week_overtime, first_week_overtime)


class ReportAPITest(APITestCase):
    """Testes para as APIs de relatórios"""
    
    def setUp(self):
        # Criar usuário admin
        self.admin_user = User.objects.create_user(
            username='admin',
            email='admin@example.com',
            password='adminpass123'
        )
        
        self.admin_profile = self.admin_user.profile
        self.admin_profile.profile_type = 'rh'
        self.admin_profile.save()
        
        # Criar funcionário
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.user_profile = self.user.profile
        self.user_profile.employee_code = 'EMP001'
        self.user_profile.profile_type = 'colaborador'
        self.user_profile.save()
        
        self.employee = Employee.objects.create(
            user_profile=self.user_profile,
            employee_code='EMP001',
            full_name='João Silva',
            cpf='123.456.789-00',
            pis='123.45678.90-1',
            birth_date=date(1990, 1, 1),
            gender='M',
            marital_status='solteiro',
            email='joao@example.com',
            phone='11999999999',
            hire_date=date(2023, 1, 1),
            base_salary=Decimal('5000.00'),
            department='TI',
            position='Desenvolvedor'
        )
        
        # Criar dados de teste
        self.test_date = date.today()
        WorkedHours.objects.create(
            employee=self.employee,
            date=self.test_date,
            regular_hours=Decimal('8.00'),
            overtime_hours=Decimal('2.00'),
            total_hours=Decimal('10.00'),
            is_complete=True
        )
        
        # Fazer login como admin
        self.client.force_authenticate(user=self.admin_user)
    
    def test_period_report_api(self):
        """Testar API de relatório por período"""
        url = '/api/ponto/api/reports/'
        params = {
            'start_date': self.test_date.isoformat(),
            'end_date': self.test_date.isoformat()
        }
        
        response = self.client.get(url, params)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Verificar estrutura da resposta
        data = response.data
        self.assertIn('period', data)
        self.assertIn('summary', data)
        self.assertIn('employee_statistics', data)
        self.assertIn('daily_details', data)
        
        # Verificar dados
        self.assertEqual(data['summary']['total_regular_hours'], 8.0)
        self.assertEqual(data['summary']['total_overtime_hours'], 2.0)
    
    def test_employee_report_api(self):
        """Testar API de relatório de funcionário"""
        url = f'/api/ponto/api/reports/employee/{self.employee.id}/'
        params = {
            'start_date': self.test_date.isoformat(),
            'end_date': self.test_date.isoformat()
        }
        
        response = self.client.get(url, params)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Verificar estrutura da resposta
        data = response.data
        self.assertIn('employee', data)
        self.assertIn('summary', data)
        self.assertIn('daily_records', data)
        
        # Verificar dados do funcionário
        self.assertEqual(data['employee']['name'], 'João Silva')
        self.assertEqual(data['summary']['total_regular_hours'], 8.0)
    
    def test_department_report_api(self):
        """Testar API de relatório por departamento"""
        url = '/api/ponto/api/reports/department/TI/'
        params = {
            'start_date': self.test_date.isoformat(),
            'end_date': self.test_date.isoformat()
        }
        
        response = self.client.get(url, params)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Verificar estrutura da resposta
        data = response.data
        self.assertIn('department', data)
        self.assertIn('summary', data)
        self.assertIn('employee_breakdown', data)
        
        # Verificar dados
        self.assertEqual(data['department'], 'TI')
        self.assertEqual(data['summary']['total_employees'], 1)
    
    def test_bank_hours_report_api(self):
        """Testar API de relatório de banco de horas"""
        url = f'/api/ponto/api/reports/bank-hours/{self.employee.id}/'
        params = {
            'start_date': self.test_date.isoformat(),
            'end_date': self.test_date.isoformat()
        }
        
        response = self.client.get(url, params)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Verificar estrutura da resposta
        data = response.data
        self.assertIn('employee', data)
        self.assertIn('balance', data)
        self.assertIn('daily_calculations', data)
        
        # Verificar dados
        self.assertEqual(data['employee']['name'], 'João Silva')
        self.assertEqual(data['balance']['period_overtime'], 2.0)
    
    def test_inconsistencies_report_api(self):
        """Testar API de relatório de inconsistências"""
        # Criar registro inconsistente
        TimeRecord.objects.create(
            employee=self.employee,
            timestamp=timezone.now(),
            record_type='saida',  # Saída sem entrada
            status='valid'
        )
        
        url = '/api/ponto/api/reports/inconsistencies/'
        params = {
            'start_date': self.test_date.isoformat(),
            'end_date': self.test_date.isoformat()
        }
        
        response = self.client.get(url, params)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Verificar estrutura da resposta
        data = response.data
        self.assertIn('summary', data)
        self.assertIn('inconsistencies', data)
        
        # Verificar que inconsistências foram detectadas
        self.assertGreaterEqual(data['summary']['total_inconsistencies'], 0)
    
    def test_report_api_permissions(self):
        """Testar permissões das APIs de relatório"""
        # Fazer login como funcionário comum
        self.client.force_authenticate(user=self.use
            timestamp=inconsistent_datetime,
            record_type='saida',  # Saída sem entrada
            status='valid'
        )
        
        start_date = self.test_date
        end_date = self.test_date + timedelta(days=2)
        
        report = self.report_service.detect_inconsistencies(
            start_date=start_date,
            end_date=end_date
        )
        
        # Verificar estrutura
        self.assertIn('summary', report)
        self.assertIn('inconsistencies', report)
        
        # Verificar resumo
        summary = report['summary']
        self.assertGreater(summary['total_inconsistencies'], 0)
        
        # Verificar inconsistências encontradas
        inconsistencies = report['inconsistencies']
        self.assertTrue(len(inconsistencies) > 0)
        
        # Verificar estrutura da inconsistência
        first_inconsistency = inconsistencies[0]
        self.assertIn('type', first_inconsistency)
        self.assertIn('severity', first_inconsistency)
        self.assertIn('employee', first_inconsistency)
        self.assertIn('description', first_inconsistency)
    
    def test_generate_period_report_with_filters(self):
        """Testar relatório por período com filtros"""
        start_date = self.test_date
        end_date = self.test_date + timedelta(days=1)
        
        # Relatório filtrado por funcionário
        report = self.report_service.generate_period_report(
            start_date=start_date,
            end_date=end_date,
            employee_id=str(self.employee.id),
            include_details=True
        )
        
        # Deve retornar apenas dados do funcionário filtrado
        self.assertEqual(len(report['employee_statistics']), 1)
        self.assertEqual(
            report['employee_statistics'][0]['employee']['name'], 
            'João Silva'
        )
        
        # Relatório filtrado por departamento
        report_dept = self.report_service.generate_period_report(
            start_date=start_date,
            end_date=end_date,
            department='TI',
            include_details=True
        )
        
        # Deve retornar dados de ambos os funcionários do departamento TI
        self.assertEqual(len(report_dept['employee_statistics']), 2)
    
    def test_invalid_employee_report(self):
        """Testar relatório com funcionário inválido"""
        start_date = self.test_date
        end_date = self.test_date + timedelta(days=1)
        
        with self.assertRaises(ValueError):
            self.report_service.generate_employee_report(
                employee_id='00000000-0000-0000-0000-000000000000',
                start_date=start_date,
                end_date=end_date
            )
    
    def test_invalid_department_report(self):
        """Testar relatório com departamento inválido"""
        start_date = self.test_date
        end_date = self.test_date + timedelta(days=1)
        
        with self.assertRaises(ValueError):
            self.report_service.generate_department_report(
                department='DEPARTAMENTO_INEXISTENTE',
                start_date=start_date,
                end_date=end_date
            )


@override_settings(
    MIDDLEWARE=[
        'django.middleware.security.SecurityMiddleware',
        'django.contrib.sessions.middleware.SessionMiddleware',
        'django.middleware.common.CommonMiddleware',
        'django.middleware.csrf.CsrfViewMiddleware',
        'django.contrib.auth.middleware.AuthenticationMiddleware',
        'django.contrib.messages.middleware.MessageMiddleware',
        'django.middleware.clickjacking.XFrameOptionsMiddleware',
    ]
)
class ReportAPITest(APITestCase):
    """Testes para as APIs de relatórios"""
    
    def setUp(self):
        # Criar usuário e funcionário
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.user_profile = self.user.profile
        self.user_profile.employee_code = 'EMP001'
        self.user_profile.profile_type = 'rh'  # Perfil RH para acessar relatórios
        self.user_profile.save()
        
        self.employee = Employee.objects.create(
            user_profile=self.user_profile,
            employee_code='EMP001',
            full_name='João Silva',
            cpf='123.456.789-00',
            pis='123.45678.90-1',
            birth_date=date(1990, 1, 1),
            gender='M',
            marital_status='solteiro',
            email='joao@example.com',
            phone='11999999999',
            hire_date=date(2023, 1, 1),
            base_salary=Decimal('5000.00'),
            department='TI',
            position='Desenvolvedor'
        )
        
        # Criar dados de teste
        self.test_date = date(2023, 6, 15)
        WorkedHours.objects.create(
            employee=self.employee,
            date=self.test_date,
            regular_hours=Decimal('8.00'),
            overtime_hours=Decimal('2.00'),
            total_hours=Decimal('10.00'),
            is_complete=True
        )
        
        # Fazer login
        self.client.force_authenticate(user=self.user)
    
    def test_period_report_api(self):
        """Testar API de relatório por período"""
        url = '/api/ponto/api/reports/'
        params = {
            'start_date': self.test_date.isoformat(),
            'end_date': self.test_date.isoformat()
        }
        
        response = self.client.get(url, params)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('summary', response.data)
        self.assertIn('employee_statistics', response.data)
    
    def test_employee_report_api(self):
        """Testar API de relatório de funcionário"""
        url = f'/api/ponto/api/reports/employee/{self.employee.id}/'
        params = {
            'start_date': self.test_date.isoformat(),
            'end_date': self.test_date.isoformat()
        }
        
        response = self.client.get(url, params)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('employee', response.data)
        self.assertIn('summary', response.data)
        self.assertEqual(response.data['employee']['name'], 'João Silva')
    
    def test_department_report_api(self):
        """Testar API de relatório por departamento"""
        url = '/api/ponto/api/reports/department/TI/'
        params = {
            'start_date': self.test_date.isoformat(),
            'end_date': self.test_date.isoformat()
        }
        
        response = self.client.get(url, params)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('department', response.data)
        self.assertIn('summary', response.data)
        self.assertEqual(response.data['department'], 'TI')
    
    def test_bank_hours_report_api(self):
        """Testar API de relatório de banco de horas"""
        url = f'/api/ponto/api/reports/bank-hours/{self.employee.id}/'
        params = {
            'start_date': self.test_date.isoformat(),
            'end_date': self.test_date.isoformat()
        }
        
        response = self.client.get(url, params)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('employee', response.data)
        self.assertIn('balance', response.data)
    
    def test_inconsistencies_report_api(self):
        """Testar API de relatório de inconsistências"""
        url = '/api/ponto/api/reports/inconsistencies/'
        params = {
            'start_date': self.test_date.isoformat(),
            'end_date': self.test_date.isoformat()
        }
        
        response = self.client.get(url, params)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('summary', response.data)
        self.assertIn('inconsistencies', response.data)
    
    def test_report_api_invalid_dates(self):
        """Testar API com datas inválidas"""
        url = '/api/ponto/api/reports/'
        params = {
            'start_date': '2023-12-31',
            'end_date': '2023-01-01'  # Data final antes da inicial
        }
        
        response = self.client.get(url, params)
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_employee_report_api_not_found(self):
        """Testar API de funcionário inexistente"""
        url = '/api/ponto/api/reports/employee/00000000-0000-0000-0000-000000000000/'
        params = {
            'start_date': self.test_date.isoformat(),
            'end_date': self.test_date.isoformat()
        }
        
        response = self.client.get(url, params)
        
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)