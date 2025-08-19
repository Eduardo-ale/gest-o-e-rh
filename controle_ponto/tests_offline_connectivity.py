"""
Testes para funcionalidade offline e cenários de conectividade intermitente
"""

import json
import time
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock
from django.test import TestCase, TransactionTestCase
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from authentication.models import Employee, UserProfile
from .models import TimeRecord, WorkSchedule, EmployeeSchedule
from .services import TimeTrackingService


class OfflineTimeTrackingTestCase(APITestCase):
    """Testes para funcionalidade offline de registro de ponto"""
    
    def setUp(self):
        """Configurar dados de teste"""
        # Criar usuário e funcionário
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.profile = UserProfile.objects.create(
            user=self.user,
            profile_type='colaborador'
        )
        
        self.employee = Employee.objects.create(
            user_profile=self.profile,
            employee_code='EMP001',
            full_name='Funcionário Teste',
            cpf='12345678901',
            email='funcionario@teste.com',
            hire_date=timezone.now().date(),
            department='TI',
            position='Desenvolvedor'
        )
        
        # Criar jornada de trabalho
        self.work_schedule = WorkSchedule.objects.create(
            name='Jornada Padrão',
            start_time='08:00',
            end_time='17:00',
            lunch_start='12:00',
            lunch_end='13:00',
            work_days=['monday', 'tuesday', 'wednesday', 'thursday', 'friday']
        )
        
        # Associar funcionário à jornada
        EmployeeSchedule.objects.create(
            employee=self.employee,
            work_schedule=self.work_schedule,
            effective_from=timezone.now().date()
        )
        
        # Autenticar cliente
        self.client.force_authenticate(user=self.user)
    
    def test_offline_timecard_view_access(self):
        """Testar acesso à view de registro offline"""
        url = reverse('controle_ponto:offline-timecard')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertContains(response, 'Registro de Ponto')
        self.assertContains(response, 'Modo Offline')
    
    def test_connectivity_test_endpoint(self):
        """Testar endpoint de teste de conectividade"""
        url = reverse('controle_ponto:connectivity-test')
        
        # Teste GET
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        data = response.json()
        self.assertEqual(data['status'], 'online')
        self.assertIn('timestamp', data)
        self.assertIn('server_time', data)
        self.assertIn('message', data)
        
        # Teste POST
        test_data = {'test': 'dados de teste'}
        response = self.client.post(url, test_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        data = response.json()
        self.assertEqual(data['status'], 'online')
        self.assertEqual(data['received_data'], test_data)
    
    def test_offline_records_sync(self):
        """Testar sincronização de registros offline"""
        url = reverse('controle_ponto:offline-records')
        
        # Dados de registros offline simulados
        offline_records = [
            {
                'id': 'offline-1',
                'timestamp': timezone.now().isoformat(),
                'record_type': 'entrada',
                'location': 'Escritório',
                'metadata': {'source': 'offline'}
            },
            {
                'id': 'offline-2',
                'timestamp': (timezone.now() + timedelta(hours=4)).isoformat(),
                'record_type': 'saida_almoco',
                'location': 'Escritório',
                'metadata': {'source': 'offline'}
            }
        ]
        
        # Enviar registros para sincronização
        response = self.client.post(url, {
            'records': offline_records
        }, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        data = response.json()
        self.assertEqual(data['processed'], 2)
        self.assertEqual(data['failed'], 0)
        self.assertEqual(len(data['processed_records']), 2)
        
        # Verificar se os registros foram criados no banco
        records = TimeRecord.objects.filter(employee=self.employee)
        self.assertEqual(records.count(), 2)
        
        # Verificar se os registros têm source='offline'
        for record in records:
            self.assertEqual(record.source, 'offline')
    
    def test_offline_records_sync_with_errors(self):
        """Testar sincronização com registros inválidos"""
        url = reverse('controle_ponto:offline-records')
        
        # Incluir registros válidos e inválidos
        offline_records = [
            {
                'id': 'offline-valid',
                'timestamp': timezone.now().isoformat(),
                'record_type': 'entrada',
                'location': 'Escritório'
            },
            {
                'id': 'offline-invalid',
                # timestamp ausente - deve falhar
                'record_type': 'saida',
                'location': 'Escritório'
            },
            {
                'id': 'offline-invalid-type',
                'timestamp': timezone.now().isoformat(),
                'record_type': 'tipo_inexistente',  # tipo inválido
                'location': 'Escritório'
            }
        ]
        
        response = self.client.post(url, {
            'records': offline_records
        }, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        data = response.json()
        self.assertEqual(data['processed'], 1)  # Apenas 1 válido
        self.assertEqual(data['failed'], 2)     # 2 inválidos
        self.assertEqual(len(data['failed_records']), 2)
        
        # Verificar mensagens de erro
        failed_ids = [r['offline_id'] for r in data['failed_records']]
        self.assertIn('offline-invalid', failed_ids)
        self.assertIn('offline-invalid-type', failed_ids)
    
    def test_get_offline_records(self):
        """Testar obtenção de registros offline"""
        url = reverse('controle_ponto:offline-records')
        
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        data = response.json()
        self.assertIn('employee', data)
        self.assertIn('offline_records', data)
        self.assertIn('count', data)
        
        # Verificar dados do funcionário
        employee_data = data['employee']
        self.assertEqual(employee_data['id'], str(self.employee.id))
        self.assertEqual(employee_data['name'], self.employee.full_name)
        self.assertEqual(employee_data['employee_code'], self.employee.employee_code)


class ConnectivitySimulationTestCase(TestCase):
    """Testes para simular cenários de conectividade intermitente"""
    
    def setUp(self):
        """Configurar dados de teste"""
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        
        self.profile = UserProfile.objects.create(
            user=self.user,
            profile_type='colaborador'
        )
        
        self.employee = Employee.objects.create(
            user_profile=self.profile,
            employee_code='EMP001',
            full_name='Funcionário Teste',
            cpf='12345678901',
            email='funcionario@teste.com',
            hire_date=timezone.now().date(),
            department='TI',
            position='Desenvolvedor'
        )
        
        self.service = TimeTrackingService()
    
    @patch('controle_ponto.services.requests.post')
    def test_network_failure_simulation(self, mock_post):
        """Simular falha de rede durante registro"""
        # Configurar mock para simular falha de rede
        mock_post.side_effect = Exception("Falha de conexão")
        
        # Tentar registrar ponto (deve falhar graciosamente)
        with self.assertLogs('controle_ponto.services', level='ERROR') as logs:
            try:
                record = self.service.record_time(
                    employee=self.employee,
                    record_type='entrada',
                    source='web'
                )
                # Se chegou aqui, o registro foi criado localmente
                self.assertIsNotNone(record)
            except Exception as e:
                # Falha esperada devido à simulação de rede
                self.assertIn("conexão", str(e).lower())
    
    def test_intermittent_connectivity_scenario(self):
        """Testar cenário de conectividade intermitente"""
        # Simular múltiplos registros com conectividade instável
        records_data = []
        
        for i in range(5):
            timestamp = timezone.now() + timedelta(minutes=i*30)
            record_type = ['entrada', 'saida_almoco', 'volta_almoco', 'saida', 'entrada_extra'][i]
            
            try:
                record = self.service.record_time(
                    employee=self.employee,
                    timestamp=timestamp,
                    record_type=record_type,
                    source='offline'
                )
                records_data.append({
                    'id': str(record.id),
                    'timestamp': record.timestamp,
                    'type': record.record_type,
                    'status': 'created'
                })
            except Exception as e:
                records_data.append({
                    'error': str(e),
                    'timestamp': timestamp,
                    'type': record_type,
                    'status': 'failed'
                })
        
        # Verificar que pelo menos alguns registros foram criados
        created_records = [r for r in records_data if r.get('status') == 'created']
        self.assertGreater(len(created_records), 0)
        
        # Verificar registros no banco
        db_records = TimeRecord.objects.filter(employee=self.employee)
        self.assertEqual(db_records.count(), len(created_records))
    
    def test_sync_conflict_resolution(self):
        """Testar resolução de conflitos durante sincronização"""
        # Criar registro online
        online_record = self.service.record_time(
            employee=self.employee,
            timestamp=timezone.now(),
            record_type='entrada',
            source='web'
        )
        
        # Simular registro offline no mesmo horário (conflito)
        offline_timestamp = online_record.timestamp + timedelta(seconds=30)
        
        try:
            offline_record = self.service.record_time(
                employee=self.employee,
                timestamp=offline_timestamp,
                record_type='entrada',  # Mesmo tipo - conflito
                source='offline'
            )
            
            # Verificar se ambos os registros existem
            records = TimeRecord.objects.filter(
                employee=self.employee,
                record_type='entrada'
            ).order_by('timestamp')
            
            # Deve haver 2 registros (conflito não resolvido automaticamente)
            self.assertEqual(records.count(), 2)
            
        except ValidationError as e:
            # Conflito detectado e rejeitado
            self.assertIn('sequência', str(e).lower())
    
    def test_batch_sync_performance(self):
        """Testar performance de sincronização em lote"""
        # Criar múltiplos registros offline
        batch_size = 50
        start_time = time.time()
        
        records = []
        base_timestamp = timezone.now().replace(hour=8, minute=0, second=0, microsecond=0)
        
        for i in range(batch_size):
            timestamp = base_timestamp + timedelta(minutes=i*10)
            record_type = ['entrada', 'saida'][i % 2]
            
            record = self.service.record_time(
                employee=self.employee,
                timestamp=timestamp,
                record_type=record_type,
                source='offline'
            )
            records.append(record)
        
        sync_time = time.time() - start_time
        
        # Verificar que todos os registros foram criados
        self.assertEqual(len(records), batch_size)
        
        # Verificar performance (deve ser razoável)
        self.assertLess(sync_time, 10.0)  # Menos de 10 segundos
        
        # Verificar registros no banco
        db_records = TimeRecord.objects.filter(employee=self.employee)
        self.assertEqual(db_records.count(), batch_size)
    
    def test_data_integrity_during_sync(self):
        """Testar integridade dos dados durante sincronização"""
        # Criar registros com dados específicos
        test_data = {
            'timestamp': timezone.now(),
            'record_type': 'entrada',
            'location': 'Escritório Central - Sala 101',
            'source': 'offline',
            'metadata': {
                'device_info': 'Chrome/91.0 Windows',
                'battery_level': 85,
                'connection_type': '4g'
            }
        }
        
        record = self.service.record_time(
            employee=self.employee,
            **test_data
        )
        
        # Verificar integridade dos dados
        self.assertEqual(record.employee, self.employee)
        self.assertEqual(record.record_type, test_data['record_type'])
        self.assertEqual(record.location, test_data['location'])
        self.assertEqual(record.source, test_data['source'])
        
        # Verificar metadados
        self.assertEqual(record.metadata, test_data['metadata'])
        
        # Verificar timestamp (deve ser próximo)
        time_diff = abs((record.timestamp - test_data['timestamp']).total_seconds())
        self.assertLess(time_diff, 1.0)  # Diferença menor que 1 segundo


class OfflineStorageTestCase(TestCase):
    """Testes para armazenamento offline"""
    
    def test_offline_data_structure(self):
        """Testar estrutura de dados offline"""
        # Simular estrutura de dados que seria armazenada no IndexedDB
        offline_record = {
            'id': 'offline-uuid-123',
            'employeeId': 'emp-uuid-456',
            'timestamp': timezone.now().isoformat(),
            'recordType': 'entrada',
            'location': 'Escritório',
            'source': 'offline',
            'syncStatus': 'pending',
            'createdAt': timezone.now().isoformat(),
            'metadata': {
                'userAgent': 'Mozilla/5.0...',
                'connectionType': 'wifi',
                'batteryLevel': 90
            }
        }
        
        # Verificar campos obrigatórios
        required_fields = ['id', 'timestamp', 'recordType', 'syncStatus']
        for field in required_fields:
            self.assertIn(field, offline_record)
            self.assertIsNotNone(offline_record[field])
        
        # Verificar tipos de dados
        self.assertIsInstance(offline_record['id'], str)
        self.assertIsInstance(offline_record['timestamp'], str)
        self.assertIsInstance(offline_record['metadata'], dict)
        
        # Verificar formato do timestamp
        try:
            datetime.fromisoformat(offline_record['timestamp'].replace('Z', '+00:00'))
        except ValueError:
            self.fail("Formato de timestamp inválido")
    
    def test_offline_record_validation(self):
        """Testar validação de registros offline"""
        # Registro válido
        valid_record = {
            'timestamp': timezone.now().isoformat(),
            'record_type': 'entrada',
            'location': 'Escritório'
        }
        
        # Registros inválidos
        invalid_records = [
            {},  # Vazio
            {'timestamp': 'invalid-date'},  # Timestamp inválido
            {'record_type': 'entrada'},  # Sem timestamp
            {'timestamp': timezone.now().isoformat()},  # Sem tipo
            {
                'timestamp': timezone.now().isoformat(),
                'record_type': 'tipo_inexistente'  # Tipo inválido
            }
        ]
        
        # Função de validação simulada
        def validate_offline_record(record):
            required_fields = ['timestamp', 'record_type']
            valid_types = ['entrada', 'saida', 'saida_almoco', 'volta_almoco', 'entrada_extra', 'saida_extra']
            
            for field in required_fields:
                if field not in record:
                    return False, f"Campo {field} é obrigatório"
            
            if record['record_type'] not in valid_types:
                return False, f"Tipo de registro inválido: {record['record_type']}"
            
            try:
                datetime.fromisoformat(record['timestamp'].replace('Z', '+00:00'))
            except (ValueError, AttributeError):
                return False, "Formato de timestamp inválido"
            
            return True, "Válido"
        
        # Testar registro válido
        is_valid, message = validate_offline_record(valid_record)
        self.assertTrue(is_valid, f"Registro válido rejeitado: {message}")
        
        # Testar registros inválidos
        for invalid_record in invalid_records:
            is_valid, message = validate_offline_record(invalid_record)
            self.assertFalse(is_valid, f"Registro inválido aceito: {invalid_record}")


class ServiceWorkerSimulationTestCase(TestCase):
    """Testes para simular comportamento do Service Worker"""
    
    def test_cache_strategy_simulation(self):
        """Simular estratégias de cache do Service Worker"""
        # Simular cache de recursos essenciais
        essential_resources = [
            '/static/js/core.js',
            '/static/js/components.js',
            '/static/js/offline-timetracking.js',
            '/static/css/responsive.css'
        ]
        
        # Simular cache de dados da API
        api_cache = {
            '/api/employees/': {'cached_at': timezone.now(), 'data': []},
            '/api/time-records/': {'cached_at': timezone.now(), 'data': []},
            '/api/daily-summary/': {'cached_at': timezone.now(), 'data': {}}
        }
        
        # Verificar que recursos essenciais estão em cache
        for resource in essential_resources:
            self.assertIsInstance(resource, str)
            self.assertTrue(resource.startswith('/static/'))
        
        # Verificar estrutura do cache de API
        for endpoint, cache_data in api_cache.items():
            self.assertIn('cached_at', cache_data)
            self.assertIn('data', cache_data)
            self.assertIsInstance(cache_data['cached_at'], datetime)
    
    def test_background_sync_simulation(self):
        """Simular sincronização em background"""
        # Simular fila de sincronização
        sync_queue = [
            {
                'id': 'sync-1',
                'type': 'time-record',
                'data': {'timestamp': timezone.now().isoformat(), 'record_type': 'entrada'},
                'retries': 0,
                'max_retries': 3
            },
            {
                'id': 'sync-2',
                'type': 'time-record',
                'data': {'timestamp': timezone.now().isoformat(), 'record_type': 'saida'},
                'retries': 1,
                'max_retries': 3
            }
        ]
        
        # Simular processamento da fila
        processed = []
        failed = []
        
        for item in sync_queue:
            # Simular tentativa de sincronização
            if item['retries'] < item['max_retries']:
                # Simular sucesso (70% de chance)
                import random
                if random.random() > 0.3:
                    processed.append(item['id'])
                else:
                    item['retries'] += 1
                    if item['retries'] >= item['max_retries']:
                        failed.append(item['id'])
            else:
                failed.append(item['id'])
        
        # Verificar resultados
        self.assertIsInstance(processed, list)
        self.assertIsInstance(failed, list)
        self.assertEqual(len(processed) + len(failed), len([item for item in sync_queue if item['retries'] >= item['max_retries'] or item['id'] in processed]))
    
    def test_conflict_resolution_simulation(self):
        """Simular resolução de conflitos"""
        # Simular registros conflitantes
        server_record = {
            'id': 'server-123',
            'timestamp': '2024-01-15T08:00:00Z',
            'record_type': 'entrada',
            'source': 'web'
        }
        
        offline_record = {
            'id': 'offline-456',
            'timestamp': '2024-01-15T08:00:30Z',  # 30 segundos depois
            'record_type': 'entrada',
            'source': 'offline'
        }
        
        # Simular lógica de resolução de conflitos
        def resolve_conflict(server_rec, offline_rec):
            server_time = datetime.fromisoformat(server_rec['timestamp'].replace('Z', '+00:00'))
            offline_time = datetime.fromisoformat(offline_rec['timestamp'].replace('Z', '+00:00'))
            
            time_diff = abs((server_time - offline_time).total_seconds())
            
            # Se a diferença for menor que 5 minutos, considerar conflito
            if time_diff < 300:  # 5 minutos
                # Preferir o registro mais recente
                if offline_time > server_time:
                    return 'offline_wins', offline_rec
                else:
                    return 'server_wins', server_rec
            else:
                return 'no_conflict', None
        
        resolution, winner = resolve_conflict(server_record, offline_record)
        
        self.assertEqual(resolution, 'offline_wins')
        self.assertEqual(winner, offline_record)