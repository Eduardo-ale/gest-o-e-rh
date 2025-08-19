"""
Testes para o módulo de admissão
"""
from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from datetime import date, timedelta
from decimal import Decimal
import json

from .models import HiringProcess, DocumentChecklist, Contract, OnboardingTask
# from .services import HiringService, DocumentChecklistService
from .validators import DocumentValidator


class DocumentValidatorTest(TestCase):
    """Testes para validador de documentos"""
    
    def setUp(self):
        self.validator = DocumentValidator()
    
    def test_validate_cpf_valid(self):
        """Testa validação de CPF válido"""
        valid_cpfs = ['123.456.789-09', '12345678909']
        for cpf in valid_cpfs:
            self.assertTrue(self.validator.validate_cpf(cpf))
    
    def test_validate_cpf_invalid(self):
        """Testa validação de CPF inválido"""
        invalid_cpfs = ['123.456.789-00', '111.111.111-11', '12345678900']
        for cpf in invalid_cpfs:
            self.assertFalse(self.validator.validate_cpf(cpf))
    
    def test_validate_pis_valid(self):
        """Testa validação de PIS válido"""
        # PIS válido: 170.33259.77-5
        self.assertTrue(self.validator.validate_pis('170.33259.77-5'))
        self.assertTrue(self.validator.validate_pis('17033259775'))
    
    def test_validate_pis_invalid(self):
        """Testa validação de PIS inválido"""
        invalid_pis = ['170.33259.77-0', '12345678901']
        for pis in invalid_pis:
            self.assertFalse(self.validator.validate_pis(pis))
    
    def test_validate_bank_account_valid(self):
        """Testa validação de dados bancários válidos"""
        bank_data = {
            'bank_code': '001',
            'agency': '1234',
            'account': '567890',
            'account_type': 'corrente'
        }
        is_valid, error = self.validator.validate_bank_account(bank_data)
        self.assertTrue(is_valid)
        self.assertIsNone(error)
    
    def test_validate_bank_account_invalid(self):
        """Testa validação de dados bancários inválidos"""
        # Dados incompletos
        bank_data = {
            'bank_code': '001',
            'agency': '1234'
        }
        is_valid, error = self.validator.validate_bank_account(bank_data)
        self.assertFalse(is_valid)
        self.assertIsNotNone(error)
    
    def test_validate_email_format(self):
        """Testa validação de formato de email"""
        self.assertTrue(self.validator.validate_email_format('test@example.com'))
        self.assertFalse(self.validator.validate_email_format('invalid-email'))
    
    def test_validate_phone(self):
        """Testa validação de telefone"""
        valid_phones = ['11987654321', '1133334444']
        invalid_phones = ['123456789', '21987654321']  # DDD inválido
        
        for phone in valid_phones:
            self.assertTrue(self.validator.validate_phone(phone))
        
        for phone in invalid_phones:
            self.assertFalse(self.validator.validate_phone(phone))
    
    def test_validate_birth_date(self):
        """Testa validação de data de nascimento"""
        # Data válida (25 anos)
        valid_date = date.today() - timedelta(days=25*365)
        is_valid, error = self.validator.validate_birth_date(valid_date)
        self.assertTrue(is_valid)
        
        # Data futura (inválida)
        future_date = date.today() + timedelta(days=1)
        is_valid, error = self.validator.validate_birth_date(future_date)
        self.assertFalse(is_valid)
        self.assertIsNotNone(error)
    
    def test_validate_salary(self):
        """Testa validação de salário"""
        # Salário válido
        is_valid, error = self.validator.validate_salary(2000.00)
        self.assertTrue(is_valid)
        
        # Salário abaixo do mínimo
        is_valid, error = self.validator.validate_salary(1000.00)
        self.assertFalse(is_valid)
        self.assertIsNotNone(error)


