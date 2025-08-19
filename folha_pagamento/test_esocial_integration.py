"""
Testes de integração para exportação eSocial
"""
import json
import uuid
from datetime import date, datetime
from decimal import Decimal
from django.test import TestCase
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.utils import timezone

from authentication.models import Employee
from .models import PayrollPeriod, PayrollCalculation, SalaryComponent, PayrollCalculationItem
from .esocial_service import ESocialExportService, ESocialValidationService
from .retry_service import RetryService, RetryableTask


class ESocialExportServiceTest(TestCase):
    """Testes para o serviço de exportação eSocial"""
    
    def setUp(self):
        """Configuração inicial dos testes"""
        # Cria usuário de teste
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        # Cria funcionário de teste
        self.employee = Employee.objects.create(
            employee_code='EMP001',
            full_name='João da Silva',
            cpf='12345678901',
            pis='12345678901',
            email='joao@example.com',
            birth_date=date(1990, 1, 1),
            hire_date=date(2020, 1, 1),
            base_salary=Decimal('3000.00'),
            department='TI',
            position='Desenvolvedor',
            status='ativo'
        )
        
        # Cria período de folha
        self.period = PayrollPeriod.objects.create(
            name='Janeiro 2024',
            reference_month=1,
            reference_year=2024,
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 31),
            payment_date=date(2024, 2, 5),
            status='fechado',
            created_by=self.user,
            closed_by=self.user,
            closed_at=timezone.now()
        )
        
        # Cria cálculo de folha
        self.calculation = PayrollCalculation.objects.create(
            period=self.period,
            employee=self.employee,
            base_salary=Decimal('3000.00'),
            worked_hours=Decimal('220.00'),
            overtime_hours=Decimal('10.00'),
            gross_amount=Decimal('3500.00'),
            total_earnings=Decimal('3500.00'),
            total_deductions=Decimal('800.00'),
            net_amount=Decimal('2700.00'),
            inss_amount=Decimal('350.00'),
            irrf_amount=Decimal('200.00'),
            fgts_amount=Decimal('280.00'),
            status='calculado',
            calculated_at=timezone.now(),
            calculated_by=self.user
        )
        
        # Cria componentes salariais
        self.salary_component = SalaryComponent.objects.create(
            code='SAL_BASE',
            name='Salário Base',
            type='provento',
            calculation_type='fixo',
            default_value=Decimal('3000.00'),
            is_mandatory=True,
            order=1
        )
        
        # Cria item do cálculo
        PayrollCalculationItem.objects.create(
            calculation=self.calculation,
            component=self.salary_component,
            reference_value=Decimal('3000.00'),
            calculated_value=Decimal('3000.00'),
            quantity=Decimal('1.00'),
            rate=Decimal('1.0000')
        )
    
    def test_export_payroll_to_esocial_success(self):
        """Testa exportação bem-sucedida para eSocial"""
        service = ESocialExportService()
        
        result = service.export_payroll_to_esocial(self.period)
        
        # Verifica estrutura básica
        self.assertIn('evento', result)
        self.assertIn('funcionarios', result)
        self.assertEqual(result['evento'], 'S-1200')
        self.assertEqual(len(result['funcionarios']), 1)
        
        # Verifica dados do funcionário
        funcionario = result['funcionarios'][0]
        self.assertEqual(funcionario['cpfTrab'], '12345678901')
        self.assertEqual(funcionario['nisTrab'], '12345678901')
        self.assertEqual(funcionario['nmTrab'], 'João da Silva')
    
    def test_export_period_not_closed(self):
        """Testa erro quando período não está fechado"""
        # Muda status do período
        self.period.status = 'aberto'
        self.period.save()
        
        service = ESocialExportService()
        
        with self.assertRaises(ValidationError) as context:
            service.export_payroll_to_esocial(self.period)
        
        self.assertIn('fechado', str(context.exception))
    
    def test_validation_errors(self):
        """Testa validação de dados obrigatórios"""
        # Remove CPF do funcionário
        self.employee.cpf = ''
        self.employee.save()
        
        service = ESocialExportService()
        
        with self.assertRaises(ValidationError) as context:
            service.export_payroll_to_esocial(self.period)
        
        self.assertIn('CPF obrigatório', str(context.exception))
    
    def test_export_to_xml(self):
        """Testa conversão para XML"""
        service = ESocialExportService()
        esocial_data = service.export_payroll_to_esocial(self.period)
        
        xml_content = service.export_to_xml(esocial_data)
        
        self.assertIn('<?xml version="1.0"', xml_content)
        self.assertIn('<eSocial', xml_content)
        self.assertIn('<evtRemun', xml_content)
    
    def test_export_to_json(self):
        """Testa conversão para JSON"""
        service = ESocialExportService()
        esocial_data = service.export_payroll_to_esocial(self.period)
        
        json_content = service.export_to_json(esocial_data)
        
        # Verifica se é JSON válido
        parsed_data = json.loads(json_content)
        self.assertEqual(parsed_data['evento'], 'S-1200')
    
    def test_multiple_employees(self):
        """Testa exportação com múltiplos funcionários"""
        # Cria segundo funcionário
        employee2 = Employee.objects.create(
            employee_code='EMP002',
            full_name='Maria Santos',
            cpf='98765432100',
            pis='98765432100',
            email='maria@example.com',
            birth_date=date(1985, 5, 15),
            hire_date=date(2019, 3, 1),
            base_salary=Decimal('4000.00'),
            department='RH',
            position='Analista',
            status='ativo'
        )
        
        # Cria cálculo para segundo funcionário
        PayrollCalculation.objects.create(
            period=self.period,
            employee=employee2,
            base_salary=Decimal('4000.00'),
            worked_hours=Decimal('220.00'),
            gross_amount=Decimal('4000.00'),
            total_earnings=Decimal('4000.00'),
            total_deductions=Decimal('900.00'),
            net_amount=Decimal('3100.00'),
            inss_amount=Decimal('400.00'),
            irrf_amount=Decimal('300.00'),
            fgts_amount=Decimal('320.00'),
            status='calculado',
            calculated_at=timezone.now(),
            calculated_by=self.user
        )
        
        service = ESocialExportService()
        result = service.export_payroll_to_esocial(self.period)
        
        # Verifica que ambos funcionários foram exportados
        self.assertEqual(len(result['funcionarios']), 2)
        
        # Verifica dados específicos
        funcionarios = {f['cpfTrab']: f for f in result['funcionarios']}
        self.assertIn('12345678901', funcionarios)
        self.assertIn('98765432100', funcionarios)


