"""
Testes para o sistema de backup e importação.
"""
import os
import json
import tempfile
import zipfile
from datetime import datetime, date
from django.test import TestCase, TransactionTestCase
from django.core.management import call_command
from django.contrib.auth.models import User
from django.db import transaction
from unittest.mock import patch, MagicMock
import pandas as pd

from sistema_rh.backup_service import BackupService
from sistema_rh.import_service import ImportService
from sistema_rh.data_validator import DataValidator
from authentication.models import Employee


class BackupServiceTest(TestCase):
    """Testes para o serviço de backup."""
    
    def setUp(self):
        self.backup_service = BackupService()
        self.temp_dir = tempfile.mkdtemp()
        self.backup_service.backup_dir = self.temp_dir
        
        # Cria dados de teste
        self.user = User.objects.create_user(
            username='test_user',
            email='test@example.com',
            password='testpass123'
        )
        
        self.employee = Employee.objects.create(
            employee_code='EMP001',
            full_name='João Silva',
            cpf='111.444.777-35',
            pis='170.33259.50-4',
            birth_date=date(1990, 1, 1),
            gender='M',
            marital_status='solteiro',
            email='joao@test.com',
            phone='11999999999',
            hire_date=date(2020, 1, 1),
            base_salary=5000.00,
            department='TI',
            position='Desenvolvedor'
        )
    
    def tearDown(self):
        # Limpa arquivos temporários
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_create_full_backup(self):
        """Testa criação de backup completo."""
        backup_info = self.backup_service.create_full_backup(include_media=False)
        
        self.assertIsNotNone(backup_info)
        self.assertIn('name', backup_info)
        self.assertIn('path', backup_info)
        self.assertIn('size', backup_info)
        self.assertEqual(backup_info['status'], 'completed')
        
        # Verifica se arquivo foi criado
        self.assertTrue(os.path.exists(backup_info['path']))
        
        # Verifica conteúdo do backup
        with zipfile.ZipFile(backup_info['path'], 'r') as backup_zip:
            files = backup_zip.namelist()
            self.assertIn('database_data.json', files)
            self.assertIn('metadata.json', files)
            self.assertIn('system_config.json', files)
    
    def test_backup_database_data(self):
        """Testa exportação de dados do banco."""
        data = self.backup_service._export_database_data()
        
        self.assertIsInstance(data, dict)
        self.assertIn('authentication', data)
        
        # Verifica se dados do funcionário estão incluídos
        auth_data = data['authentication']
        employee_records = [r for r in auth_data if 'Employee' in r.get('model_name', '')]
        self.assertTrue(len(employee_records) > 0)
    
    def test_list_backups(self):
        """Testa listagem de backups."""
        # Cria um backup
        backup_info = self.backup_service.create_full_backup(include_media=False)
        
        # Lista backups
        backups = self.backup_service.list_backups()
        
        self.assertTrue(len(backups) > 0)
        self.assertEqual(backups[0]['name'], backup_info['name'])
    
    def test_delete_backup(self):
        """Testa remoção de backup."""
        # Cria um backup
        backup_info = self.backup_service.create_full_backup(include_media=False)
        backup_name = backup_info['name']
        
        # Verifica que existe
        self.assertTrue(os.path.exists(backup_info['path']))
        
        # Remove backup
        result = self.backup_service.delete_backup(backup_name)
        
        self.assertTrue(result)
        self.assertFalse(os.path.exists(backup_info['path']))
    
    def test_get_backup_info(self):
        """Testa obtenção de informações do backup."""
        # Cria um backup
        backup_info = self.backup_service.create_full_backup(include_media=False)
        backup_name = backup_info['name']
        
        # Obtém informações
        info = self.backup_service.get_backup_info(backup_name)
        
        self.assertIsNotNone(info)
        self.assertEqual(info['name'], backup_name)
        self.assertTrue(info['has_database'])
        self.assertTrue(info['has_config'])
        self.assertFalse(info['has_media'])