class HiringProcessModelTest(TestCase):
    """Testes para modelo HiringProcess"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.hiring_process = HiringProcess.objects.create(
            employee_code='EMP24001',
            full_name='João Silva',
            cpf='123.456.789-09',
            pis='170.33259.77-5',
            birth_date=date(1990, 1, 1),
            email='joao@example.com',
            phone='11987654321',
            address={'street': 'Rua A', 'number': '123'},
            hire_date=date.today(),
            base_salary=Decimal('3000.00'),
            department='TI',
            position='Desenvolvedor',
            work_schedule='8h',
            bank_details={
                'bank_code': '001',
                'agency': '1234',
                'account': '567890',
                'account_type': 'corrente'
            },
            created_by=self.user
        )
    
    def test_hiring_process_creation(self):
        """Testa criação de processo de contratação"""
        self.assertEqual(self.hiring_process.full_name, 'João Silva')
        self.assertEqual(self.hiring_process.status, 'iniciado')
        self.assertFalse(self.hiring_process.is_completed)
    
    def test_hiring_process_str(self):
        """Testa representação string do processo"""
        expected = f"{self.hiring_process.full_name} - {self.hiring_process.employee_code}"
        self.assertEqual(str(self.hiring_process), expected)
    
    def test_completion_percentage_without_checklist(self):
        """Testa porcentagem de conclusão sem checklist"""
        self.assertEqual(self.hiring_process.completion_percentage, 0)


class DocumentChecklistModelTest(TestCase):
    """Testes para modelo DocumentChecklist"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.hiring_process = HiringProcess.objects.create(
            employee_code='EMP24001',
            full_name='João Silva',
            cpf='123.456.789-09',
            pis='170.33259.77-5',
            birth_date=date(1990, 1, 1),
            email='joao@example.com',
            phone='11987654321',
            address={},
            hire_date=date.today(),
            base_salary=Decimal('3000.00'),
            department='TI',
            position='Desenvolvedor',
            bank_details={},
            created_by=self.user
        )
        
        self.checklist = DocumentChecklist.objects.create(
            hiring_process=self.hiring_process
        )
    
    def test_checklist_creation(self):
        """Testa criação de checklist"""
        self.assertEqual(self.checklist.hiring_process, self.hiring_process)
        self.assertEqual(self.checklist.completion_percentage, 0)
    
    def test_completion_percentage_calculation(self):
        """Testa cálculo de porcentagem de conclusão"""
        # Marcar alguns documentos como coletados
        self.checklist.rg_copy = True
        self.checklist.cpf_copy = True
        self.checklist.birth_certificate = True
        self.checklist.save()
        
        # 3 de 12 documentos = 25%
        self.assertEqual(self.checklist.completion_percentage, 25)
    
    def test_missing_documents(self):
        """Testa lista de documentos faltantes"""
        self.checklist.rg_copy = True
        self.checklist.save()
        
        missing = self.checklist.missing_documents
        self.assertNotIn('Cópia do RG', missing)
        self.assertIn('Cópia do CPF', missing)


