from django.test import TestCase
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.exceptions import ValidationError
from decimal import Decimal
from datetime import date, timedelta
from authentication.models import Employee, UserProfile
from .models import VacationPeriod, VacationRequest, VacationApproval, CollectiveVacation, VacationDocument
from .services import VacationService
from .calculators import VacationCalculator
from .document_generator import VacationDocumentGenerator
from .document_storage import VacationDocumentStorage


class VacationPeriodTestCase(TestCase):
    """Testes para o modelo VacationPeriod"""
    
    def setUp(self):
        """Configuração inicial dos testes"""
        self.user = User.objects.create_user(
            username='testuser_period',
            email='test_period@example.com',
            password='testpass123'
        )
        
        # O UserProfile é criado automaticamente pelo signal
        self.user_profile = self.user.profile
        self.user_profile.employee_code = 'EMP_PERIOD_001'
        self.user_profile.profile_type = 'colaborador'
        self.user_profile.save()
        
        self.employee = Employee.objects.create(
            user_profile=self.user_profile,
            employee_code='EMP_PERIOD_001',
            full_name='João Silva Period',
            cpf='111.111.111-11',
            pis='111.11111.11-1',
            birth_date=date(1990, 1, 1),
            gender='M',
            marital_status='solteiro',
            email='joao_period@example.com',
            phone='11999999999',
            hire_date=date(2023, 1, 1),
            base_salary=Decimal('3000.00'),
            department='TI',
            position='Desenvolvedor'
        )
    
    def test_create_vacation_period(self):
        """Testa criação de período de férias"""
        future_expiry = timezone.now().date() + timedelta(days=365)
        
        period = VacationPeriod.objects.create(
            employee=self.employee,
            reference_date=date(2023, 1, 1),
            start_date=date(2023, 1, 1),
            end_date=date(2023, 12, 31),
            days_earned=30,
            expiry_date=future_expiry
        )
        
        self.assertEqual(period.employee, self.employee)
        self.assertEqual(period.days_earned, 30)
        self.assertEqual(period.days_remaining, 30)
        self.assertEqual(period.status, 'ativo')
    
    def test_vacation_period_properties(self):
        """Testa propriedades do período de férias"""
        # Período não vencido
        period = VacationPeriod.objects.create(
            employee=self.employee,
            reference_date=date(2023, 1, 1),
            start_date=date(2023, 1, 1),
            end_date=date(2023, 12, 31),
            expiry_date=timezone.now().date() + timedelta(days=30)
        )
        
        self.assertFalse(period.is_expired)
        self.assertTrue(period.can_request_vacation)


class VacationCalculatorTestCase(TestCase):
    """Testes para VacationCalculator"""
    
    def setUp(self):
        """Configuração inicial dos testes"""
        self.user = User.objects.create_user(
            username='testuser_calc',
            email='test_calc@example.com',
            password='testpass123'
        )
        
        # O UserProfile é criado automaticamente pelo signal
        self.user_profile = self.user.profile
        self.user_profile.employee_code = 'EMP_CALC_001'
        self.user_profile.profile_type = 'colaborador'
        self.user_profile.save()
        
        self.employee = Employee.objects.create(
            user_profile=self.user_profile,
            employee_code='EMP_CALC_001',
            full_name='Maria Silva Calc',
            cpf='222.222.222-22',
            pis='222.22222.22-2',
            birth_date=date(1990, 1, 1),
            gender='F',
            marital_status='solteiro',
            email='maria_calc@example.com',
            phone='11999999999',
            hire_date=date(2023, 1, 1),
            base_salary=Decimal('3000.00'),
            department='TI',
            position='Desenvolvedor'
        )
    
    def test_calculate_vacation_entitlement(self):
        """Testa cálculo de direito a férias"""
        # Funcionário com 1 ano de trabalho
        reference_date = date(2024, 1, 1)
        entitlement = VacationCalculator.calculate_vacation_entitlement(
            self.employee, reference_date
        )
        
        self.assertEqual(entitlement['months_worked'], 12)
        self.assertEqual(entitlement['complete_periods'], 1)
        self.assertEqual(entitlement['days_earned'], 30)
    
    def test_calculate_vacation_pay(self):
        """Testa cálculo do valor das férias"""
        calculation = VacationCalculator.calculate_vacation_pay(
            self.employee, 30
        )
        
        expected_vacation_pay = self.employee.base_salary
        expected_one_third = expected_vacation_pay / 3
        expected_total = expected_vacation_pay + expected_one_third
        
        self.assertEqual(calculation['vacation_pay'], expected_vacation_pay)
        self.assertEqual(calculation['one_third_bonus'], expected_one_third)
        self.assertEqual(calculation['gross_amount'], expected_total)
    
    def test_calculate_advance_thirteenth(self):
        """Testa cálculo do adiantamento do 13º"""
        advance = VacationCalculator.calculate_advance_thirteenth(
            self.employee, 30
        )
        
        expected_advance = self.employee.base_salary / 2
        self.assertEqual(advance, expected_advance)