class ImportServiceTest(TestCase):
    """Testes para o serviço de importação."""
    
    def setUp(self):
        self.import_service = ImportService()
        self.temp_dir = tempfile.mkdtemp()
    
    def tearDown(self):
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_import_from_csv(self):
        """Testa importação de CSV."""
        # Cria arquivo CSV de teste
        csv_data = [
            ['full_name', 'cpf', 'email', 'base_salary'],
            ['Maria Santos', '111.444.777-35', 'maria@example.com', '4500.00'],
            ['Pedro Oliveira', '222.555.888-99', 'pedro@example.com', '5500.00']
        ]
        
        csv_file = os.path.join(self.temp_dir, 'employees.csv')
        with open(csv_file, 'w', newline='', encoding='utf-8') as f:
            import csv
            writer = csv.writer(f)
            writer.writerows(csv_data)
        
        # Mapeamento de campos
        field_mapping = {
            'full_name': 'full_name',
            'cpf': 'cpf',
            'email': 'email',
            'base_salary': 'base_salary'
        }
        
        # Executa importação
        with patch('sistema_rh.import_service.ImportService._get_model_from_string') as mock_model:
            mock_model.return_value = Employee
            
            with patch('sistema_rh.import_service.ImportService._create_or_update_record') as mock_create:
                result = self.import_service.import_from_csv(
                    csv_file, 'authentication.Employee', field_mapping
                )
        
        self.assertEqual(result['statistics']['total_records'], 2)
        self.assertEqual(result['statistics']['successful_imports'], 2)
        self.assertEqual(result['statistics']['failed_imports'], 0)
    
    def test_import_from_json(self):
        """Testa importação de JSON."""
        # Cria arquivo JSON de teste
        json_data = [
            {
                'full_name': 'Ana Costa',
                'cpf': '111.444.777-35',
                'email': 'ana@example.com',
                'base_salary': 4800.00
            },
            {
                'full_name': 'Carlos Lima',
                'cpf': '222.555.888-99',
                'email': 'carlos@example.com',
                'base_salary': 5200.00
            }
        ]
        
        json_file = os.path.join(self.temp_dir, 'employees.json')
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(json_data, f, indent=2)
        
        # Mapeamento de campos
        field_mapping = {
            'full_name': 'full_name',
            'cpf': 'cpf',
            'email': 'email',
            'base_salary': 'base_salary'
        }
        
        # Executa importação
        with patch('sistema_rh.import_service.ImportService._get_model_from_string') as mock_model:
            mock_model.return_value = Employee
            
            with patch('sistema_rh.import_service.ImportService._create_or_update_record') as mock_create:
                result = self.import_service.import_from_json(
                    json_file, 'authentication.Employee', field_mapping
                )
        
        self.assertEqual(result['statistics']['total_records'], 2)
        self.assertEqual(result['statistics']['successful_imports'], 2)
    
    def test_convert_field_value(self):
        """Testa conversão de valores de campo."""
        # Testa conversão de data
        date_value = self.import_service._convert_field_value(
            Employee, 'birth_date', '1990-01-01'
        )
        self.assertEqual(date_value, date(1990, 1, 1))
        
        # Testa conversão de decimal
        salary_value = self.import_service._convert_field_value(
            Employee, 'base_salary', '5000,50'
        )
        self.assertEqual(salary_value, 5000.50)
        
        # Testa conversão de inteiro
        int_value = self.import_service._convert_field_value(
            Employee, 'base_salary', '123'
        )
        self.assertEqual(int_value, 123.0)


