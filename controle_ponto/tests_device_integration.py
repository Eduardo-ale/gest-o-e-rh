import json
import socket
import threading
import time
from datetime import datetime, timedelta, date
from unittest.mock import patch, MagicMock
from django.test import TestCase, TransactionTestCase
from django.utils import timezone
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from authentication.models import Employee, User, UserProfile
from .models import TimeRecord
from .device_models import Device, DeviceEmployee, DeviceSyncLog, OfflineRecord
from .device_services import (
    DeviceIntegrationService, DeviceFallbackService, 
    DeviceMonitoringService, TCPDeviceProtocol
)


def create_test_employee(employee_code='EMP001', full_name='João Silva'):
    """Helper para criar funcionário de teste"""
    return Employee.objects.create(
        employee_code=employee_code,
        full_name=full_name,
        cpf='12345678901',
        pis='12345678901',
        birth_date=date(1990, 1, 1),
        email='joao@test.com',
        department='TI',
        position='Desenvolvedor',
        status='ativo'
    )


class MockTCPServer:
    """Servidor TCP simulado para testes"""
    
    def __init__(self, host='localhost', port=0):
        self.host = host
        self.port = port
        self.server_socket = None
        self.running = False
        self.responses = {}
        self.received_messages = []
        
    def start(self):
        """Inicia o servidor simulado"""
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind((self.host, self.port))
        self.port = self.server_socket.getsockname()[1]  # Obter porta real
        self.server_socket.listen(1)
        self.running = True
        
        # Iniciar thread para aceitar conexões
        self.server_thread = threading.Thread(target=self._handle_connections)
        self.server_thread.daemon = True
        self.server_thread.start()
        
        return self.port
    
    def stop(self):
        """Para o servidor simulado"""
        self.running = False
        if self.server_socket:
            self.server_socket.close()
    
    def set_response(self, command, response):
        """Define resposta para um comando específico"""
        self.responses[command] = response
    
    def _handle_connections(self):
        """Manipula conexões do cliente"""
        while self.running:
            try:
                client_socket, address = self.server_socket.accept()
                self._handle_client(client_socket)
            except:
                break
    
    def _handle_client(self, client_socket):
        """Manipula um cliente específico"""
        try:
            while self.running:
                # Receber tamanho da mensagem
                size_bytes = client_socket.recv(4)
                if not size_bytes:
                    break
                
                message_size = int.from_bytes(size_bytes, byteorder='big')
                
                # Receber mensagem
                message_bytes = client_socket.recv(message_size)
                if not message_bytes:
                    break
                
                message = json.loads(message_bytes.decode('utf-8'))
                self.received_messages.append(message)
                
                # Preparar resposta
                command = message.get('command')
                response = self.responses.get(command, {'success': True, 'data': {}})
                
                # Enviar resposta
                response_json = json.dumps(response)
                response_bytes = response_json.encode('utf-8')
                size_bytes = len(response_bytes).to_bytes(4, byteorder='big')
                
                client_socket.sendall(size_bytes + response_bytes)
                
        except Exception as e:
            pass
        finally:
            client_socket.close()