class VacationServiceTestCase(TestCase):
    """Testes para VacationService"""
    
    def setUp(self):
        """Configuração inicial dos testes"""
        self.user = User.objects.create_user(
            username='testuser_service',
            email='test_service@example.com',
            password='testpass123'
        )
        
        self.manager_user = User.objects.create_user(
            username='manager_service',
            email='manager_service@example.com',
            password='testpass123'
        )
        
        # O UserProfile é criado automaticamente pelo signal
        self.user_profile = self.user.profile
        self.user_profile.employee_code = 'EMP_SERVICE_001'
        self.user_profile.profile_type = 'colaborador'
        self.user_profile.save()
        
        self.employee = Employee.objects.create(
            user_profile=self.user_profile,
            employee_code='EMP_SERVICE_001',
            full_name='Pedro Silva Service',
            cpf='333.333.333-33',
            pis='333.33333.33-3',
            birth_date=date(1990, 1, 1),
            gender='M',
            marital_status='solteiro',
            email='pedro_service@example.com',
            phone='11999999999',
            hire_date=date(2023, 1, 1),
            base_salary=Decimal('3000.00'),
            department='TI',
            position='Desenvolvedor'
        )
        
        future_expiry = timezone.now().date() + timedelta(days=365)
        self.vacation_period = VacationPeriod.objects.create(
            employee=self.employee,
            reference_date=date(2023, 1, 1),
            start_date=date(2023, 1, 1),
            end_date=date(2023, 12, 31),
            expiry_date=future_expiry
        )
    
    def test_create_vacation_request_service(self):
        """Testa criação de solicitação via service"""
        start_date = timezone.now().date() + timedelta(days=30)
        
        request = VacationService.create_vacation_request(
            employee=self.employee,
            start_date=start_date,
            days_requested=15,
            reason='Descanso',
            created_by=self.user
        )
        
        self.assertEqual(request.employee, self.employee)
        self.assertEqual(request.days_requested, 15)
        self.assertEqual(request.status, 'pendente')
        self.assertEqual(request.created_by, self.user)
    
    def test_get_employee_vacation_summary(self):
        """Testa resumo de férias do funcionário"""
        summary = VacationService.get_employee_vacation_summary(self.employee)
        
        self.assertEqual(summary['employee'], self.employee)
        self.assertEqual(summary['total_days_earned'], 30)
        self.assertEqual(summary['total_days_used'], 0)
        self.assertEqual(summary['total_days_remaining'], 30)
        self.assertTrue(summary['can_request_vacation'])


class VacationRequestTestCase(TestCase):
    """Testes para o modelo VacationRequest"""
    
    def setUp(self):
        """Configuração inicial dos testes"""
        self.user = User.objects.create_user(
            username='testuser_request',
            email='test_request@example.com',
            password='testpass123'
        )
        
        # O UserProfile é criado automaticamente pelo signal
        self.user_profile = self.user.profile
        self.user_profile.employee_code = 'EMP_REQUEST_001'
        self.user_profile.profile_type = 'colaborador'
        self.user_profile.save()
        
        self.employee = Employee.objects.create(
            user_profile=self.user_profile,
            employee_code='EMP_REQUEST_001',
            full_name='Ana Silva Request',
            cpf='444.444.444-44',
            pis='444.44444.44-4',
            birth_date=date(1990, 1, 1),
            gender='F',
            marital_status='solteiro',
            email='ana_request@example.com',
            phone='11999999999',
            hire_date=date(2023, 1, 1),
            base_salary=Decimal('3000.00'),
            department='TI',
            position='Desenvolvedor'
        )
        
        future_expiry = timezone.now().date() + timedelta(days=365)
        self.vacation_period = VacationPeriod.objects.create(
            employee=self.employee,
            reference_date=date(2023, 1, 1),
            start_date=date(2023, 1, 1),
            end_date=date(2023, 12, 31),
            expiry_date=future_expiry
        )
    
    def test_create_vacation_request(self):
        """Testa criação de solicitação de férias"""
        start_date = timezone.now().date() + timedelta(days=30)
        end_date = start_date + timedelta(days=9)  # 10 dias úteis
        
        request = VacationRequest.objects.create(
            employee=self.employee,
            vacation_period=self.vacation_period,
            start_date=start_date,
            end_date=end_date,
            days_requested=10,
            reason='Descanso'
        )
        
        self.assertEqual(request.employee, self.employee)
        self.assertEqual(request.days_requested, 10)
        self.assertEqual(request.status, 'pendente')
        self.assertTrue(request.can_be_approved)