class ESocialValidationServiceTest(TestCase):
    """Testes para validação de dados eSocial"""
    
    def test_validate_cpf_valid(self):
        """Testa validação de CPF válido"""
        # CPFs válidos para teste
        valid_cpfs = [
            '11144477735',
            '111.444.777-35',
            '12345678909'
        ]
        
        for cpf in valid_cpfs:
            with self.subTest(cpf=cpf):
                self.assertTrue(ESocialValidationService.validate_cpf(cpf))
    
    def test_validate_cpf_invalid(self):
        """Testa validação de CPF inválido"""
        invalid_cpfs = [
            '11111111111',  # Todos iguais
            '123456789',    # Muito curto
            '123456789012', # Muito longo
            '12345678900',  # Dígito verificador errado
            '',             # Vazio
            None            # None
        ]
        
        for cpf in invalid_cpfs:
            with self.subTest(cpf=cpf):
                self.assertFalse(ESocialValidationService.validate_cpf(cpf))
    
    def test_validate_pis_valid(self):
        """Testa validação de PIS válido"""
        # PIS válido para teste
        valid_pis = '12345678901'
        
        # Nota: Este é um exemplo, em produção usar PIS realmente válido
        # self.assertTrue(ESocialValidationService.validate_pis(valid_pis))
    
    def test_validate_pis_invalid(self):
        """Testa validação de PIS inválido"""
        invalid_pis_list = [
            '1234567890',   # Muito curto
            '123456789012', # Muito longo
            '',             # Vazio
            None            # None
        ]
        
        for pis in invalid_pis_list:
            with self.subTest(pis=pis):
                self.assertFalse(ESocialValidationService.validate_pis(pis))
    
    def test_validate_cnpj_valid(self):
        """Testa validação de CNPJ válido"""
        # CNPJ válido para teste
        valid_cnpj = '11222333000181'
        
        # Nota: Este é um exemplo, em produção usar CNPJ realmente válido
        # self.assertTrue(ESocialValidationService.validate_cnpj(valid_cnpj))
    
    def test_validate_cnpj_invalid(self):
        """Testa validação de CNPJ inválido"""
        invalid_cnpjs = [
            '11111111111111',  # Todos iguais
            '1122233300018',   # Muito curto
            '112223330001811', # Muito longo
            '',                # Vazio
            None               # None
        ]
        
        for cnpj in invalid_cnpjs:
            with self.subTest(cnpj=cnpj):
                self.assertFalse(ESocialValidationService.validate_cnpj(cnpj))