class DeviceIntegrationServiceTest(TestCase):
    """Testes para o serviço de integração com dispositivos"""
    
    def setUp(self):
        # Criar usuário e funcionário de teste
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        
        self.user_profile, created = UserProfile.objects.get_or_create(
            user=self.user,
            defaults={'profile_type': 'rh'}
        )
        
        self.employee = Employee.objects.create(
            employee_code='EMP001',
            full_name='João Silva',
            cpf='12345678901',
            pis='12345678901',
            email='joao@test.com',
            department='TI',
            position='Desenvolvedor',
            status='ativo'
        )
        
        # Criar dispositivo de teste
        self.device = Device.objects.create(
            device_id='TEST_DEVICE_001',
            name='Dispositivo de Teste',
            device_type='biometric',
            connection_type='tcp',
            ip_address='127.0.0.1',
            port=9999,
            location='Entrada Principal',
            status='active'
        )
        
        # Associar funcionário ao dispositivo
        self.device_employee = DeviceEmployee.objects.create(
            device=self.device,
            employee=self.employee,
            device_user_id='001',
            is_active=True
        )
        
        self.service = DeviceIntegrationService()
    
    def test_process_device_record_success(self):
        """Testa processamento bem-sucedido de registro do dispositivo"""
        device_record = {
            'id': 'REC001',
            'user_id': '001',
            'timestamp': timezone.now().isoformat(),
            'type': 'in'
        }
        
        success = self.service._process_device_record(self.device, device_record)
        
        self.assertTrue(success)
        
        # Verificar se o registro foi criado
        time_record = TimeRecord.objects.filter(
            employee=self.employee,
            device_id=self.device.device_id
        ).first()
        
        self.assertIsNotNone(time_record)
        self.assertEqual(time_record.record_type, 'entrada')
        self.assertEqual(time_record.source, 'device')
    
    def test_process_device_record_employee_not_found(self):
        """Testa processamento com funcionário não encontrado"""
        device_record = {
            'id': 'REC002',
            'user_id': '999',  # ID inexistente
            'timestamp': timezone.now().isoformat(),
            'type': 'in'
        }
        
        success = self.service._process_device_record(self.device, device_record)
        
        self.assertFalse(success)
        
        # Verificar que nenhum registro foi criado
        time_record = TimeRecord.objects.filter(
            device_id=self.device.device_id
        ).first()
        
        self.assertIsNone(time_record)
    
    def test_process_device_record_duplicate(self):
        """Testa detecção de registros duplicados"""
        timestamp = timezone.now()
        
        # Criar primeiro registro
        TimeRecord.objects.create(
            employee=self.employee,
            timestamp=timestamp,
            record_type='entrada',
            source='device',
            device_id=self.device.device_id
        )
        
        # Tentar criar registro duplicado
        device_record = {
            'id': 'REC003',
            'user_id': '001',
            'timestamp': timestamp.isoformat(),
            'type': 'in'
        }
        
        success = self.service._process_device_record(self.device, device_record)
        
        # Deve retornar True (ignorado como duplicado)
        self.assertTrue(success)
        
        # Verificar que apenas um registro existe
        count = TimeRecord.objects.filter(
            employee=self.employee,
            device_id=self.device.device_id
        ).count()
        
        self.assertEqual(count, 1)
    
    def test_map_device_record_type(self):
        """Testa mapeamento de tipos de registro"""
        mappings = [
            ('in', 'entrada'),
            ('out', 'saida'),
            ('break_out', 'saida_almoco'),
            ('break_in', 'volta_almoco'),
            ('overtime_in', 'entrada_extra'),
            ('overtime_out', 'saida_extra'),
            ('unknown', 'entrada'),  # Padrão
        ]
        
        for device_type, expected_type in mappings:
            result = self.service._map_device_record_type(device_type)
            self.assertEqual(result, expected_type)