class CollectiveVacationTestCase(TestCase):
    """Testes para férias coletivas"""
    
    def setUp(self):
        """Configuração inicial dos testes"""
        self.user = User.objects.create_user(
            username='testuser_collective',
            email='test_collective@example.com',
            password='testpass123'
        )
        
        # Criar funcionários para teste
        self.employees = []
        for i in range(3):
            user = User.objects.create_user(
                username=f'employee_{i}',
                email=f'employee_{i}@example.com',
                password='testpass123'
            )
            user_profile = user.profile
            user_profile.employee_code = f'EMP_COLL_{i:03d}'
            user_profile.profile_type = 'colaborador'
            user_profile.save()
            
            employee = Employee.objects.create(
                user_profile=user_profile,
                employee_code=f'EMP_COLL_{i:03d}',
                full_name=f'Funcionário {i}',
                cpf=f'{i+555}.555.555-55',
                pis=f'{i+555}.55555.55-5',
                birth_date=date(1990, 1, 1),
                gender='M',
                marital_status='solteiro',
                email=f'funcionario_{i}@example.com',
                phone='11999999999',
                hire_date=date(2023, 1, 1),
                base_salary=Decimal('3000.00'),
                department='TI',
                position='Desenvolvedor'
            )
            self.employees.append(employee)
            
            # Criar período de férias para cada funcionário
            future_expiry = timezone.now().date() + timedelta(days=365)
            VacationPeriod.objects.create(
                employee=employee,
                reference_date=date(2023, 1, 1),
                start_date=date(2023, 1, 1),
                end_date=date(2023, 12, 31),
                expiry_date=future_expiry
            )
    
    def test_create_collective_vacation(self):
        """Testa criação de férias coletivas"""
        start_date = timezone.now().date() + timedelta(days=30)
        end_date = start_date + timedelta(days=9)
        
        collective = VacationService.create_collective_vacation(
            name='Férias Coletivas Fim de Ano',
            start_date=start_date,
            end_date=end_date,
            department='TI',
            description='Férias coletivas do departamento de TI',
            created_by=self.user
        )
        
        self.assertEqual(collective.name, 'Férias Coletivas Fim de Ano')
        self.assertEqual(collective.department, 'TI')
        self.assertEqual(collective.status, 'planejada')
        self.assertEqual(collective.affected_employees_count, 3)
    
    def test_collective_vacation_creates_requests(self):
        """Testa se férias coletivas criam solicitações automáticas"""
        start_date = timezone.now().date() + timedelta(days=30)
        end_date = start_date + timedelta(days=9)
        
        collective = VacationService.create_collective_vacation(
            name='Férias Coletivas',
            start_date=start_date,
            end_date=end_date,
            department='TI',
            created_by=self.user
        )
        
        # Verificar se foram criadas solicitações para todos os funcionários do departamento
        requests = VacationRequest.objects.filter(
            request_type='coletiva',
            start_date=start_date
        )
        
        self.assertEqual(requests.count(), 3)  # 3 funcionários do departamento TI


