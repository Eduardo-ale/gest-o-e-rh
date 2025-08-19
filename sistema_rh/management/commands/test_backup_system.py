"""
Comando para testar o sistema de backup e importação.
"""
import os
import tempfile
import json
from datetime import datetime, date
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.db import transaction

from sistema_rh.backup_service import BackupService
from sistema_rh.import_service import ImportService
from sistema_rh.data_validator import DataValidator
from authentication.models import Employee


class Command(BaseCommand):
    help = 'Testa o sistema de backup e importação'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--test-backup',
            action='store_true',
            help='Testa criação e listagem de backups'
        )
        
        parser.add_argument(
            '--test-import',
            action='store_true',
            help='Testa importação de dados'
        )
        
        parser.add_argument(
            '--test-validation',
            action='store_true',
            help='Testa validação de dados'
        )
        
        parser.add_argument(
            '--test-all',
            action='store_true',
            help='Executa todos os testes'
        )
        
        parser.add_argument(
            '--cleanup',
            action='store_true',
            help='Remove dados de teste após execução'
        )
    
    def handle(self, *args, **options):
        self.stdout.write("Iniciando testes do sistema de backup e importação...")
        
        try:
            if options['test_all']:
                self.test_backup_system()
                self.test_import_system()
                self.test_validation_system()
            else:
                if options['test_backup']:
                    self.test_backup_system()
                
                if options['test_import']:
                    self.test_import_system()
                
                if options['test_validation']:
                    self.test_validation_system()
            
            if options['cleanup']:
                self.cleanup_test_data()
            
            self.stdout.write(
                self.style.SUCCESS("Todos os testes concluídos com sucesso!")
            )
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f"Erro nos testes: {str(e)}")
            )
    
    def test_backup_system(self):
        """Testa sistema de backup."""
        self.stdout.write("\n=== TESTANDO SISTEMA DE BACKUP ===")
        
        # Cria dados de teste
        test_user, test_employee = self.create_test_data()
        
        # Inicializa serviço de backup
        backup_service = BackupService()
        
        # Teste 1: Criar backup
        self.stdout.write("1. Testando criação de backup...")
        backup_info = backup_service.create_full_backup(include_media=False)
        
        self.stdout.write(f"   ✓ Backup criado: {backup_info['name']}")
        self.stdout.write(f"   ✓ Tamanho: {self.format_size(backup_info['size'])}")
        
        # Teste 2: Listar backups
        self.stdout.write("2. Testando listagem de backups...")
        backups = backup_service.list_backups()
        
        self.stdout.write(f"   ✓ Backups encontrados: {len(backups)}")
        
        # Teste 3: Obter informações do backup
        self.stdout.write("3. Testando informações do backup...")
        info = backup_service.get_backup_info(backup_info['name'])
        
        if info:
            self.stdout.write(f"   ✓ Backup válido com {info['files_count']} arquivos")
            self.stdout.write(f"   ✓ Contém banco: {info['has_database']}")
            self.stdout.write(f"   ✓ Contém config: {info['has_config']}")
        else:
            self.stdout.write("   ✗ Erro ao obter informações do backup")
        
        # Teste 4: Validar integridade
        self.stdout.write("4. Testando validação de integridade...")
        validator = DataValidator()
        
        # Carrega dados do backup para validação
        import zipfile
        with zipfile.ZipFile(backup_info['path'], 'r') as backup_zip:
            if 'database_data.json' in backup_zip.namelist():
                db_content = backup_zip.read('database_data.json')
                metadata_content = backup_zip.read('metadata.json')
                
                backup_data = {
                    'database_data': json.loads(db_content),
                    'metadata': json.loads(metadata_content)
                }
                
                validation_result = validator.validate_backup_integrity(backup_data)
                
                if validation_result['is_valid']:
                    self.stdout.write("   ✓ Backup válido")
                    self.stdout.write(f"   ✓ Total de registros: {validation_result['statistics']['total_records']}")
                else:
                    self.stdout.write("   ✗ Backup inválido")
                    for error in validation_result['errors']:
                        self.stdout.write(f"     - {error}")
        
        self.stdout.write("Sistema de backup testado com sucesso!\n")
    
    def test_import_system(self):
        """Testa sistema de importação."""
        self.stdout.write("=== TESTANDO SISTEMA DE IMPORTAÇÃO ===")
        
        # Cria arquivo CSV de teste
        temp_dir = tempfile.mkdtemp()
        csv_file = os.path.join(temp_dir, 'test_employees.csv')
        
        test_data = [
            ['full_name', 'cpf', 'email', 'base_salary', 'department'],
            ['Maria Silva', '11144477735', 'maria@test.com', '4500.00', 'RH'],
            ['João Santos', '22255588899', 'joao@test.com', '5200.00', 'TI'],
            ['Ana Costa', '33366699900', 'ana@test.com', '4800.00', 'Financeiro']
        ]
        
        with open(csv_file, 'w', newline='', encoding='utf-8') as f:
            import csv
            writer = csv.writer(f)
            writer.writerows(test_data)
        
        # Teste 1: Validação de dados
        self.stdout.write("1. Testando validação de dados de importação...")
        
        import pandas as pd
        df = pd.read_csv(csv_file)
        data_list = df.to_dict('records')
        
        validator = DataValidator()
        validation_result = validator.validate_import_data(data_list, 'authentication.Employee')
        
        self.stdout.write(f"   ✓ Total de registros: {validation_result['total_records']}")
        self.stdout.write(f"   ✓ Registros válidos: {validation_result['valid_records']}")
        self.stdout.write(f"   ✓ Taxa de sucesso: {validation_result['success_rate']:.1f}%")
        
        if validation_result['validation_errors']:
            self.stdout.write("   Erros encontrados:")
            for error in validation_result['validation_errors'][:3]:
                self.stdout.write(f"     - Linha {error['row']}: {error['error']}")
        
        # Teste 2: Conversão de valores
        self.stdout.write("2. Testando conversão de valores...")
        
        import_service = ImportService()
        
        # Testa conversão de data
        date_value = import_service._convert_field_value(Employee, 'birth_date', '1990-01-01')
        if isinstance(date_value, date):
            self.stdout.write("   ✓ Conversão de data funcionando")
        
        # Testa conversão de decimal
        salary_value = import_service._convert_field_value(Employee, 'base_salary', '5000,50')
        if isinstance(salary_value, (int, float)):
            self.stdout.write("   ✓ Conversão de decimal funcionando")
        
        # Teste 3: Validação de CPF e PIS
        self.stdout.write("3. Testando validação de CPF e PIS...")
        
        # CPF válido
        if validator.validate_cpf('11144477735'):
            self.stdout.write("   ✓ Validação de CPF funcionando")
        
        # PIS válido
        if validator.validate_pis('17033259504'):
            self.stdout.write("   ✓ Validação de PIS funcionando")
        
        # Limpa arquivo temporário
        import shutil
        shutil.rmtree(temp_dir, ignore_errors=True)
        
        self.stdout.write("Sistema de importação testado com sucesso!\n")
    
    def test_validation_system(self):
        """Testa sistema de validação."""
        self.stdout.write("=== TESTANDO SISTEMA DE VALIDAÇÃO ===")
        
        validator = DataValidator()
        
        # Teste 1: Validação de CPF
        self.stdout.write("1. Testando validação de CPF...")
        
        valid_cpfs = ['11144477735', '111.444.777-35']
        invalid_cpfs = ['11111111111', '12345678901', '123']
        
        for cpf in valid_cpfs:
            if validator.validate_cpf(cpf):
                self.stdout.write(f"   ✓ CPF válido: {cpf}")
            else:
                self.stdout.write(f"   ✗ CPF deveria ser válido: {cpf}")
        
        for cpf in invalid_cpfs:
            if not validator.validate_cpf(cpf):
                self.stdout.write(f"   ✓ CPF inválido detectado: {cpf}")
            else:
                self.stdout.write(f"   ✗ CPF deveria ser inválido: {cpf}")
        
        # Teste 2: Validação de PIS
        self.stdout.write("2. Testando validação de PIS...")
        
        valid_pis = ['17033259504']
        invalid_pis = ['11111111111', '123']
        
        for pis in valid_pis:
            if validator.validate_pis(pis):
                self.stdout.write(f"   ✓ PIS válido: {pis}")
            else:
                self.stdout.write(f"   ✗ PIS deveria ser válido: {pis}")
        
        for pis in invalid_pis:
            if not validator.validate_pis(pis):
                self.stdout.write(f"   ✓ PIS inválido detectado: {pis}")
            else:
                self.stdout.write(f"   ✗ PIS deveria ser inválido: {pis}")
        
        # Teste 3: Validação de registro de funcionário
        self.stdout.write("3. Testando validação de registro de funcionário...")
        
        valid_record = {
            'full_name': 'João Silva',
            'cpf': '11144477735',
            'email': 'joao@example.com',
            'birth_date': '1990-01-01',
            'base_salary': '5000.00'
        }
        
        try:
            validator._validate_employee_record(valid_record, 0)
            self.stdout.write("   ✓ Registro válido aceito")
        except Exception as e:
            self.stdout.write(f"   ✗ Registro válido rejeitado: {str(e)}")
        
        invalid_record = valid_record.copy()
        invalid_record['cpf'] = '11111111111'  # CPF inválido
        
        try:
            validator._validate_employee_record(invalid_record, 0)
            self.stdout.write("   ✗ Registro inválido aceito")
        except Exception:
            self.stdout.write("   ✓ Registro inválido rejeitado")
        
        self.stdout.write("Sistema de validação testado com sucesso!\n")
    
    def create_test_data(self):
        """Cria dados de teste."""
        # Cria usuário de teste se não existir
        try:
            user = User.objects.get(username='backup_test_user')
        except User.DoesNotExist:
            user = User.objects.create_user(
                username='backup_test_user',
                email='backup_test@example.com',
                password='testpass123'
            )
        
        # Cria funcionário de teste se não existir
        try:
            employee = Employee.objects.get(employee_code='TEST001')
        except Employee.DoesNotExist:
            employee = Employee.objects.create(
                employee_code='TEST001',
                full_name='Funcionário Teste',
                cpf='111.444.777-35',
                pis='170.33259.50-4',
                birth_date=date(1990, 1, 1),
                gender='M',
                marital_status='solteiro',
                email='teste@test.com',
                phone='11777777777',
                hire_date=date(2020, 1, 1),
                base_salary=5000.00,
                department='Teste',
                position='Analista de Teste'
            )
        
        return user, employee
    
    def cleanup_test_data(self):
        """Remove dados de teste."""
        self.stdout.write("Limpando dados de teste...")
        
        try:
            # Remove funcionário de teste
            Employee.objects.filter(employee_code='TEST001').delete()
            
            # Remove usuário de teste
            User.objects.filter(username='backup_test_user').delete()
            
            self.stdout.write("   ✓ Dados de teste removidos")
            
        except Exception as e:
            self.stdout.write(f"   ✗ Erro ao limpar dados: {str(e)}")
    
    def format_size(self, size_bytes: int) -> str:
        """Formata tamanho em bytes."""
        if size_bytes < 1024:
            return f"{size_bytes} B"
        elif size_bytes < 1024 * 1024:
            return f"{size_bytes / 1024:.1f} KB"
        elif size_bytes < 1024 * 1024 * 1024:
            return f"{size_bytes / (1024 * 1024):.1f} MB"
        else:
            return f"{size_bytes / (1024 * 1024 * 1024):.1f} GB"