class TCPDeviceProtocolTest(TransactionTestCase):
    """Testes para o protocolo TCP com dispositivos"""
    
    def setUp(self):
        # Criar dispositivo de teste
        self.device = Device.objects.create(
            device_id='TCP_TEST_001',
            name='Dispositivo TCP Teste',
            device_type='biometric',
            connection_type='tcp',
            ip_address='127.0.0.1',
            port=0,  # Será definido pelo servidor mock
            location='Teste',
            status='active'
        )
        
        # Iniciar servidor mock
        self.mock_server = MockTCPServer()
        port = self.mock_server.start()
        
        # Atualizar porta do dispositivo
        self.device.port = port
        self.device.save()
        
        self.protocol = TCPDeviceProtocol(self.device)
    
    def tearDown(self):
        if hasattr(self, 'mock_server'):
            self.mock_server.stop()
        if hasattr(self, 'protocol'):
            self.protocol.disconnect()
    
    def test_connect_success(self):
        """Testa conexão bem-sucedida"""
        # Configurar resposta de autenticação
        self.mock_server.set_response('AUTH', {'success': True})
        
        success = self.protocol.connect()
        self.assertTrue(success)
        self.assertIsNotNone(self.protocol.connection)
    
    def test_send_command_success(self):
        """Testa envio de comando bem-sucedido"""
        # Conectar primeiro
        self.mock_server.set_response('AUTH', {'success': True})
        self.protocol.connect()
        
        # Configurar resposta para comando de teste
        self.mock_server.set_response('TEST_COMMAND', {
            'success': True,
            'data': {'message': 'Comando executado'}
        })
        
        response = self.protocol.send_command('TEST_COMMAND', {'param': 'value'})
        
        self.assertTrue(response['success'])
        self.assertEqual(response['data']['message'], 'Comando executado')
        
        # Verificar se o comando foi recebido pelo servidor
        received_messages = self.mock_server.received_messages
        self.assertTrue(len(received_messages) >= 1)
        
        # Encontrar mensagem do comando de teste
        test_message = None
        for msg in received_messages:
            if msg.get('command') == 'TEST_COMMAND':
                test_message = msg
                break
        
        self.assertIsNotNone(test_message)
        self.assertEqual(test_message['data']['param'], 'value')
    
    def test_get_records_success(self):
        """Testa busca de registros bem-sucedida"""
        # Conectar primeiro
        self.mock_server.set_response('AUTH', {'success': True})
        self.protocol.connect()
        
        # Configurar resposta com registros
        mock_records = [
            {
                'id': 'REC001',
                'user_id': '001',
                'timestamp': '2024-01-15T08:00:00Z',
                'type': 'in'
            },
            {
                'id': 'REC002',
                'user_id': '001',
                'timestamp': '2024-01-15T12:00:00Z',
                'type': 'break_out'
            }
        ]
        
        self.mock_server.set_response('GET_RECORDS', {
            'success': True,
            'records': mock_records
        })
        
        records = self.protocol.get_records()
        
        self.assertEqual(len(records), 2)
        self.assertEqual(records[0]['id'], 'REC001')
        self.assertEqual(records[1]['type'], 'break_out')
    
    def test_send_user_data_success(self):
        """Testa envio de dados de usuário bem-sucedido"""
        # Conectar primeiro
        self.mock_server.set_response('AUTH', {'success': True})
        self.protocol.connect()
        
        # Configurar resposta para adicionar usuário
        self.mock_server.set_response('ADD_USER', {'success': True})
        
        employee_data = {
            'user_id': '001',
            'name': 'João Silva',
            'employee_code': 'EMP001'
        }
        
        success = self.protocol.send_user_data(employee_data)
        self.assertTrue(success)


class DeviceFallbackServiceTest(TestCase):
    """Testes para o serviço de fallback"""
    
    def setUp(self):
        self.device = Device.objects.create(
            device_id='FALLBACK_TEST_001',
            name='Dispositivo Fallback Teste',
            device_type='biometric',
            connection_type='tcp',
            location='Teste',
            status='active'
        )
        
        self.employee = Employee.objects.create(
            employee_code='EMP001',
            full_name='João Silva',
            cpf='12345678901',
            pis='12345678901',
            email='joao@test.com',
            department='TI',
            position='Desenvolvedor',
            status='ativo'
        )
        
        self.device_employee = DeviceEmployee.objects.create(
            device=self.device,
            employee=self.employee,
            device_user_id='001',
            is_active=True
        )
        
        self.service = DeviceFallbackService()
    
    def test_store_offline_record(self):
        """Testa armazenamento de registro offline"""
        record_data = {
            'id': 'OFF001',
            'user_id': '001',
            'timestamp': timezone.now().isoformat(),
            'type': 'in'
        }
        
        offline_record = self.service.store_offline_record(self.device, record_data)
        
        self.assertIsNotNone(offline_record)
        self.assertEqual(offline_record.device, self.device)
        self.assertEqual(offline_record.device_user_id, '001')
        self.assertEqual(offline_record.status, 'pending')
    
    def test_process_offline_records(self):
        """Testa processamento de registros offline"""
        # Criar registro offline
        offline_record = OfflineRecord.objects.create(
            device=self.device,
            device_user_id='001',
            device_timestamp=timezone.now(),
            record_type='entrada',
            device_record_id='OFF001',
            raw_data={
                'id': 'OFF001',
                'user_id': '001',
                'timestamp': timezone.now().isoformat(),
                'type': 'in'
            },
            status='pending'
        )
        
        results = self.service.process_offline_records(self.device)
        
        self.assertEqual(results['total'], 1)
        self.assertEqual(results['processed'], 1)
        self.assertEqual(results['failed'], 0)
        
        # Verificar se o registro foi processado
        offline_record.refresh_from_db()
        self.assertEqual(offline_record.status, 'processed')
        
        # Verificar se o TimeRecord foi criado
        time_record = TimeRecord.objects.filter(
            employee=self.employee,
            device_id=self.device.device_id
        ).first()
        
        self.assertIsNotNone(time_record)
    
    def test_cleanup_old_offline_records(self):
        """Testa limpeza de registros offline antigos"""
        # Criar registro antigo
        old_date = timezone.now() - timedelta(days=35)
        
        OfflineRecord.objects.create(
            device=self.device,
            device_user_id='001',
            device_timestamp=old_date,
            record_type='entrada',
            device_record_id='OLD001',
            raw_data={},
            status='processed',
            created_at=old_date
        )
        
        # Criar registro recente
        OfflineRecord.objects.create(
            device=self.device,
            device_user_id='001',
            device_timestamp=timezone.now(),
            record_type='entrada',
            device_record_id='NEW001',
            raw_data={},
            status='processed'
        )
        
        deleted_count = self.service.cleanup_old_offline_records(days=30)
        
        self.assertEqual(deleted_count, 1)
        
        # Verificar que apenas o registro recente permanece
        remaining_count = OfflineRecord.objects.count()
        self.assertEqual(remaining_count, 1)