class VacationApprovalTestCase(TestCase):
    """Testes para aprovação de férias"""
    
    def setUp(self):
        """Configuração inicial dos testes"""
        self.user = User.objects.create_user(
            username='testuser_approval',
            email='test_approval@example.com',
            password='testpass123'
        )
        
        self.manager_user = User.objects.create_user(
            username='manager_approval',
            email='manager_approval@example.com',
            password='testpass123'
        )
        
        # O UserProfile é criado automaticamente pelo signal
        self.user_profile = self.user.profile
        self.user_profile.employee_code = 'EMP_APPROVAL_001'
        self.user_profile.profile_type = 'colaborador'
        self.user_profile.save()
        
        self.employee = Employee.objects.create(
            user_profile=self.user_profile,
            employee_code='EMP_APPROVAL_001',
            full_name='Carlos Silva Approval',
            cpf='666.666.666-66',
            pis='666.66666.66-6',
            birth_date=date(1990, 1, 1),
            gender='M',
            marital_status='solteiro',
            email='carlos_approval@example.com',
            phone='11999999999',
            hire_date=date(2023, 1, 1),
            base_salary=Decimal('3000.00'),
            department='TI',
            position='Desenvolvedor'
        )
        
        future_expiry = timezone.now().date() + timedelta(days=365)
        self.vacation_period = VacationPeriod.objects.create(
            employee=self.employee,
            reference_date=date(2023, 1, 1),
            start_date=date(2023, 1, 1),
            end_date=date(2023, 12, 31),
            expiry_date=future_expiry
        )
        
        # Criar solicitação de férias
        start_date = timezone.now().date() + timedelta(days=30)
        self.vacation_request = VacationService.create_vacation_request(
            employee=self.employee,
            start_date=start_date,
            days_requested=15,
            reason='Descanso',
            created_by=self.user
        )
    
    def test_approve_vacation_request(self):
        """Testa aprovação de solicitação de férias"""
        approval = VacationService.approve_vacation_request(
            vacation_request=self.vacation_request,
            approved_by=self.manager_user,
            comments='Aprovado conforme solicitado'
        )
        
        self.assertEqual(approval.action, 'aprovada')
        self.assertEqual(approval.approved_by, self.manager_user)
        self.assertEqual(approval.approved_days, 15)
        self.assertGreater(approval.total_amount, 0)
        
        # Verificar se o status da solicitação foi atualizado
        self.vacation_request.refresh_from_db()
        self.assertEqual(self.vacation_request.status, 'aprovada')
        
        # Verificar se os dias foram descontados do período
        self.vacation_period.refresh_from_db()
        self.assertEqual(self.vacation_period.days_used, 15)
        self.assertEqual(self.vacation_period.days_remaining, 15)
    
    def test_reject_vacation_request(self):
        """Testa rejeição de solicitação de férias"""
        rejection = VacationService.reject_vacation_request(
            vacation_request=self.vacation_request,
            rejected_by=self.manager_user,
            comments='Período não disponível'
        )
        
        self.assertEqual(rejection.action, 'rejeitada')
        self.assertEqual(rejection.approved_by, self.manager_user)
        
        # Verificar se o status da solicitação foi atualizado
        self.vacation_request.refresh_from_db()
        self.assertEqual(self.vacation_request.status, 'rejeitada')
        
        # Verificar se os dias não foram descontados do período
        self.vacation_period.refresh_from_db()
        self.assertEqual(self.vacation_period.days_used, 0)
    
    def test_cancel_vacation_request(self):
        """Testa cancelamento de solicitação de férias"""
        # Primeiro aprovar
        VacationService.approve_vacation_request(
            vacation_request=self.vacation_request,
            approved_by=self.manager_user
        )
        
        # Depois cancelar
        cancellation = VacationService.cancel_vacation_request(
            vacation_request=self.vacation_request,
            cancelled_by=self.manager_user,
            comments='Cancelado a pedido do funcionário'
        )
        
        self.assertEqual(cancellation.action, 'cancelada')
        
        # Verificar se o status foi atualizado
        self.vacation_request.refresh_from_db()
        self.assertEqual(self.vacation_request.status, 'cancelada')
        
        # Verificar se os dias foram devolvidos ao período
        self.vacation_period.refresh_from_db()
        self.assertEqual(self.vacation_period.days_used, 0)