class HiringServiceTest(TestCase):
    """Testes para serviço de contratação"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.service = HiringService()
        
        self.employee_data = {
            'full_name': 'Maria Santos',
            'cpf': '123.456.789-09',
            'pis': '170.33259.77-5',
            'birth_date': date(1985, 5, 15),
            'email': 'maria@example.com',
            'phone': '11987654321',
            'address': {
                'street': 'Rua B',
                'number': '456',
                'city': 'São Paulo',
                'state': 'SP'
            },
            'hire_date': date.today() + timedelta(days=7),
            'base_salary': Decimal('4500.00'),
            'department': 'Marketing',
            'position': 'Analista',
            'work_schedule': '8h',
            'bank_details': {
                'bank_code': '341',
                'agency': '5678',
                'account': '123456',
                'account_type': 'corrente'
            },
            'notes': 'Contratação urgente'
        }
    
    def test_create_hiring_process_success(self):
        """Testa criação bem-sucedida de processo"""
        process = self.service.create_hiring_process(self.employee_data, self.user)
        
        self.assertIsInstance(process, HiringProcess)
        self.assertEqual(process.full_name, 'Maria Santos')
        self.assertEqual(process.status, 'iniciado')
        self.assertTrue(process.employee_code.startswith('EMP'))
        
        # Verificar se checklist foi criado
        self.assertTrue(process.document_checklist.exists())
        
        # Verificar se tarefas de integração foram criadas
        self.assertTrue(process.onboarding_tasks.exists())
    
    def test_create_hiring_process_invalid_data(self):
        """Testa criação com dados inválidos"""
        invalid_data = self.employee_data.copy()
        invalid_data['cpf'] = '123.456.789-00'  # CPF inválido
        
        with self.assertRaises(Exception):
            self.service.create_hiring_process(invalid_data, self.user)
    
    def test_validate_documents(self):
        """Testa validação de documentos"""
        process = self.service.create_hiring_process(self.employee_data, self.user)
        result = self.service.validate_documents(process)
        
        self.assertIn('is_valid', result)
        self.assertIn('errors', result)
        self.assertIn('checklist_completion', result)
    
    def test_generate_contract(self):
        """Testa geração de contrato"""
        process = self.service.create_hiring_process(self.employee_data, self.user)
        process.status = 'validacao'
        process.save()
        
        contract = self.service.generate_contract(process)
        
        self.assertIsInstance(contract, Contract)
        self.assertEqual(contract.hiring_process, process)
        self.assertTrue(contract.contract_number.startswith('CONT'))
        self.assertEqual(process.status, 'contrato_gerado')
    
    def test_get_process_status(self):
        """Testa obtenção de status do processo"""
        process = self.service.create_hiring_process(self.employee_data, self.user)
        status_info = self.service.get_process_status(process)
        
        self.assertIn('process_id', status_info)
        self.assertIn('employee_name', status_info)
        self.assertIn('current_status', status_info)
        self.assertIn('completion_percentage', status_info)
        self.assertIn('checklist', status_info)
        self.assertIn('onboarding_tasks', status_info)


class DocumentChecklistServiceTest(TestCase):
    """Testes para serviço de checklist"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.hiring_process = HiringProcess.objects.create(
            employee_code='EMP24001',
            full_name='João Silva',
            cpf='123.456.789-09',
            pis='170.33259.77-5',
            birth_date=date(1990, 1, 1),
            email='joao@example.com',
            phone='11987654321',
            address={},
            hire_date=date.today(),
            base_salary=Decimal('3000.00'),
            department='TI',
            position='Desenvolvedor',
            bank_details={},
            created_by=self.user
        )
        
        self.checklist = DocumentChecklist.objects.create(
            hiring_process=self.hiring_process
        )
        
        self.service = DocumentChecklistService()
    
    def test_update_document_status(self):
        """Testa atualização de status de documento"""
        updated_checklist = self.service.update_document_status(
            self.checklist, 'rg_copy', True
        )
        
        self.assertTrue(updated_checklist.rg_copy)
    
    def test_get_missing_documents_report(self):
        """Testa geração de relatório de documentos faltantes"""
        report = self.service.get_missing_documents_report()
        
        self.assertIn('total_processes', report)
        self.assertIn('processes_with_missing_docs', report)
        self.assertIn('most_missing_documents', report)
        self.assertIn('processes_details', report)


