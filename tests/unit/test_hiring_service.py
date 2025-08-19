"""
Testes unitários para o serviço de admissão
"""
import pytest
from unittest.mock import Mock, patch
from datetime import date

from admissao.services import HiringService
from admissao.validators import DocumentValidator
from admissao.models import HiringProcess
from tests.factories import HiringProcessFactory, UserFactory


@pytest.mark.unit
class TestDocumentValidator:
    """Testes para DocumentValidator"""
    
    def setup_method(self):
        """Setup para cada teste"""
        self.validator = DocumentValidator()
    
    def test_validate_cpf_valid(self):
        """Testa validação de CPF válido"""
        valid_cpf = "11144477735"  # CPF válido
        
        is_valid = self.validator.validate_cpf(valid_cpf)
        
        assert is_valid is True
    
    def test_validate_cpf_invalid(self):
        """Testa validação de CPF inválido"""
        invalid_cpf = "12345678901"  # CPF inválido
        
        is_valid = self.validator.validate_cpf(invalid_cpf)
        
        assert is_valid is False
    
    def test_validate_cpf_invalid_format(self):
        """Testa validação de CPF com formato inválido"""
        invalid_format = "123.456.789-01"  # Com pontuação
        
        is_valid = self.validator.validate_cpf(invalid_format)
        
        assert is_valid is False
    
    def test_validate_pis_valid(self):
        """Testa validação de PIS válido"""
        valid_pis = "12345678901"
        
        with patch('admissao.validators.calculate_pis_digit', return_value=True):
            is_valid = self.validator.validate_pis(valid_pis)
            
            assert is_valid is True
    
    def test_validate_pis_invalid(self):
        """Testa validação de PIS inválido"""
        invalid_pis = "12345678900"
        
        with patch('admissao.validators.calculate_pis_digit', return_value=False):
            is_valid = self.validator.validate_pis(invalid_pis)
            
            assert is_valid is False
    
    def test_validate_bank_account_valid(self):
        """Testa validação de conta bancária válida"""
        account_data = {
            'bank_code': '001',
            'agency': '1234',
            'account': '12345',
            'account_type': 'corrente'
        }
        
        with patch('sistema_rh.integrations.banking_client.BankingClient.validate_account', return_value=True):
            is_valid = self.validator.validate_bank_account(account_data)
            
            assert is_valid is True
    
    def test_validate_bank_account_invalid(self):
        """Testa validação de conta bancária inválida"""
        account_data = {
            'bank_code': '999',
            'agency': '0000',
            'account': '00000',
            'account_type': 'corrente'
        }
        
        with patch('sistema_rh.integrations.banking_client.BankingClient.validate_account', return_value=False):
            is_valid = self.validator.validate_bank_account(account_data)
            
            assert is_valid is False
    
    @pytest.mark.django_db
    def test_check_document_completeness_complete(self):
        """Testa verificação de completude - documentos completos"""
        process = HiringProcessFactory(
            documents_checklist={
                'cpf': True,
                'rg': True,
                'ctps': True,
                'pis': True,
                'titulo_eleitor': True,
                'certificado_reservista': True,
                'comprovante_residencia': True,
                'foto_3x4': True,
                'diploma': True,
                'certidao_nascimento': True
            }
        )
        
        status = self.validator.check_document_completeness(process)
        
        assert status['is_complete'] is True
        assert status['completion_percentage'] == 100
        assert len(status['missing_documents']) == 0
    
    @pytest.mark.django_db
    def test_check_document_completeness_incomplete(self):
        """Testa verificação de completude - documentos incompletos"""
        process = HiringProcessFactory(
            documents_checklist={
                'cpf': True,
                'rg': True,
                'ctps': False,
                'pis': False,
                'titulo_eleitor': True,
                'certificado_reservista': False,
                'comprovante_residencia': True,
                'foto_3x4': False,
                'diploma': True,
                'certidao_nascimento': True
            }
        )
        
        status = self.validator.check_document_completeness(process)
        
        assert status['is_complete'] is False
        assert status['completion_percentage'] == 60  # 6 de 10 documentos
        assert len(status['missing_documents']) == 4