class VacationNotificationTestCase(TestCase):
    """Testes para sistema de notificações"""
    
    def setUp(self):
        """Configuração inicial dos testes"""
        self.user = User.objects.create_user(
            username='testuser_notification',
            email='test_notification@example.com',
            password='testpass123'
        )
        
        self.rh_user = User.objects.create_user(
            username='rh_user',
            email='rh@example.com',
            password='testpass123'
        )
        
        # Configurar perfil RH
        rh_profile = self.rh_user.profile
        rh_profile.profile_type = 'rh'
        rh_profile.save()
        
        # O UserProfile é criado automaticamente pelo signal
        self.user_profile = self.user.profile
        self.user_profile.employee_code = 'EMP_NOTIF_001'
        self.user_profile.profile_type = 'colaborador'
        self.user_profile.save()
        
        self.employee = Employee.objects.create(
            user_profile=self.user_profile,
            employee_code='EMP_NOTIF_001',
            full_name='Laura Silva Notification',
            cpf='777.777.777-77',
            pis='777.77777.77-7',
            birth_date=date(1990, 1, 1),
            gender='F',
            marital_status='solteiro',
            email='laura_notification@example.com',
            phone='11999999999',
            hire_date=date(2023, 1, 1),
            base_salary=Decimal('3000.00'),
            department='TI',
            position='Desenvolvedor'
        )
        
        future_expiry = timezone.now().date() + timedelta(days=365)
        self.vacation_period = VacationPeriod.objects.create(
            employee=self.employee,
            reference_date=date(2023, 1, 1),
            start_date=date(2023, 1, 1),
            end_date=date(2023, 12, 31),
            expiry_date=future_expiry
        )
    
    def test_notification_creation_on_request(self):
        """Testa criação de notificação ao solicitar férias"""
        from .models import VacationNotification
        
        start_date = timezone.now().date() + timedelta(days=30)
        
        # Criar solicitação
        vacation_request = VacationService.create_vacation_request(
            employee=self.employee,
            start_date=start_date,
            days_requested=10,
            reason='Descanso',
            created_by=self.user
        )
        
        # Verificar se notificação foi criada para RH
        notifications = VacationNotification.objects.filter(
            vacation_request=vacation_request,
            notification_type='solicitacao'
        )
        
        self.assertGreater(notifications.count(), 0)
    
    def test_notification_mark_as_read(self):
        """Testa marcação de notificação como lida"""
        from .models import VacationNotification
        
        notification = VacationNotification.objects.create(
            recipient=self.user,
            notification_type='lembrete',
            title='Teste',
            message='Mensagem de teste'
        )
        
        self.assertEqual(notification.status, 'pendente')
        
        notification.mark_as_read()
        
        self.assertEqual(notification.status, 'lida')
        self.assertIsNotNone(notification.read_at)
    
    def test_vacation_expiry_processing(self):
        """Testa processamento de férias vencidas"""
        from .models import VacationNotification
        
        # Verificar se o funcionário tem user_profile
        self.assertIsNotNone(self.employee.user_profile)
        self.assertIsNotNone(self.employee.user_profile.user)
        
        # Criar período que ainda não está vencido, mas será processado
        tomorrow = timezone.now().date() + timedelta(days=1)
        period = VacationPeriod.objects.create(
            employee=self.employee,
            reference_date=date(2022, 1, 1),
            start_date=date(2022, 1, 1),
            end_date=date(2022, 12, 31),
            expiry_date=tomorrow,  # Vence amanhã
            days_earned=30,
            days_remaining=15,
            status='ativo'
        )
        
        # Verificar que o período foi criado corretamente
        self.assertEqual(period.status, 'ativo')
        
        # Alterar manualmente a data de vencimento para o passado
        yesterday = timezone.now().date() - timedelta(days=1)
        VacationPeriod.objects.filter(id=period.id).update(
            expiry_date=yesterday,
            status='ativo'  # Forçar status ativo
        )
        
        # Processar férias vencidas
        VacationService.process_expired_vacations()
        
        # Verificar se o status foi atualizado
        period.refresh_from_db()
        self.assertEqual(period.status, 'vencido')
        
        # Verificar se notificação foi criada
        notifications = VacationNotification.objects.filter(
            recipient=self.user,
            notification_type='vencimento'
        )
        
        self.assertGreater(notifications.count(), 0)
    
    def test_vacation_reminder_sending(self):
        """Testa envio de lembretes de férias"""
        from .models import VacationNotification
        
        # Criar período próximo do vencimento
        near_expiry_period = VacationPeriod.objects.create(
            employee=self.employee,
            reference_date=date(2023, 6, 1),
            start_date=date(2023, 6, 1),
            end_date=date(2024, 5, 31),
            expiry_date=timezone.now().date() + timedelta(days=30),  # Vence em 30 dias
            days_earned=30,
            days_remaining=15,
            status='parcial'
        )
        
        # Enviar lembretes
        VacationService.send_vacation_reminders()
        
        # Verificar se notificação foi criada
        notifications = VacationNotification.objects.filter(
            recipient=self.user,
            notification_type='lembrete'
        )
        self.assertGreater(notifications.count(), 0)