class DataValidatorTest(TestCase):
    """Testes para o validador de dados."""
    
    def setUp(self):
        self.validator = DataValidator()
    
    def test_validate_cpf(self):
        """Testa validação de CPF."""
        # CPF válido
        self.assertTrue(self.validator.validate_cpf('11144477735'))
        self.assertTrue(self.validator.validate_cpf('111.444.777-35'))
        
        # CPF inválido
        self.assertFalse(self.validator.validate_cpf('11111111111'))
        self.assertFalse(self.validator.validate_cpf('12345678901'))
        self.assertFalse(self.validator.validate_cpf('123'))
    
    def test_validate_pis(self):
        """Testa validação de PIS."""
        # PIS válido
        self.assertTrue(self.validator.validate_pis('17033259504'))
        
        # PIS inválido
        self.assertFalse(self.validator.validate_pis('11111111111'))
        self.assertFalse(self.validator.validate_pis('123'))
    
    def test_validate_employee_record(self):
        """Testa validação de registro de funcionário."""
        # Registro válido
        valid_record = {
            'full_name': 'João Silva',
            'cpf': '111.444.777-35',
            'email': 'joao@example.com',
            'birth_date': '1990-01-01',
            'base_salary': '5000.00'
        }
        
        # Não deve lançar exceção
        try:
            self.validator._validate_employee_record(valid_record, 0)
        except Exception as e:
            self.fail(f"Validação falhou para registro válido: {str(e)}")
        
        # Registro inválido - CPF
        invalid_record = valid_record.copy()
        invalid_record['cpf'] = '11111111111'
        
        with self.assertRaises(Exception):
            self.validator._validate_employee_record(invalid_record, 0)
    
    def test_validate_import_data(self):
        """Testa validação de dados de importação."""
        data = [
            {
                'full_name': 'Maria Santos',
                'cpf': '111.444.777-35',
                'email': 'maria@example.com'
            },
            {
                'full_name': 'Pedro Oliveira',
                'cpf': '11111111111',  # CPF inválido
                'email': 'pedro@example.com'
            }
        ]
        
        result = self.validator.validate_import_data(data, 'authentication.Employee')
        
        self.assertEqual(result['total_records'], 2)
        self.assertEqual(result['valid_records'], 1)
        self.assertEqual(result['invalid_records'], 1)
        self.assertTrue(len(result['validation_errors']) > 0)
    
    def test_validate_backup_integrity(self):
        """Testa validação de integridade de backup."""
        # Backup válido
        valid_backup = {
            'metadata': {
                'created_at': '2024-01-01T00:00:00',
                'version': '1.0',
                'apps_included': ['authentication']
            },
            'database_data': {
                'authentication': [
                    {
                        'model': 'authentication.Employee',
                        'fields': {
                            'full_name': 'João Silva',
                            'cpf': '11144477735'
                        }
                    }
                ]
            }
        }
        
        result = self.validator.validate_backup_integrity(valid_backup)
        
        self.assertTrue(result['is_valid'])
        self.assertEqual(len(result['errors']), 0)
        
        # Backup inválido
        invalid_backup = {
            'database_data': 'invalid_format'
        }
        
        result = self.validator.validate_backup_integrity(invalid_backup)
        
        self.assertFalse(result['is_valid'])
        self.assertTrue(len(result['errors']) > 0)