@pytest.mark.unit
class TestHiringService:
    """Testes para HiringService"""
    
    def setup_method(self):
        """Setup para cada teste"""
        self.hiring_service = HiringService()
    
    @pytest.mark.django_db
    def test_create_hiring_process(self):
        """Testa criação de processo de contratação"""
        user = UserFactory()
        employee_data = {
            'candidate_name': 'João Silva',
            'candidate_email': 'joao@email.com',
            'candidate_phone': '11999999999',
            'candidate_cpf': '12345678901',
            'position': 'Desenvolvedor',
            'department': 'TI',
            'salary_offer': 5000.00,
            'start_date': date.today()
        }
        
        process = self.hiring_service.create_hiring_process(employee_data, user)
        
        assert process.candidate_name == 'João Silva'
        assert process.position == 'Desenvolvedor'
        assert process.status == 'in_progress'
        assert process.created_by == user
    
    @pytest.mark.django_db
    def test_validate_documents_all_valid(self):
        """Testa validação de documentos - todos válidos"""
        process = HiringProcessFactory()
        
        with patch.object(self.hiring_service.validator, 'validate_cpf', return_value=True), \
             patch.object(self.hiring_service.validator, 'validate_pis', return_value=True), \
             patch.object(self.hiring_service.validator, 'validate_bank_account', return_value=True):
            
            result = self.hiring_service.validate_documents(process)
            
            assert result['is_valid'] is True
            assert len(result['errors']) == 0
    
    @pytest.mark.django_db
    def test_validate_documents_with_errors(self):
        """Testa validação de documentos - com erros"""
        process = HiringProcessFactory()
        
        with patch.object(self.hiring_service.validator, 'validate_cpf', return_value=False), \
             patch.object(self.hiring_service.validator, 'validate_pis', return_value=True), \
             patch.object(self.hiring_service.validator, 'validate_bank_account', return_value=False):
            
            result = self.hiring_service.validate_documents(process)
            
            assert result['is_valid'] is False
            assert 'cpf' in result['errors']
            assert 'bank_account' in result['errors']
    
    @pytest.mark.django_db
    def test_generate_contract(self):
        """Testa geração de contrato"""
        process = HiringProcessFactory()
        
        with patch('admissao.services.ContractGenerator.generate') as mock_gen:
            mock_gen.return_value = {
                'contract_pdf': b'PDF content',
                'contract_number': 'CONT-2023-001'
            }
            
            contract = self.hiring_service.generate_contract(process)
            
            assert contract['contract_pdf'] is not None
            assert contract['contract_number'] is not None
            mock_gen.assert_called_once_with(process)
    
    @pytest.mark.django_db
    def test_complete_onboarding_success(self):
        """Testa conclusão de onboarding - sucesso"""
        process = HiringProcessFactory(
            documents_checklist={doc: True for doc in [
                'cpf', 'rg', 'ctps', 'pis', 'titulo_eleitor',
                'certificado_reservista', 'comprovante_residencia',
                'foto_3x4', 'diploma', 'certidao_nascimento'
            ]},
            contract_signed=True
        )
        
        with patch('authentication.models.Employee.objects.create') as mock_create:
            mock_create.return_value = Mock(id=1, employee_code='EMP001')
            
            employee = self.hiring_service.complete_onboarding(process)
            
            assert employee is not None
            assert process.status == 'completed'
            assert process.onboarding_completed is True
    
    @pytest.mark.django_db
    def test_complete_onboarding_incomplete_documents(self):
        """Testa conclusão de onboarding - documentos incompletos"""
        process = HiringProcessFactory(
            documents_checklist={'cpf': True, 'rg': False},
            contract_signed=False
        )
        
        with pytest.raises(ValueError, match="Documentos incompletos"):
            self.hiring_service.complete_onboarding(process)
    
    @pytest.mark.django_db
    def test_update_document_status(self):
        """Testa atualização de status de documento"""
        process = HiringProcessFactory()
        
        updated_process = self.hiring_service.update_document_status(
            process, 'cpf', True
        )
        
        assert updated_process.documents_checklist['cpf'] is True
    
    @pytest.mark.django_db
    def test_send_welcome_email(self):
        """Testa envio de email de boas-vindas"""
        process = HiringProcessFactory()
        
        with patch('admissao.services.EmailService.send_welcome_email') as mock_send:
            mock_send.return_value = True
            
            result = self.hiring_service.send_welcome_email(process)
            
            assert result is True
            mock_send.assert_called_once_with(process)
    
    @pytest.mark.django_db
    def test_schedule_first_day_activities(self):
        """Testa agendamento de atividades do primeiro dia"""
        process = HiringProcessFactory()
        
        activities = self.hiring_service.schedule_first_day_activities(process)
        
        assert len(activities) > 0
        assert any('apresentação' in activity.lower() for activity in activities)
        assert any('sistema' in activity.lower() for activity in activities)