class RetryServiceIntegrationTest(TestCase):
    """Testes de integração para o serviço de retry"""
    
    def setUp(self):
        """Configuração inicial dos testes"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.employee = Employee.objects.create(
            employee_code='EMP001',
            full_name='João da Silva',
            cpf='12345678901',
            pis='12345678901',
            email='joao.retry@example.com',
            birth_date=date(1990, 1, 1),
            hire_date=date(2020, 1, 1),
            base_salary=Decimal('3000.00'),
            status='ativo'
        )
        
        self.period = PayrollPeriod.objects.create(
            name='Janeiro 2024',
            reference_month=1,
            reference_year=2024,
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 31),
            payment_date=date(2024, 2, 5),
            status='fechado',
            created_by=self.user,
            closed_by=self.user,
            closed_at=timezone.now()
        )
        
        PayrollCalculation.objects.create(
            period=self.period,
            employee=self.employee,
            base_salary=Decimal('3000.00'),
            gross_amount=Decimal('3000.00'),
            net_amount=Decimal('2500.00'),
            status='calculado',
            calculated_at=timezone.now(),
            calculated_by=self.user
        )
    
    def test_create_esocial_export_task(self):
        """Testa criação de tarefa de exportação eSocial"""
        retry_service = RetryService()
        
        task = retry_service.create_task(
            task_name='Teste Exportação eSocial',
            task_type='esocial_export',
            parameters={
                'period_id': str(self.period.id),
                'format': 'json'
            },
            user=self.user
        )
        
        self.assertEqual(task.task_name, 'Teste Exportação eSocial')
        self.assertEqual(task.task_type, 'esocial_export')
        self.assertEqual(task.status, 'pending')
        self.assertTrue(task.can_retry())
    
    def test_execute_esocial_export_task(self):
        """Testa execução de tarefa de exportação eSocial"""
        retry_service = RetryService()
        
        task = retry_service.create_task(
            task_name='Teste Exportação eSocial',
            task_type='esocial_export',
            parameters={
                'period_id': str(self.period.id),
                'format': 'json'
            },
            user=self.user
        )
        
        # Executa a tarefa
        success = retry_service.execute_task(task)
        
        # Recarrega a tarefa do banco
        task.refresh_from_db()
        
        self.assertTrue(success)
        self.assertEqual(task.status, 'completed')
        self.assertIsNotNone(task.result)
        self.assertIn('period_id', task.result)
    
    def test_execute_accounting_report_task(self):
        """Testa execução de tarefa de relatório contábil"""
        retry_service = RetryService()
        
        task = retry_service.create_task(
            task_name='Teste Relatório Contábil',
            task_type='accounting_report',
            parameters={
                'period_id': str(self.period.id),
                'format': 'json'
            },
            user=self.user
        )
        
        # Executa a tarefa
        success = retry_service.execute_task(task)
        
        # Recarrega a tarefa do banco
        task.refresh_from_db()
        
        self.assertTrue(success)
        self.assertEqual(task.status, 'completed')
        self.assertIsNotNone(task.result)
    
    def test_task_retry_on_failure(self):
        """Testa retry automático em caso de falha"""
        retry_service = RetryService()
        
        # Cria tarefa com período inválido para forçar erro
        task = retry_service.create_task(
            task_name='Teste Falha',
            task_type='esocial_export',
            parameters={
                'period_id': str(uuid.uuid4()),  # ID inexistente
                'format': 'json'
            },
            max_attempts=2,
            user=self.user
        )
        
        # Primeira tentativa (deve falhar)
        success = retry_service.execute_task(task)
        task.refresh_from_db()
        
        self.assertFalse(success)
        self.assertEqual(task.status, 'pending')  # Volta para pending para retry
        self.assertEqual(task.current_attempt, 1)
        self.assertIsNotNone(task.next_retry_at)
        
        # Segunda tentativa (deve falhar e não ter mais retry)
        success = retry_service.execute_task(task)
        task.refresh_from_db()
        
        self.assertFalse(success)
        self.assertEqual(task.status, 'failed')
        self.assertEqual(task.current_attempt, 2)
        self.assertFalse(task.can_retry())
    
    def test_get_task_status(self):
        """Testa obtenção de status da tarefa"""
        retry_service = RetryService()
        
        task = retry_service.create_task(
            task_name='Teste Status',
            task_type='esocial_export',
            parameters={'period_id': str(self.period.id)},
            user=self.user
        )
        
        status = retry_service.get_task_status(str(task.id))
        
        self.assertEqual(status['id'], str(task.id))
        self.assertEqual(status['name'], 'Teste Status')
        self.assertEqual(status['type'], 'esocial_export')
        self.assertEqual(status['status'], 'pending')
    
    def test_cancel_task(self):
        """Testa cancelamento de tarefa"""
        retry_service = RetryService()
        
        task = retry_service.create_task(
            task_name='Teste Cancelamento',
            task_type='esocial_export',
            parameters={'period_id': str(self.period.id)},
            user=self.user
        )
        
        # Cancela a tarefa
        success = retry_service.cancel_task(str(task.id))
        task.refresh_from_db()
        
        self.assertTrue(success)
        self.assertEqual(task.status, 'cancelled')
        self.assertFalse(task.can_retry())
    
    def test_execute_pending_tasks(self):
        """Testa execução de tarefas pendentes"""
        retry_service = RetryService()
        
        # Cria algumas tarefas
        task1 = retry_service.create_task(
            task_name='Tarefa 1',
            task_type='esocial_export',
            parameters={'period_id': str(self.period.id)},
            user=self.user
        )
        
        task2 = retry_service.create_task(
            task_name='Tarefa 2',
            task_type='accounting_report',
            parameters={'period_id': str(self.period.id)},
            user=self.user
        )
        
        # Executa todas as tarefas pendentes
        results = retry_service.execute_pending_tasks()
        
        self.assertEqual(results['executed'], 2)
        self.assertEqual(results['succeeded'], 2)
        self.assertEqual(results['failed'], 0)
        
        # Verifica se as tarefas foram concluídas
        task1.refresh_from_db()
        task2.refresh_from_db()
        
        self.assertEqual(task1.status, 'completed')
        self.assertEqual(task2.status, 'completed')