class DeviceMonitoringServiceTest(TestCase):
    """Testes para o serviço de monitoramento"""
    
    def setUp(self):
        self.device = Device.objects.create(
            device_id='MONITOR_TEST_001',
            name='Dispositivo Monitor Teste',
            device_type='biometric',
            connection_type='tcp',
            location='Teste',
            status='active',
            is_online=True,
            last_heartbeat=timezone.now() - timedelta(minutes=5),
            last_sync=timezone.now() - timedelta(minutes=10)
        )
        
        self.service = DeviceMonitoringService()
    
    def test_check_device_health_healthy(self):
        """Testa verificação de saúde de dispositivo saudável"""
        # Atualizar timestamps para dispositivo saudável
        self.device.last_heartbeat = timezone.now() - timedelta(minutes=2)
        self.device.last_sync = timezone.now() - timedelta(minutes=3)
        self.device.save()
        
        health = self.service.check_device_health(self.device)
        
        self.assertEqual(health['overall_status'], 'healthy')
        self.assertEqual(len(health['issues']), 0)
    
    def test_check_device_health_offline(self):
        """Testa verificação de dispositivo offline"""
        # Simular dispositivo offline há muito tempo
        self.device.last_heartbeat = timezone.now() - timedelta(hours=2)
        self.device.is_online = False
        self.device.save()
        
        health = self.service.check_device_health(self.device)
        
        self.assertEqual(health['overall_status'], 'critical')
        self.assertTrue(any(issue['type'] == 'offline' for issue in health['issues']))
    
    def test_check_device_health_sync_delay(self):
        """Testa verificação de atraso na sincronização"""
        # Simular atraso na sincronização
        self.device.last_sync = timezone.now() - timedelta(hours=1)
        self.device.sync_interval = 300  # 5 minutos
        self.device.save()
        
        health = self.service.check_device_health(self.device)
        
        self.assertIn(health['overall_status'], ['warning', 'minor_issues'])
        self.assertTrue(any(issue['type'] == 'sync_delay' for issue in health['issues']))
    
    def test_get_devices_summary(self):
        """Testa resumo de todos os dispositivos"""
        # Criar dispositivo adicional offline
        Device.objects.create(
            device_id='OFFLINE_DEVICE',
            name='Dispositivo Offline',
            device_type='rfid',
            connection_type='tcp',
            location='Teste',
            status='active',
            is_online=False
        )
        
        summary = self.service.get_devices_summary()
        
        self.assertEqual(summary['total_devices'], 2)
        self.assertEqual(summary['online_devices'], 1)
        self.assertEqual(summary['offline_devices'], 1)
        self.assertEqual(summary['active_devices'], 2)
        self.assertEqual(len(summary['devices_status']), 2)