class VacationDocumentGeneratorTestCase(TestCase):
    """Testes para geração de documentos de férias"""
    
    def setUp(self):
        """Configuração inicial dos testes"""
        self.user = User.objects.create_user(
            username='testuser_doc',
            email='test_doc@example.com',
            password='testpass123'
        )
        
        self.manager_user = User.objects.create_user(
            username='manager_doc',
            email='manager_doc@example.com',
            password='testpass123'
        )
        
        # O UserProfile é criado automaticamente pelo signal
        self.user_profile = self.user.profile
        self.user_profile.employee_code = 'EMP_DOC_001'
        self.user_profile.profile_type = 'colaborador'
        self.user_profile.save()
        
        self.employee = Employee.objects.create(
            user_profile=self.user_profile,
            employee_code='EMP_DOC_001',
            full_name='Roberto Silva Doc',
            cpf='888.888.888-88',
            pis='888.88888.88-8',
            birth_date=date(1990, 1, 1),
            gender='M',
            marital_status='solteiro',
            email='roberto_doc@example.com',
            phone='11999999999',
            hire_date=date(2023, 1, 1),
            base_salary=Decimal('3000.00'),
            department='TI',
            position='Desenvolvedor'
        )
        
        future_expiry = timezone.now().date() + timedelta(days=365)
        self.vacation_period = VacationPeriod.objects.create(
            employee=self.employee,
            reference_date=date(2023, 1, 1),
            start_date=date(2023, 1, 1),
            end_date=date(2023, 12, 31),
            expiry_date=future_expiry
        )
        
        # Criar e aprovar solicitação de férias
        start_date = timezone.now().date() + timedelta(days=30)
        self.vacation_request = VacationService.create_vacation_request(
            employee=self.employee,
            start_date=start_date,
            days_requested=15,
            reason='Descanso',
            created_by=self.user
        )
        
        self.approval = VacationService.approve_vacation_request(
            vacation_request=self.vacation_request,
            approved_by=self.manager_user,
            comments='Aprovado conforme solicitado'
        )
    
    def test_generate_vacation_notice(self):
        """Testa geração de aviso de férias"""
        try:
            generator = VacationDocumentGenerator()
            pdf_content = generator.generate_vacation_notice(self.approval)
            
            self.assertIsInstance(pdf_content, bytes)
            self.assertGreater(len(pdf_content), 0)
            
            # Verificar se é um PDF válido (começa com %PDF)
            self.assertTrue(pdf_content.startswith(b'%PDF'))
            
        except ImportError:
            # ReportLab não está instalado no ambiente de teste
            self.skipTest("ReportLab não está disponível para testes")
    
    def test_generate_vacation_receipt(self):
        """Testa geração de recibo de férias"""
        try:
            generator = VacationDocumentGenerator()
            pdf_content = generator.generate_vacation_receipt(self.approval)
            
            self.assertIsInstance(pdf_content, bytes)
            self.assertGreater(len(pdf_content), 0)
            self.assertTrue(pdf_content.startswith(b'%PDF'))
            
        except ImportError:
            self.skipTest("ReportLab não está disponível para testes")
    
    def test_generate_vacation_communication(self):
        """Testa geração de comunicação oficial"""
        try:
            generator = VacationDocumentGenerator()
            pdf_content = generator.generate_vacation_communication(self.approval)
            
            self.assertIsInstance(pdf_content, bytes)
            self.assertGreater(len(pdf_content), 0)
            self.assertTrue(pdf_content.startswith(b'%PDF'))
            
        except ImportError:
            self.skipTest("ReportLab não está disponível para testes")
    
    def test_generate_vacation_bundle(self):
        """Testa geração do pacote completo de documentos"""
        try:
            generator = VacationDocumentGenerator()
            pdf_content = generator.generate_vacation_bundle(self.approval)
            
            self.assertIsInstance(pdf_content, bytes)
            self.assertGreater(len(pdf_content), 0)
            self.assertTrue(pdf_content.startswith(b'%PDF'))
            
        except ImportError:
            self.skipTest("ReportLab não está disponível para testes")