class HiringProcessViewTest(TestCase):
    """Testes para views do processo de contratação"""
    
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        # Criar permissões necessárias
        from django.contrib.auth.models import Permission
        from django.contrib.contenttypes.models import ContentType
        
        content_type = ContentType.objects.get_for_model(HiringProcess)
        permission = Permission.objects.get(
            codename='view_hiringprocess',
            content_type=content_type
        )
        self.user.user_permissions.add(permission)
        
        self.hiring_process = HiringProcess.objects.create(
            employee_code='EMP24001',
            full_name='João Silva',
            cpf='123.456.789-09',
            pis='170.33259.77-5',
            birth_date=date(1990, 1, 1),
            email='joao@example.com',
            phone='11987654321',
            address={},
            hire_date=date.today(),
            base_salary=Decimal('3000.00'),
            department='TI',
            position='Desenvolvedor',
            bank_details={},
            created_by=self.user
        )
    
    def test_hiring_process_list_view(self):
        """Testa view de listagem de processos"""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(reverse('admissao:hiring_process_list'))
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'João Silva')
    
    def test_hiring_process_detail_view(self):
        """Testa view de detalhes do processo"""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(
            reverse('admissao:hiring_process_detail', 
                   kwargs={'process_id': self.hiring_process.id})
        )
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'João Silva')
    
    def test_update_document_checklist_ajax(self):
        """Testa atualização de checklist via AJAX"""
        checklist = DocumentChecklist.objects.create(
            hiring_process=self.hiring_process
        )
        
        self.client.login(username='testuser', password='testpass123')
        
        data = {
            'document_field': 'rg_copy',
            'status': True
        }
        
        response = self.client.post(
            reverse('admissao:update_document_checklist',
                   kwargs={'process_id': self.hiring_process.id}),
            data=json.dumps(data),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        
        # Verificar se documento foi atualizado
        checklist.refresh_from_db()
        self.assertTrue(checklist.rg_copy)


class ContractModelTest(TestCase):
    """Testes para modelo Contract"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.hiring_process = HiringProcess.objects.create(
            employee_code='EMP24001',
            full_name='João Silva',
            cpf='123.456.789-09',
            pis='170.33259.77-5',
            birth_date=date(1990, 1, 1),
            email='joao@example.com',
            phone='11987654321',
            address={},
            hire_date=date.today(),
            base_salary=Decimal('3000.00'),
            department='TI',
            position='Desenvolvedor',
            bank_details={},
            created_by=self.user
        )
        
        self.contract = Contract.objects.create(
            hiring_process=self.hiring_process,
            contract_number='CONT24001',
            contract_type='clt',
            start_date=date.today(),
            salary=Decimal('3000.00'),
            work_hours='8h',
            probation_period=90
        )
    
    def test_contract_creation(self):
        """Testa criação de contrato"""
        self.assertEqual(self.contract.hiring_process, self.hiring_process)
        self.assertEqual(self.contract.contract_type, 'clt')
        self.assertFalse(self.contract.is_fully_signed)
    
    def test_days_until_probation_end(self):
        """Testa cálculo de dias até fim da experiência"""
        days = self.contract.days_until_probation_end
        self.assertEqual(days, 90)
    
    def test_is_fully_signed(self):
        """Testa verificação de assinatura completa"""
        self.assertFalse(self.contract.is_fully_signed)
        
        # Assinar contrato
        self.contract.employee_signature_date = timezone.now()
        self.contract.company_signature_date = timezone.now()
        self.contract.save()
        
        self.assertTrue(self.contract.is_fully_signed)


class OnboardingTaskModelTest(TestCase):
    """Testes para modelo OnboardingTask"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.hiring_process = HiringProcess.objects.create(
            employee_code='EMP24001',
            full_name='João Silva',
            cpf='123.456.789-09',
            pis='170.33259.77-5',
            birth_date=date(1990, 1, 1),
            email='joao@example.com',
            phone='11987654321',
            address={},
            hire_date=date.today(),
            base_salary=Decimal('3000.00'),
            department='TI',
            position='Desenvolvedor',
            bank_details={},
            created_by=self.user
        )
        
        self.task = OnboardingTask.objects.create(
            hiring_process=self.hiring_process,
            title='Configurar acesso ao sistema',
            description='Criar usuário no sistema',
            task_type='sistema',
            assigned_to=self.user,
            due_date=date.today() + timedelta(days=1),
            priority=1
        )
    
    def test_task_creation(self):
        """Testa criação de tarefa"""
        self.assertEqual(self.task.title, 'Configurar acesso ao sistema')
        self.assertEqual(self.task.status, 'pendente')
        self.assertFalse(self.task.is_overdue)
    
    def test_is_overdue(self):
        """Testa verificação de atraso"""
        # Tarefa com data passada
        overdue_task = OnboardingTask.objects.create(
            hiring_process=self.hiring_process,
            title='Tarefa atrasada',
            description='Descrição',
            task_type='sistema',
            assigned_to=self.user,
            due_date=date.today() - timedelta(days=1),
            priority=1
        )
        
        self.assertTrue(overdue_task.is_overdue)