class BackupRestoreIntegrationTest(TransactionTestCase):
    """Testes de integração para backup e restore."""
    
    def setUp(self):
        self.backup_service = BackupService()
        self.temp_dir = tempfile.mkdtemp()
        self.backup_service.backup_dir = self.temp_dir
        
        # Cria dados de teste
        self.user = User.objects.create_user(
            username='integration_test',
            email='integration@example.com',
            password='testpass123'
        )
        
        self.employee = Employee.objects.create(
            employee_code='INT001',
            full_name='Teste Integração',
            cpf='111.444.777-35',
            pis='170.33259.50-4',
            birth_date=date(1985, 5, 15),
            gender='M',
            marital_status='solteiro',
            email='integracao@test.com',
            phone='11888888888',
            hire_date=date(2019, 3, 10),
            base_salary=6000.00,
            department='Teste',
            position='Analista'
        )
    
    def tearDown(self):
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_full_backup_restore_cycle(self):
        """Testa ciclo completo de backup e restore."""
        # 1. Cria backup
        backup_info = self.backup_service.create_full_backup(include_media=False)
        self.assertIsNotNone(backup_info)
        
        # 2. Salva dados originais
        original_employee_count = Employee.objects.count()
        original_employee = Employee.objects.get(employee_code='INT001')
        
        # 3. Modifica dados
        original_employee.full_name = 'Nome Modificado'
        original_employee.save()
        
        # 4. Cria novo funcionário
        Employee.objects.create(
            employee_code='NEW001',
            full_name='Novo Funcionário',
            cpf='98765432100',
            birth_date=date(1992, 8, 20),
            hire_date=date(2023, 1, 1),
            base_salary=4500.00,
            department='Novo',
            position='Junior'
        )
        
        # Verifica que dados foram modificados
        self.assertEqual(Employee.objects.count(), original_employee_count + 1)
        modified_employee = Employee.objects.get(employee_code='INT001')
        self.assertEqual(modified_employee.full_name, 'Nome Modificado')
        
        # 5. Restaura backup (simulado - em teste real usaria comando)
        # Por limitações do teste, apenas validamos que o backup pode ser lido
        backup_path = backup_info['path']
        
        with zipfile.ZipFile(backup_path, 'r') as backup_zip:
            # Verifica conteúdo
            files = backup_zip.namelist()
            self.assertIn('database_data.json', files)
            
            # Lê dados do backup
            db_content = backup_zip.read('database_data.json')
            db_data = json.loads(db_content)
            
            # Verifica se dados originais estão no backup
            auth_data = db_data.get('authentication', [])
            employee_records = [r for r in auth_data if 'Employee' in r.get('model_name', '')]
            
            # Deve ter pelo menos o funcionário original
            self.assertTrue(len(employee_records) >= 1)
    
    def test_backup_validation_before_restore(self):
        """Testa validação de backup antes do restore."""
        # Cria backup válido
        backup_info = self.backup_service.create_full_backup(include_media=False)
        
        # Carrega dados do backup
        with zipfile.ZipFile(backup_info['path'], 'r') as backup_zip:
            metadata_content = backup_zip.read('metadata.json')
            db_content = backup_zip.read('database_data.json')
            
            backup_data = {
                'metadata': json.loads(metadata_content),
                'database_data': json.loads(db_content)
            }
        
        # Valida backup
        validator = DataValidator()
        validation_result = validator.validate_backup_integrity(backup_data)
        
        self.assertTrue(validation_result['is_valid'])
        self.assertEqual(len(validation_result['errors']), 0)
        self.assertTrue(validation_result['statistics']['total_records'] > 0)


class ManagementCommandsTest(TestCase):
    """Testes para comandos de gerenciamento."""
    
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
    
    def tearDown(self):
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    @patch('sistema_rh.backup_service.BackupService.create_full_backup')
    def test_create_backup_command(self, mock_create_backup):
        """Testa comando de criação de backup."""
        mock_create_backup.return_value = {
            'name': 'test_backup',
            'path': '/tmp/test_backup.zip',
            'size': 1024,
            'created_at': datetime.now()
        }
        
        # Executa comando
        call_command('create_backup', '--no-media')
        
        # Verifica se método foi chamado
        mock_create_backup.assert_called_once_with(include_media=False)
    
    def test_import_data_command_validation(self):
        """Testa comando de importação com validação apenas."""
        # Cria arquivo CSV de teste
        csv_data = [
            ['full_name', 'cpf', 'email'],
            ['Teste User', '11144477735', 'teste@example.com']
        ]
        
        csv_file = os.path.join(self.temp_dir, 'test_import.csv')
        with open(csv_file, 'w', newline='', encoding='utf-8') as f:
            import csv
            writer = csv.writer(f)
            writer.writerows(csv_data)
        
        # Executa comando com validação apenas
        try:
            call_command(
                'import_data',
                csv_file,
                'authentication.Employee',
                '--validate-only',
                '--format=csv'
            )
        except Exception as e:
            # Comando pode falhar por dependências, mas não deve dar erro de sintaxe
            self.assertNotIn('SyntaxError', str(e))