class DeviceAPITest(APITestCase):
    """Testes para as APIs de dispositivos"""
    
    def setUp(self):
        # Criar usuário e fazer login
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        
        self.user_profile, created = UserProfile.objects.get_or_create(
            user=self.user,
            defaults={'profile_type': 'rh'}
        )
        
        self.client.force_authenticate(user=self.user)
        
        # Criar dispositivo de teste
        self.device = Device.objects.create(
            device_id='API_TEST_001',
            name='Dispositivo API Teste',
            device_type='biometric',
            connection_type='tcp',
            ip_address='127.0.0.1',
            port=9999,
            location='Teste',
            status='active'
        )
        
        # Criar funcionário
        self.employee = Employee.objects.create(
            employee_code='EMP001',
            full_name='João Silva',
            cpf='12345678901',
            pis='12345678901',
            email='joao@test.com',
            department='TI',
            position='Desenvolvedor',
            status='ativo'
        )
    
    def test_device_list(self):
        """Testa listagem de dispositivos"""
        url = reverse('controle_ponto:device-list')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['device_id'], 'API_TEST_001')
    
    @patch('controle_ponto.device_services.DeviceIntegrationService.test_device_connection')
    def test_device_test_connection(self, mock_test):
        """Testa endpoint de teste de conexão"""
        mock_test.return_value = {
            'success': True,
            'message': 'Conexão estabelecida com sucesso',
            'device_info': {'firmware': '1.0.0'},
            'response_time': 150.5
        }
        
        url = reverse('controle_ponto:device-test-connection', kwargs={'pk': self.device.pk})
        response = self.client.post(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])
        self.assertEqual(response.data['response_time'], 150.5)
    
    @patch('controle_ponto.device_services.DeviceIntegrationService.sync_device_records')
    def test_device_sync_records(self, mock_sync):
        """Testa endpoint de sincronização de registros"""
        # Criar mock do sync log
        sync_log = DeviceSyncLog.objects.create(
            device=self.device,
            sync_type='manual',
            status='success',
            records_received=5,
            records_processed=5,
            records_failed=0,
            started_at=timezone.now(),
            completed_at=timezone.now(),
            duration_seconds=30
        )
        
        mock_sync.return_value = sync_log
        
        url = reverse('controle_ponto:device-sync-records', kwargs={'pk': self.device.pk})
        response = self.client.post(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'success')
        self.assertEqual(response.data['records_processed'], 5)
    
    def test_device_heartbeat(self):
        """Testa endpoint de heartbeat"""
        url = reverse('controle_ponto:device-heartbeat')
        data = {
            'device_id': self.device.device_id,
            'firmware_version': '1.2.0'
        }
        
        response = self.client.post(url, data)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['device_id'], self.device.device_id)
        
        # Verificar se o dispositivo foi atualizado
        self.device.refresh_from_db()
        self.assertTrue(self.device.is_online)
        self.assertEqual(self.device.firmware_version, '1.2.0')
    
    def test_device_records_endpoint(self):
        """Testa endpoint para receber registros dos dispositivos"""
        # Criar associação dispositivo-funcionário
        DeviceEmployee.objects.create(
            device=self.device,
            employee=self.employee,
            device_user_id='001',
            is_active=True
        )
        
        url = reverse('controle_ponto:device-records')
        data = {
            'device_id': self.device.device_id,
            'records': [
                {
                    'user_id': '001',
                    'timestamp': timezone.now().isoformat(),
                    'type': 'in',
                    'id': 'REC001'
                }
            ]
        }
        
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['results']['processed'], 1)
        self.assertEqual(response.data['results']['failed'], 0)
        
        # Verificar se o registro foi criado
        time_record = TimeRecord.objects.filter(
            employee=self.employee,
            device_id=self.device.device_id
        ).first()
        
        self.assertIsNotNone(time_record)
        self.assertEqual(time_record.record_type, 'entrada')
    
    def test_offline_records_list(self):
        """Testa listagem de registros offline"""
        # Criar registro offline
        OfflineRecord.objects.create(
            device=self.device,
            device_user_id='001',
            device_timestamp=timezone.now(),
            record_type='entrada',
            device_record_id='OFF001',
            raw_data={},
            status='pending'
        )
        
        url = reverse('controle_ponto:offline-records')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total_pending'], 1)
        self.assertEqual(len(response.data['records']), 1)
    
    def test_device_monitoring(self):
        """Testa endpoint de monitoramento"""
        url = reverse('controle_ponto:device-monitoring')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total_devices'], 1)
        self.assertIn('devices_status', response.data)