class InteractiveChecklistTest(TestCase):
    """Testes para checklist interativo"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.hiring_process = HiringProcess.objects.create(
            employee_code='EMP24001',
            full_name='João Silva',
            cpf='123.456.789-09',
            pis='170.33259.77-5',
            birth_date=date(1990, 1, 1),
            email='joao@example.com',
            phone='11987654321',
            address={},
            hire_date=date.today(),
            base_salary=Decimal('3000.00'),
            department='TI',
            position='Desenvolvedor',
            bank_details={},
            created_by=self.user
        )
        
        self.checklist = DocumentChecklist.objects.create(
            hiring_process=self.hiring_process
        )
        
        self.service = DocumentChecklistService()
    
    def test_get_interactive_checklist(self):
        """Testa geração de checklist interativo"""
        interactive_data = self.service.get_interactive_checklist(self.checklist)
        
        self.assertIn('checklist_id', interactive_data)
        self.assertIn('hiring_process', interactive_data)
        self.assertIn('overall_completion', interactive_data)
        self.assertIn('categories', interactive_data)
        
        # Verificar categorias
        categories = interactive_data['categories']
        self.assertIn('pessoais', categories)
        self.assertIn('trabalhistas', categories)
        self.assertIn('outros', categories)
        self.assertIn('familiares', categories)
        
        # Verificar estrutura de categoria
        pessoais = categories['pessoais']
        self.assertIn('title', pessoais)
        self.assertIn('icon', pessoais)
        self.assertIn('documents', pessoais)
        self.assertIn('stats', pessoais)
    
    def test_update_document_with_user_log(self):
        """Testa atualização de documento com log de usuário"""
        updated_checklist = self.service.update_document_status(
            self.checklist, 'rg_copy', True, self.user
        )
        
        self.assertTrue(updated_checklist.rg_copy)
        
        # Verificar se log foi criado
        from authentication.models import AuditLog
        logs = AuditLog.objects.filter(
            user=self.user,
            model_name='documentchecklist'
        )
        self.assertTrue(logs.exists())


class IntegrationTest(TestCase):
    """Testes de integração entre módulos"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.service = HiringService()
        
        self.employee_data = {
            'full_name': 'Ana Costa',
            'cpf': '987.654.321-00',
            'pis': '170.33259.77-5',
            'birth_date': date(1988, 3, 20),
            'email': 'ana@example.com',
            'phone': '11987654321',
            'address': {
                'street': 'Rua C',
                'number': '789',
                'city': 'São Paulo',
                'state': 'SP'
            },
            'hire_date': date.today(),
            'base_salary': Decimal('5000.00'),
            'department': 'Vendas',
            'position': 'Gerente',
            'work_schedule': '8h',
            'bank_details': {
                'bank_code': '001',
                'agency': '1234',
                'account': '567890',
                'account_type': 'corrente'
            }
        }
    
    def test_complete_integration_flow(self):
        """Testa fluxo completo de integração"""
        # Criar processo
        process = self.service.create_hiring_process(self.employee_data, self.user)
        
        # Completar checklist
        checklist = process.document_checklist.first()
        checklist.rg_copy = True
        checklist.cpf_copy = True
        checklist.birth_certificate = True
        checklist.proof_of_address = True
        checklist.photo_3x4 = True
        checklist.work_card = True
        checklist.pis_card = True
        checklist.voter_registration = True
        checklist.military_certificate = True
        checklist.bank_account_proof = True
        checklist.medical_exam = True
        checklist.education_certificate = True
        checklist.save()
        
        # Gerar contrato
        process.status = 'validacao'
        process.save()
        contract = self.service.generate_contract(process)
        
        # Assinar contrato
        contract.employee_signature_date = timezone.now()
        contract.company_signature_date = timezone.now()
        contract.signed_by_company = self.user
        contract.status = 'finalizado'
        contract.save()
        
        # Completar tarefas de integração
        for task in process.onboarding_tasks.all():
            task.status = 'concluida'
            task.completed_date = timezone.now()
            task.save()
        
        # Finalizar processo
        success = self.service.complete_onboarding(process)
        
        self.assertTrue(success)
        self.assertEqual(process.status, 'finalizado')
        
        # Verificar se colaborador foi criado no módulo de autenticação
        from authentication.models import Employee
        employee = Employee.objects.filter(employee_code=process.employee_code).first()
        self.assertIsNotNone(employee)
        self.assertEqual(employee.full_name, process.full_name)


