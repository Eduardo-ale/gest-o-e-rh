"""
Comando para testar cenários de conectividade intermitente
"""

import time
import random
from datetime import datetime, timedelta
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.models import User
from django.utils import timezone
from django.db import transaction
from authentication.models import Employee, UserProfile
from controle_ponto.models import TimeRecord, WorkSchedule, EmployeeSchedule
from controle_ponto.services import TimeTrackingService


class Command(BaseCommand):
    help = 'Testa cenários de conectividade intermitente para registro de ponto offline'

    def add_arguments(self, parser):
        parser.add_argument(
            '--scenario',
            type=str,
            choices=['basic', 'intermittent', 'batch', 'conflict', 'all'],
            default='basic',
            help='Cenário de teste a executar'
        )
        
        parser.add_argument(
            '--records',
            type=int,
            default=10,
            help='Número de registros para teste em lote'
        )
        
        parser.add_argument(
            '--delay',
            type=float,
            default=0.1,
            help='Delay entre operações (segundos)'
        )
        
        parser.add_argument(
            '--failure-rate',
            type=float,
            default=0.3,
            help='Taxa de falha simulada (0.0 a 1.0)'
        )

    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS('Iniciando testes de conectividade offline...')
        )
        
        # Configurar dados de teste
        self.setup_test_data()
        
        scenario = options['scenario']
        
        if scenario == 'basic' or scenario == 'all':
            self.test_basic_offline_functionality()
        
        if scenario == 'intermittent' or scenario == 'all':
            self.test_intermittent_connectivity(
                failure_rate=options['failure_rate'],
                delay=options['delay']
            )
        
        if scenario == 'batch' or scenario == 'all':
            self.test_batch_sync(
                record_count=options['records'],
                delay=options['delay']
            )
        
        if scenario == 'conflict' or scenario == 'all':
            self.test_conflict_resolution()
        
        self.stdout.write(
            self.style.SUCCESS('Testes de conectividade concluídos!')
        )

    def setup_test_data(self):
        """Configurar dados de teste"""
        self.stdout.write('Configurando dados de teste...')
        
        # Criar usuário de teste
        try:
            self.user = User.objects.get(username='test_offline_user')
        except User.DoesNotExist:
            self.user = User.objects.create_user(
                username='test_offline_user',
                email='test@offline.com',
                password='testpass123'
            )
        
        # Criar perfil
        try:
            self.profile = UserProfile.objects.get(user=self.user)
        except UserProfile.DoesNotExist:
            self.profile = UserProfile.objects.create(
                user=self.user,
                profile_type='colaborador'
            )
        
        # Criar funcionário
        try:
            self.employee = Employee.objects.get(user_profile=self.profile)
        except Employee.DoesNotExist:
            from decimal import Decimal
            self.employee = Employee.objects.create(
                user_profile=self.profile,
                employee_code='TEST001',
                full_name='Funcionário Teste Offline',
                cpf='123.456.789-01',
                pis='123.45678.90-1',
                birth_date=timezone.now().date() - timedelta(days=365*30),  # 30 anos
                gender='M',
                marital_status='solteiro',
                email='test@offline.com',
                phone='11999999999',
                hire_date=timezone.now().date(),
                base_salary=Decimal('5000.00'),
                department='TI',
                position='Testador'
            )
        
        # Criar jornada de trabalho
        try:
            self.work_schedule = WorkSchedule.objects.get(name='Teste Offline')
        except WorkSchedule.DoesNotExist:
            self.work_schedule = WorkSchedule.objects.create(
                name='Teste Offline',
                start_time='08:00',
                end_time='17:00',
                lunch_start='12:00',
                lunch_end='13:00',
                work_days=['monday', 'tuesday', 'wednesday', 'thursday', 'friday']
            )
        
        # Associar funcionário à jornada
        EmployeeSchedule.objects.get_or_create(
            employee=self.employee,
            work_schedule=self.work_schedule,
            effective_from=timezone.now().date(),
            defaults={'is_active': True}
        )
        
        self.service = TimeTrackingService()
        
        self.stdout.write(
            self.style.SUCCESS(f'Dados configurados para funcionário: {self.employee.full_name}')
        )

    def test_basic_offline_functionality(self):
        """Testar funcionalidade básica offline"""
        self.stdout.write('\n=== Teste de Funcionalidade Básica Offline ===')
        
        # Limpar registros anteriores
        TimeRecord.objects.filter(employee=self.employee).delete()
        
        test_records = [
            {'type': 'entrada', 'hour': 8, 'minute': 0},
            {'type': 'saida_almoco', 'hour': 12, 'minute': 0},
            {'type': 'volta_almoco', 'hour': 13, 'minute': 0},
            {'type': 'saida', 'hour': 17, 'minute': 0},
        ]
        
        created_records = []
        
        for i, record_data in enumerate(test_records):
            try:
                timestamp = timezone.now().replace(
                    hour=record_data['hour'],
                    minute=record_data['minute'],
                    second=0,
                    microsecond=0
                )
                
                record = self.service.record_time(
                    employee=self.employee,
                    timestamp=timestamp,
                    record_type=record_data['type'],
                    source='offline',
                    location='Teste Offline'
                )
                
                created_records.append(record)
                
                self.stdout.write(
                    f'✓ Registro {i+1}: {record_data["type"]} às {timestamp.strftime("%H:%M")}'
                )
                
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'✗ Erro no registro {i+1}: {str(e)}')
                )
        
        self.stdout.write(
            self.style.SUCCESS(f'Registros criados: {len(created_records)}/{len(test_records)}')
        )
        
        # Verificar integridade dos dados
        self.verify_data_integrity(created_records)

    def test_intermittent_connectivity(self, failure_rate=0.3, delay=0.1):
        """Testar conectividade intermitente"""
        self.stdout.write(f'\n=== Teste de Conectividade Intermitente (falha: {failure_rate*100}%) ===')
        
        # Limpar registros anteriores
        TimeRecord.objects.filter(employee=self.employee).delete()
        
        attempts = 20
        successful = 0
        failed = 0
        
        for i in range(attempts):
            # Simular falha de rede
            if random.random() < failure_rate:
                self.stdout.write(f'✗ Tentativa {i+1}: Falha de rede simulada')
                failed += 1
                time.sleep(delay)
                continue
            
            try:
                timestamp = timezone.now() + timedelta(minutes=i*5)
                record_type = ['entrada', 'saida'][i % 2]
                
                record = self.service.record_time(
                    employee=self.employee,
                    timestamp=timestamp,
                    record_type=record_type,
                    source='offline',
                    location=f'Teste Intermitente {i+1}'
                )
                
                successful += 1
                self.stdout.write(f'✓ Tentativa {i+1}: {record_type} registrado')
                
            except Exception as e:
                failed += 1
                self.stdout.write(
                    self.style.ERROR(f'✗ Tentativa {i+1}: Erro - {str(e)}')
                )
            
            time.sleep(delay)
        
        success_rate = (successful / attempts) * 100
        self.stdout.write(
            self.style.SUCCESS(
                f'Taxa de sucesso: {success_rate:.1f}% ({successful}/{attempts})'
            )
        )
        
        # Verificar registros no banco
        db_records = TimeRecord.objects.filter(employee=self.employee).count()
        self.stdout.write(f'Registros no banco: {db_records}')

    def test_batch_sync(self, record_count=50, delay=0.05):
        """Testar sincronização em lote"""
        self.stdout.write(f'\n=== Teste de Sincronização em Lote ({record_count} registros) ===')
        
        # Limpar registros anteriores
        TimeRecord.objects.filter(employee=self.employee).delete()
        
        start_time = time.time()
        created_records = []
        
        base_timestamp = timezone.now().replace(hour=8, minute=0, second=0, microsecond=0)
        
        for i in range(record_count):
            try:
                timestamp = base_timestamp + timedelta(minutes=i*10)
                record_type = ['entrada', 'saida_almoco', 'volta_almoco', 'saida'][i % 4]
                
                record = self.service.record_time(
                    employee=self.employee,
                    timestamp=timestamp,
                    record_type=record_type,
                    source='offline',
                    location=f'Lote {i+1}',
                    metadata={'batch_id': f'batch_{int(time.time())}'}
                )
                
                created_records.append(record)
                
                if (i + 1) % 10 == 0:
                    self.stdout.write(f'Processados: {i+1}/{record_count}')
                
                time.sleep(delay)
                
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'Erro no registro {i+1}: {str(e)}')
                )
        
        end_time = time.time()
        total_time = end_time - start_time
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Lote concluído: {len(created_records)}/{record_count} registros em {total_time:.2f}s'
            )
        )
        
        # Calcular performance
        if total_time > 0:
            records_per_second = len(created_records) / total_time
            self.stdout.write(f'Performance: {records_per_second:.2f} registros/segundo')
        
        # Verificar integridade
        self.verify_batch_integrity(created_records)

    def test_conflict_resolution(self):
        """Testar resolução de conflitos"""
        self.stdout.write('\n=== Teste de Resolução de Conflitos ===')
        
        # Limpar registros anteriores
        TimeRecord.objects.filter(employee=self.employee).delete()
        
        base_timestamp = timezone.now().replace(hour=9, minute=0, second=0, microsecond=0)
        
        # Criar registro "online"
        online_record = self.service.record_time(
            employee=self.employee,
            timestamp=base_timestamp,
            record_type='entrada',
            source='web',
            location='Online'
        )
        
        self.stdout.write('✓ Registro online criado')
        
        # Tentar criar registro "offline" conflitante
        conflict_scenarios = [
            {
                'name': 'Mesmo horário',
                'timestamp': base_timestamp,
                'type': 'entrada',
                'should_conflict': True
            },
            {
                'name': 'Horário próximo (30s)',
                'timestamp': base_timestamp + timedelta(seconds=30),
                'type': 'entrada',
                'should_conflict': True
            },
            {
                'name': 'Horário distante (10min)',
                'timestamp': base_timestamp + timedelta(minutes=10),
                'type': 'saida_almoco',
                'should_conflict': False
            }
        ]
        
        for scenario in conflict_scenarios:
            try:
                offline_record = self.service.record_time(
                    employee=self.employee,
                    timestamp=scenario['timestamp'],
                    record_type=scenario['type'],
                    source='offline',
                    location='Offline'
                )
                
                if scenario['should_conflict']:
                    self.stdout.write(
                        self.style.WARNING(f'⚠ {scenario["name"]}: Conflito não detectado')
                    )
                else:
                    self.stdout.write(f'✓ {scenario["name"]}: Registro criado sem conflito')
                
            except Exception as e:
                if scenario['should_conflict']:
                    self.stdout.write(f'✓ {scenario["name"]}: Conflito detectado - {str(e)}')
                else:
                    self.stdout.write(
                        self.style.ERROR(f'✗ {scenario["name"]}: Erro inesperado - {str(e)}')
                    )
        
        # Verificar estado final
        final_records = TimeRecord.objects.filter(employee=self.employee).count()
        self.stdout.write(f'Total de registros após testes de conflito: {final_records}')

    def verify_data_integrity(self, records):
        """Verificar integridade dos dados"""
        self.stdout.write('\n--- Verificação de Integridade ---')
        
        issues = []
        
        for record in records:
            # Verificar campos obrigatórios
            if not record.employee:
                issues.append(f'Registro {record.id}: funcionário ausente')
            
            if not record.timestamp:
                issues.append(f'Registro {record.id}: timestamp ausente')
            
            if not record.record_type:
                issues.append(f'Registro {record.id}: tipo ausente')
            
            # Verificar consistência
            if record.source != 'offline':
                issues.append(f'Registro {record.id}: source incorreto ({record.source})')
        
        if issues:
            for issue in issues:
                self.stdout.write(self.style.ERROR(f'✗ {issue}'))
        else:
            self.stdout.write(self.style.SUCCESS('✓ Integridade dos dados verificada'))

    def verify_batch_integrity(self, records):
        """Verificar integridade do lote"""
        self.stdout.write('\n--- Verificação de Integridade do Lote ---')
        
        # Verificar ordem cronológica
        timestamps = [r.timestamp for r in records]
        sorted_timestamps = sorted(timestamps)
        
        if timestamps == sorted_timestamps:
            self.stdout.write('✓ Ordem cronológica mantida')
        else:
            self.stdout.write(self.style.WARNING('⚠ Ordem cronológica alterada'))
        
        # Verificar duplicatas
        unique_timestamps = set(timestamps)
        if len(unique_timestamps) == len(timestamps):
            self.stdout.write('✓ Nenhuma duplicata encontrada')
        else:
            duplicates = len(timestamps) - len(unique_timestamps)
            self.stdout.write(
                self.style.WARNING(f'⚠ {duplicates} duplicata(s) encontrada(s)')
            )
        
        # Verificar metadados do lote
        batch_ids = set()
        for record in records:
            if 'batch_id' in record.metadata:
                batch_ids.add(record.metadata['batch_id'])
        
        if len(batch_ids) == 1:
            self.stdout.write('✓ Metadados do lote consistentes')
        else:
            self.stdout.write(
                self.style.WARNING(f'⚠ Múltiplos batch_ids encontrados: {len(batch_ids)}')
            )

    def cleanup_test_data(self):
        """Limpar dados de teste"""
        self.stdout.write('\nLimpando dados de teste...')
        
        try:
            TimeRecord.objects.filter(employee=self.employee).delete()
            self.stdout.write('✓ Registros de teste removidos')
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Erro na limpeza: {str(e)}')
            )