class DeviceIntegrationEndToEndTest(TransactionTestCase):
    """Testes end-to-end de integração com dispositivos"""
    
    def setUp(self):
        # Criar usuário
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        
        self.user_profile, created = UserProfile.objects.get_or_create(
            user=self.user,
            defaults={'profile_type': 'rh'}
        )
        
        # Criar funcionário
        self.employee = Employee.objects.create(
            employee_code='EMP001',
            full_name='João Silva',
            cpf='12345678901',
            pis='12345678901',
            email='joao@test.com',
            department='TI',
            position='Desenvolvedor',
            status='ativo'
        )
        
        # Iniciar servidor mock
        self.mock_server = MockTCPServer()
        port = self.mock_server.start()
        
        # Criar dispositivo
        self.device = Device.objects.create(
            device_id='E2E_TEST_001',
            name='Dispositivo E2E Teste',
            device_type='biometric',
            connection_type='tcp',
            ip_address='127.0.0.1',
            port=port,
            location='Teste',
            status='active',
            auto_sync_enabled=True
        )
        
        # Associar funcionário ao dispositivo
        self.device_employee = DeviceEmployee.objects.create(
            device=self.device,
            employee=self.employee,
            device_user_id='001',
            is_active=True
        )
        
        self.service = DeviceIntegrationService()
    
    def tearDown(self):
        if hasattr(self, 'mock_server'):
            self.mock_server.stop()
    
    def test_complete_sync_workflow(self):
        """Testa fluxo completo de sincronização"""
        # Configurar respostas do servidor mock
        self.mock_server.set_response('AUTH', {'success': True})
        self.mock_server.set_response('GET_RECORDS', {
            'success': True,
            'records': [
                {
                    'id': 'REC001',
                    'user_id': '001',
                    'timestamp': timezone.now().isoformat(),
                    'type': 'in'
                },
                {
                    'id': 'REC002',
                    'user_id': '001',
                    'timestamp': (timezone.now() + timedelta(hours=4)).isoformat(),
                    'type': 'break_out'
                },
                {
                    'id': 'REC003',
                    'user_id': '001',
                    'timestamp': (timezone.now() + timedelta(hours=5)).isoformat(),
                    'type': 'break_in'
                },
                {
                    'id': 'REC004',
                    'user_id': '001',
                    'timestamp': (timezone.now() + timedelta(hours=8)).isoformat(),
                    'type': 'out'
                }
            ]
        })
        
        # Executar sincronização
        sync_log = self.service.sync_device_records(self.device)
        
        # Verificar resultado da sincronização
        self.assertEqual(sync_log.status, 'success')
        self.assertEqual(sync_log.records_received, 4)
        self.assertEqual(sync_log.records_processed, 4)
        self.assertEqual(sync_log.records_failed, 0)
        
        # Verificar se os registros foram criados
        time_records = TimeRecord.objects.filter(
            employee=self.employee,
            device_id=self.device.device_id
        ).order_by('timestamp')
        
        self.assertEqual(time_records.count(), 4)
        
        # Verificar tipos de registro
        expected_types = ['entrada', 'saida_almoco', 'volta_almoco', 'saida']
        actual_types = [record.record_type for record in time_records]
        
        self.assertEqual(actual_types, expected_types)
        
        # Verificar se o dispositivo foi atualizado
        self.device.refresh_from_db()
        self.assertTrue(self.device.is_online)
        self.assertIsNotNone(self.device.last_sync)
        self.assertIsNotNone(self.device.last_heartbeat)
    
    def test_sync_with_fallback(self):
        """Testa sincronização com fallback para registros offline"""
        # Simular falha na conexão inicial
        original_port = self.device.port
        self.device.port = 99999  # Porta inválida
        self.device.save()
        
        # Criar registros offline manualmente
        offline_records_data = [
            {
                'id': 'OFF001',
                'user_id': '001',
                'timestamp': timezone.now().isoformat(),
                'type': 'in'
            },
            {
                'id': 'OFF002',
                'user_id': '001',
                'timestamp': (timezone.now() + timedelta(hours=8)).isoformat(),
                'type': 'out'
            }
        ]
        
        fallback_service = DeviceFallbackService()
        
        for record_data in offline_records_data:
            fallback_service.store_offline_record(self.device, record_data)
        
        # Verificar que os registros offline foram criados
        offline_count = OfflineRecord.objects.filter(
            device=self.device,
            status='pending'
        ).count()
        
        self.assertEqual(offline_count, 2)
        
        # Restaurar conexão e processar registros offline
        self.device.port = original_port
        self.device.save()
        
        results = fallback_service.process_offline_records(self.device)
        
        # Verificar processamento
        self.assertEqual(results['processed'], 2)
        self.assertEqual(results['failed'], 0)
        
        # Verificar se os TimeRecords foram criados
        time_records = TimeRecord.objects.filter(
            employee=self.employee,
            device_id=self.device.device_id
        ).count()
        
        self.assertEqual(time_records, 2)