class AdvancedValidationTest(TestCase):
    """Testes avançados de validação"""
    
    def setUp(self):
        self.validator = DocumentValidator()
    
    def test_validate_complete_data_comprehensive(self):
        """Testa validação completa de dados com vários cenários"""
        # Dados válidos
        valid_data = {
            'cpf': '123.456.789-09',
            'pis': '170.33259.77-5',
            'email': 'test@example.com',
            'phone': '11987654321',
            'birth_date': date(1990, 1, 1),
            'base_salary': Decimal('3000.00'),
            'position': 'Desenvolvedor',
            'bank_details': {
                'bank_code': '001',
                'agency': '1234',
                'account': '567890',
                'account_type': 'corrente'
            }
        }
        
        is_valid, errors = self.validator.validate_complete_data(valid_data)
        self.assertTrue(is_valid)
        self.assertEqual(len(errors), 0)
        
        # Dados inválidos - múltiplos erros
        invalid_data = {
            'cpf': '123.456.789-00',  # CPF inválido
            'pis': '170.33259.77-0',  # PIS inválido
            'email': 'invalid-email',  # Email inválido
            'phone': '123456789',  # Telefone inválido
            'birth_date': date.today() + timedelta(days=1),  # Data futura
            'base_salary': Decimal('500.00'),  # Salário abaixo do mínimo
            'bank_details': {
                'bank_code': '1',  # Código inválido
                'agency': '12'  # Agência muito curta
            }
        }
        
        is_valid, errors = self.validator.validate_complete_data(invalid_data)
        self.assertFalse(is_valid)
        self.assertGreater(len(errors), 5)  # Deve ter vários erros
    
    def test_cep_validation_with_api(self):
        """Testa validação de CEP com API externa"""
        # CEP válido
        is_valid, address_data = self.validator.validate_cep('01310-100')
        self.assertTrue(is_valid)
        
        # CEP inválido
        is_valid, address_data = self.validator.validate_cep('00000-000')
        self.assertFalse(is_valid)
        
        # CEP com formato inválido
        is_valid, address_data = self.validator.validate_cep('123')
        self.assertFalse(is_valid)


class PerformanceTest(TestCase):
    """Testes de performance"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
    
    def test_bulk_process_creation(self):
        """Testa criação em massa de processos"""
        import time
        
        service = HiringService()
        start_time = time.time()
        
        # Criar 10 processos
        for i in range(10):
            employee_data = {
                'full_name': f'Funcionário {i}',
                'cpf': f'123.456.789-{i:02d}',
                'pis': f'170.33259.77-{i}',
                'birth_date': date(1990, 1, 1),
                'email': f'funcionario{i}@example.com',
                'phone': f'1198765432{i}',
                'address': {},
                'hire_date': date.today(),
                'base_salary': Decimal('3000.00'),
                'department': 'TI',
                'position': 'Desenvolvedor',
                'work_schedule': '8h',
                'bank_details': {
                    'bank_code': '001',
                    'agency': '1234',
                    'account': f'56789{i}',
                    'account_type': 'corrente'
                }
            }
            
            try:
                service.create_hiring_process(employee_data, self.user)
            except Exception:
                pass  # Ignorar erros de CPF duplicado nos testes
        
        end_time = time.time()
        execution_time = end_time - start_time
        
        # Deve executar em menos de 10 segundos
        self.assertLess(execution_time, 10.0)
        
        # Verificar se pelo menos alguns processos foram criados
        self.assertGreater(HiringProcess.objects.count(), 0)