class VacationDocumentStorageTestCase(TestCase):
    """Testes para armazenamento de documentos"""
    
    def setUp(self):
        """Configuração inicial dos testes"""
        self.user = User.objects.create_user(
            username='testuser_storage',
            email='test_storage@example.com',
            password='testpass123'
        )
        
        self.manager_user = User.objects.create_user(
            username='manager_storage',
            email='manager_storage@example.com',
            password='testpass123'
        )
        
        # O UserProfile é criado automaticamente pelo signal
        self.user_profile = self.user.profile
        self.user_profile.employee_code = 'EMP_STORAGE_001'
        self.user_profile.profile_type = 'colaborador'
        self.user_profile.save()
        
        self.employee = Employee.objects.create(
            user_profile=self.user_profile,
            employee_code='EMP_STORAGE_001',
            full_name='Fernanda Silva Storage',
            cpf='999.999.999-99',
            pis='999.99999.99-9',
            birth_date=date(1990, 1, 1),
            gender='F',
            marital_status='solteiro',
            email='fernanda_storage@example.com',
            phone='11999999999',
            hire_date=date(2023, 1, 1),
            base_salary=Decimal('3000.00'),
            department='TI',
            position='Desenvolvedor'
        )
        
        future_expiry = timezone.now().date() + timedelta(days=365)
        self.vacation_period = VacationPeriod.objects.create(
            employee=self.employee,
            reference_date=date(2023, 1, 1),
            start_date=date(2023, 1, 1),
            end_date=date(2023, 12, 31),
            expiry_date=future_expiry
        )
        
        # Criar e aprovar solicitação de férias
        start_date = timezone.now().date() + timedelta(days=30)
        self.vacation_request = VacationService.create_vacation_request(
            employee=self.employee,
            start_date=start_date,
            days_requested=15,
            reason='Descanso',
            created_by=self.user
        )
        
        self.approval = VacationService.approve_vacation_request(
            vacation_request=self.vacation_request,
            approved_by=self.manager_user,
            comments='Aprovado conforme solicitado'
        )
        
        self.storage = VacationDocumentStorage()
    
    def test_store_document(self):
        """Testa armazenamento de documento"""
        pdf_content = b'%PDF-1.4\nFake PDF content for testing'
        
        document = self.storage.store_document(
            approval=self.approval,
            document_type='aviso',
            pdf_content=pdf_content,
            generated_by=self.manager_user
        )
        
        self.assertIsInstance(document, VacationDocument)
        self.assertEqual(document.vacation_approval, self.approval)
        self.assertEqual(document.document_type, 'aviso')
        self.assertEqual(document.generated_by, self.manager_user)
        self.assertEqual(document.file_size, len(pdf_content))
        self.assertEqual(document.status, 'gerado')
    
    def test_retrieve_document(self):
        """Testa recuperação de documento"""
        pdf_content = b'%PDF-1.4\nFake PDF content for testing'
        
        # Armazenar documento
        document = self.storage.store_document(
            approval=self.approval,
            document_type='recibo',
            pdf_content=pdf_content,
            generated_by=self.manager_user
        )
        
        # Recuperar documento
        retrieved_content = self.storage.retrieve_document(document, self.user)
        
        self.assertEqual(retrieved_content, pdf_content)
        
        # Verificar se o acesso foi registrado
        document.refresh_from_db()
        self.assertEqual(document.access_count, 1)
        self.assertEqual(document.last_accessed_by, self.user)
    
    def test_document_integrity_verification(self):
        """Testa verificação de integridade do documento"""
        pdf_content = b'%PDF-1.4\nFake PDF content for testing'
        
        # Calcular hash correto
        import hashlib
        correct_hash = hashlib.sha256(pdf_content).hexdigest()
        
        # Verificar integridade
        self.assertTrue(
            self.storage._verify_file_integrity(pdf_content, correct_hash)
        )
        
        # Verificar com hash incorreto
        wrong_hash = 'wrong_hash'
        self.assertFalse(
            self.storage._verify_file_integrity(pdf_content, wrong_hash)
        )
    
    def test_document_signing(self):
        """Testa assinatura digital de documento"""
        pdf_content = b'%PDF-1.4\nFake PDF content for testing'
        
        document = self.storage.store_document(
            approval=self.approval,
            document_type='comunicacao',
            pdf_content=pdf_content,
            generated_by=self.manager_user
        )
        
        # Assinar documento
        signature_hash = 'fake_signature_hash_for_testing'
        document.sign_document(self.manager_user, signature_hash)
        
        self.assertTrue(document.is_signed)
        self.assertEqual(document.signed_by, self.manager_user)
        self.assertEqual(document.digital_signature, signature_hash)
        self.assertEqual(document.status, 'assinado')
    
    def test_get_storage_stats(self):
        """Testa estatísticas de armazenamento"""
        pdf_content = b'%PDF-1.4\nFake PDF content for testing'
        
        # Armazenar alguns documentos
        for doc_type in ['aviso', 'recibo', 'comunicacao']:
            self.storage.store_document(
                approval=self.approval,
                document_type=doc_type,
                pdf_content=pdf_content,
                generated_by=self.manager_user
            )
        
        stats = self.storage.get_storage_stats()
        
        self.assertEqual(stats['total_documents'], 3)
        self.assertEqual(stats['total_size_bytes'], len(pdf_content) * 3)
        self.assertIn('by_type', stats)
        self.assertIn('by_status', stats)


class VacationDocumentModelTestCase(TestCase):
    """Testes para o modelo VacationDocument"""
    
    def setUp(self):
        """Configuração inicial dos testes"""
        self.user = User.objects.create_user(
            username='testuser_docmodel',
            email='test_docmodel@example.com',
            password='testpass123'
        )
        
        self.manager_user = User.objects.create_user(
            username='manager_docmodel',
            email='manager_docmodel@example.com',
            password='testpass123'
        )
        
        # O UserProfile é criado automaticamente pelo signal
        self.user_profile = self.user.profile
        self.user_profile.employee_code = 'EMP_DOCMODEL_001'
        self.user_profile.profile_type = 'colaborador'
        self.user_profile.save()
        
        self.employee = Employee.objects.create(
            user_profile=self.user_profile,
            employee_code='EMP_DOCMODEL_001',
            full_name='Marcos Silva DocModel',
            cpf='101.101.101-01',
            pis='101.10101.01-0',
            birth_date=date(1990, 1, 1),
            gender='M',
            marital_status='solteiro',
            email='marcos_docmodel@example.com',
            phone='11999999999',
            hire_date=date(2023, 1, 1),
            base_salary=Decimal('3000.00'),
            department='TI',
            position='Desenvolvedor'
        )
        
        future_expiry = timezone.now().date() + timedelta(days=365)
        self.vacation_period = VacationPeriod.objects.create(
            employee=self.employee,
            reference_date=date(2023, 1, 1),
            start_date=date(2023, 1, 1),
            end_date=date(2023, 12, 31),
            expiry_date=future_expiry
        )
        
        # Criar e aprovar solicitação de férias
        start_date = timezone.now().date() + timedelta(days=30)
        self.vacation_request = VacationService.create_vacation_request(
            employee=self.employee,
            start_date=start_date,
            days_requested=15,
            reason='Descanso',
            created_by=self.user
        )
        
        self.approval = VacationService.approve_vacation_request(
            vacation_request=self.vacation_request,
            approved_by=self.manager_user,
            comments='Aprovado conforme solicitado'
        )
    
    def test_create_vacation_document(self):
        """Testa criação de documento de férias"""
        document = VacationDocument.objects.create(
            vacation_approval=self.approval,
            document_type='aviso',
            file_name='aviso_ferias_test.pdf',
            file_path='vacation_documents/2024/01/EMP_DOCMODEL_001/aviso_ferias_test.pdf',
            file_size=1024,
            file_hash='fake_hash_for_testing',
            generated_by=self.manager_user
        )
        
        self.assertEqual(document.vacation_approval, self.approval)
        self.assertEqual(document.document_type, 'aviso')
        self.assertEqual(document.status, 'gerado')
        self.assertEqual(document.generated_by, self.manager_user)
        self.assertFalse(document.is_signed)
    
    def test_record_document_access(self):
        """Testa registro de acesso ao documento"""
        document = VacationDocument.objects.create(
            vacation_approval=self.approval,
            document_type='recibo',
            file_name='recibo_ferias_test.pdf',
            file_path='vacation_documents/2024/01/EMP_DOCMODEL_001/recibo_ferias_test.pdf',
            file_size=1024,
            file_hash='fake_hash_for_testing',
            generated_by=self.manager_user
        )
        
        # Registrar acesso
        document.record_access(self.user)
        
        self.assertEqual(document.access_count, 1)
        self.assertEqual(document.last_accessed_by, self.user)
        self.assertIsNotNone(document.last_accessed_at)
    
    def test_document_file_size_mb_property(self):
        """Testa propriedade de tamanho em MB"""
        document = VacationDocument.objects.create(
            vacation_approval=self.approval,
            document_type='bundle',
            file_name='bundle_ferias_test.pdf',
            file_path='vacation_documents/2024/01/EMP_DOCMODEL_001/bundle_ferias_test.pdf',
            file_size=2048000,  # 2MB em bytes
            file_hash='fake_hash_for_testing',
            generated_by=self.manager_user
        )
        
        self.assertEqual(document.file_size_mb, 1.95)  # 2048000 / (1024*1024) ≈ 1.95