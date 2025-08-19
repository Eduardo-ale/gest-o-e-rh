import socket
import json
import time
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from django.utils import timezone
from django.db import transaction
from django.core.exceptions import ValidationError
from authentication.models import Employee
from .models import TimeRecord
from .device_models import Device, DeviceEmployee, DeviceSyncLog, OfflineRecord
from .services import TimeTrackingService


logger = logging.getLogger(__name__)


class DeviceProtocol:
    """Classe base para protocolos de comunicação com dispositivos"""
    
    def __init__(self, device: Device):
        self.device = device
        self.connection = None
        self.timeout = 30  # segundos
    
    def connect(self) -> bool:
        """Estabelece conexão com o dispositivo"""
        raise NotImplementedError("Subclasses devem implementar connect()")
    
    def disconnect(self):
        """Fecha conexão com o dispositivo"""
        raise NotImplementedError("Subclasses devem implementar disconnect()")
    
    def send_command(self, command: str, data: Dict = None) -> Dict:
        """Envia comando para o dispositivo"""
        raise NotImplementedError("Subclasses devem implementar send_command()")
    
    def get_records(self, start_time: datetime = None, end_time: datetime = None) -> List[Dict]:
        """Busca registros do dispositivo"""
        raise NotImplementedError("Subclasses devem implementar get_records()")
    
    def send_user_data(self, employee_data: Dict) -> bool:
        """Envia dados de usuário para o dispositivo"""
        raise NotImplementedError("Subclasses devem implementar send_user_data()")
    
    def delete_user_data(self, device_user_id: str) -> bool:
        """Remove dados de usuário do dispositivo"""
        raise NotImplementedError("Subclasses devem implementar delete_user_data()")
    
    def get_device_info(self) -> Dict:
        """Obtém informações do dispositivo"""
        raise NotImplementedError("Subclasses devem implementar get_device_info()")


class TCPDeviceProtocol(DeviceProtocol):
    """Protocolo TCP/IP para dispositivos de ponto"""
    
    def connect(self) -> bool:
        """Estabelece conexão TCP com o dispositivo"""
        try:
            if not self.device.ip_address or not self.device.port:
                raise ValueError("IP e porta são obrigatórios para conexão TCP")
            
            self.connection = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.connection.settimeout(self.timeout)
            self.connection.connect((self.device.ip_address, self.device.port))
            
            # Enviar handshake se necessário
            if self.device.auth_key:
                auth_response = self.send_command("AUTH", {"key": self.device.auth_key})
                if not auth_response.get("success"):
                    raise ConnectionError("Falha na autenticação")
            
            logger.info(f"Conectado ao dispositivo {self.device.device_id}")
            return True
            
        except Exception as e:
            logger.error(f"Erro ao conectar com dispositivo {self.device.device_id}: {e}")
            if self.connection:
                self.connection.close()
                self.connection = None
            return False
    
    def disconnect(self):
        """Fecha conexão TCP"""
        if self.connection:
            try:
                self.connection.close()
            except:
                pass
            finally:
                self.connection = None
    
    def send_command(self, command: str, data: Dict = None) -> Dict:
        """Envia comando via TCP"""
        if not self.connection:
            raise ConnectionError("Não conectado ao dispositivo")
        
        try:
            # Preparar mensagem
            message = {
                "command": command,
                "timestamp": timezone.now().isoformat(),
                "data": data or {}
            }
            
            # Serializar e enviar
            message_json = json.dumps(message)
            message_bytes = message_json.encode('utf-8')
            
            # Enviar tamanho da mensagem primeiro (4 bytes)
            size_bytes = len(message_bytes).to_bytes(4, byteorder='big')
            self.connection.sendall(size_bytes + message_bytes)
            
            # Receber resposta
            response_size_bytes = self.connection.recv(4)
            if len(response_size_bytes) != 4:
                raise ConnectionError("Resposta incompleta do dispositivo")
            
            response_size = int.from_bytes(response_size_bytes, byteorder='big')
            response_bytes = self.connection.recv(response_size)
            
            if len(response_bytes) != response_size:
                raise ConnectionError("Dados de resposta incompletos")
            
            response = json.loads(response_bytes.decode('utf-8'))
            return response
            
        except Exception as e:
            logger.error(f"Erro ao enviar comando {command}: {e}")
            raise
    
    def get_records(self, start_time: datetime = None, end_time: datetime = None) -> List[Dict]:
        """Busca registros via TCP"""
        try:
            filters = {}
            if start_time:
                filters['start_time'] = start_time.isoformat()
            if end_time:
                filters['end_time'] = end_time.isoformat()
            
            response = self.send_command("GET_RECORDS", filters)
            
            if response.get("success"):
                return response.get("records", [])
            else:
                raise Exception(f"Erro do dispositivo: {response.get('error', 'Erro desconhecido')}")
                
        except Exception as e:
            logger.error(f"Erro ao buscar registros: {e}")
            raise
    
    def send_user_data(self, employee_data: Dict) -> bool:
        """Envia dados de usuário via TCP"""
        try:
            response = self.send_command("ADD_USER", employee_data)
            return response.get("success", False)
        except Exception as e:
            logger.error(f"Erro ao enviar dados do usuário: {e}")
            return False
    
    def delete_user_data(self, device_user_id: str) -> bool:
        """Remove usuário via TCP"""
        try:
            response = self.send_command("DELETE_USER", {"user_id": device_user_id})
            return response.get("success", False)
        except Exception as e:
            logger.error(f"Erro ao remover usuário: {e}")
            return False
    
    def get_device_info(self) -> Dict:
        """Obtém informações do dispositivo via TCP"""
        try:
            response = self.send_command("GET_INFO")
            if response.get("success"):
                return response.get("info", {})
            return {}
        except Exception as e:
            logger.error(f"Erro ao obter informações do dispositivo: {e}")
            return {}


class DeviceIntegrationService:
    """Serviço principal para integração com dispositivos de ponto"""
    
    def __init__(self):
        self.time_service = TimeTrackingService()
        self.protocols = {
            'tcp': TCPDeviceProtocol,
            # Outros protocolos podem ser adicionados aqui
        }
    
    def get_protocol(self, device: Device) -> DeviceProtocol:
        """Retorna instância do protocolo apropriado para o dispositivo"""
        protocol_class = self.protocols.get(device.connection_type)
        if not protocol_class:
            raise ValueError(f"Protocolo {device.connection_type} não suportado")
        
        return protocol_class(device)
    
    def sync_device_records(self, device: Device, start_time: datetime = None, end_time: datetime = None) -> DeviceSyncLog:
        """Sincroniza registros de um dispositivo"""
        sync_log = DeviceSyncLog.objects.create(
            device=device,
            sync_type='manual',
            status='failed',  # Será atualizado no final
            started_at=timezone.now()
        )
        
        try:
            protocol = self.get_protocol(device)
            
            # Conectar ao dispositivo
            if not protocol.connect():
                raise ConnectionError("Falha ao conectar com o dispositivo")
            
            try:
                # Buscar registros do dispositivo
                device_records = protocol.get_records(start_time, end_time)
                sync_log.records_received = len(device_records)
                
                # Processar cada registro
                processed_count = 0
                failed_count = 0
                
                for device_record in device_records:
                    try:
                        success = self._process_device_record(device, device_record)
                        if success:
                            processed_count += 1
                        else:
                            failed_count += 1
                    except Exception as e:
                        logger.error(f"Erro ao processar registro: {e}")
                        failed_count += 1
                
                sync_log.records_processed = processed_count
                sync_log.records_failed = failed_count
                sync_log.status = 'success' if failed_count == 0 else 'partial'
                
                # Atualizar última sincronização do dispositivo
                device.last_sync = timezone.now()
                device.update_heartbeat()
                device.save(update_fields=['last_sync'])
                
            finally:
                protocol.disconnect()
                
        except Exception as e:
            sync_log.error_message = str(e)
            sync_log.status = 'failed'
            logger.error(f"Erro na sincronização do dispositivo {device.device_id}: {e}")
        
        finally:
            sync_log.completed_at = timezone.now()
            sync_log.calculate_duration()
            sync_log.save()
        
        return sync_log
    
    def _process_device_record(self, device: Device, device_record: Dict) -> bool:
        """Processa um registro individual do dispositivo"""
        try:
            # Buscar funcionário pelo ID do dispositivo
            device_employee = DeviceEmployee.objects.filter(
                device=device,
                device_user_id=device_record.get('user_id'),
                is_active=True
            ).first()
            
            if not device_employee:
                logger.warning(f"Funcionário não encontrado para user_id {device_record.get('user_id')} no dispositivo {device.device_id}")
                return False
            
            # Converter timestamp do dispositivo
            device_timestamp_str = device_record.get('timestamp')
            if not device_timestamp_str:
                logger.error("Timestamp não encontrado no registro do dispositivo")
                return False
            
            try:
                device_timestamp = datetime.fromisoformat(device_timestamp_str.replace('Z', '+00:00'))
            except ValueError:
                logger.error(f"Formato de timestamp inválido: {device_timestamp_str}")
                return False
            
            # Verificar se já existe registro similar
            existing_record = TimeRecord.objects.filter(
                employee=device_employee.employee,
                timestamp__range=[
                    device_timestamp - timedelta(minutes=1),
                    device_timestamp + timedelta(minutes=1)
                ],
                device_id=device.device_id
            ).first()
            
            if existing_record:
                logger.info(f"Registro duplicado ignorado: {device_timestamp}")
                return True
            
            # Determinar tipo de registro
            record_type = self._map_device_record_type(device_record.get('type', 'entrada'))
            
            # Criar registro usando o serviço de ponto
            time_record = self.time_service.record_time(
                employee=device_employee.employee,
                timestamp=device_timestamp,
                record_type=record_type,
                source='device',
                location=device.location,
                device_id=device.device_id,
                metadata={
                    'device_record_id': device_record.get('id'),
                    'device_user_id': device_record.get('user_id'),
                    'raw_data': device_record
                }
            )
            
            # Atualizar último uso do funcionário no dispositivo
            device_employee.last_used = device_timestamp
            device_employee.save(update_fields=['last_used'])
            
            return True
            
        except Exception as e:
            logger.error(f"Erro ao processar registro do dispositivo: {e}")
            return False
    
    def _map_device_record_type(self, device_type: str) -> str:
        """Mapeia tipos de registro do dispositivo para tipos do sistema"""
        mapping = {
            'in': 'entrada',
            'out': 'saida',
            'break_out': 'saida_almoco',
            'break_in': 'volta_almoco',
            'overtime_in': 'entrada_extra',
            'overtime_out': 'saida_extra',
            'entrada': 'entrada',
            'saida': 'saida',
        }
        return mapping.get(device_type.lower(), 'entrada')
    
    def sync_employee_to_device(self, device: Device, employee: Employee) -> bool:
        """Sincroniza dados de funcionário para o dispositivo"""
        try:
            protocol = self.get_protocol(device)
            
            if not protocol.connect():
                return False
            
            try:
                # Buscar ou criar associação dispositivo-funcionário
                device_employee, created = DeviceEmployee.objects.get_or_create(
                    device=device,
                    employee=employee,
                    defaults={
                        'device_user_id': str(employee.employee_code),
                        'is_active': True
                    }
                )
                
                # Preparar dados do funcionário
                employee_data = {
                    'user_id': device_employee.device_user_id,
                    'name': employee.full_name,
                    'employee_code': employee.employee_code,
                    'department': employee.department,
                    'is_active': employee.status == 'ativo'
                }
                
                # Adicionar dados específicos do tipo de dispositivo
                if device.device_type == 'rfid' and device_employee.rfid_card_number:
                    employee_data['card_number'] = device_employee.rfid_card_number
                elif device.device_type == 'pin' and device_employee.pin_code:
                    employee_data['pin'] = device_employee.pin_code
                
                # Enviar para o dispositivo
                success = protocol.send_user_data(employee_data)
                
                if success:
                    logger.info(f"Funcionário {employee.full_name} sincronizado com dispositivo {device.device_id}")
                else:
                    logger.error(f"Falha ao sincronizar funcionário {employee.full_name} com dispositivo {device.device_id}")
                
                return success
                
            finally:
                protocol.disconnect()
                
        except Exception as e:
            logger.error(f"Erro ao sincronizar funcionário para dispositivo: {e}")
            return False
    
    def remove_employee_from_device(self, device: Device, employee: Employee) -> bool:
        """Remove funcionário do dispositivo"""
        try:
            device_employee = DeviceEmployee.objects.filter(
                device=device,
                employee=employee
            ).first()
            
            if not device_employee:
                return True  # Já não existe
            
            protocol = self.get_protocol(device)
            
            if not protocol.connect():
                return False
            
            try:
                success = protocol.delete_user_data(device_employee.device_user_id)
                
                if success:
                    device_employee.is_active = False
                    device_employee.save()
                    logger.info(f"Funcionário {employee.full_name} removido do dispositivo {device.device_id}")
                
                return success
                
            finally:
                protocol.disconnect()
                
        except Exception as e:
            logger.error(f"Erro ao remover funcionário do dispositivo: {e}")
            return False
    
    def test_device_connection(self, device: Device) -> Dict:
        """Testa conexão com o dispositivo"""
        result = {
            'success': False,
            'message': '',
            'device_info': {},
            'response_time': 0
        }
        
        start_time = time.time()
        
        try:
            protocol = self.get_protocol(device)
            
            if protocol.connect():
                try:
                    device_info = protocol.get_device_info()
                    result['device_info'] = device_info
                    result['success'] = True
                    result['message'] = 'Conexão estabelecida com sucesso'
                    
                    # Atualizar heartbeat
                    device.update_heartbeat()
                    
                finally:
                    protocol.disconnect()
            else:
                result['message'] = 'Falha ao conectar com o dispositivo'
                device.mark_offline()
                
        except Exception as e:
            result['message'] = f'Erro na conexão: {str(e)}'
            device.mark_offline()
        
        result['response_time'] = round((time.time() - start_time) * 1000, 2)  # ms
        
        return result
    
    def sync_all_active_devices(self) -> List[DeviceSyncLog]:
        """Sincroniza todos os dispositivos ativos"""
        active_devices = Device.objects.filter(
            status='active',
            auto_sync_enabled=True
        )
        
        sync_logs = []
        
        for device in active_devices:
            try:
                # Calcular período de sincronização baseado na última sync
                start_time = device.last_sync
                if not start_time:
                    # Se nunca sincronizou, buscar últimas 24 horas
                    start_time = timezone.now() - timedelta(hours=24)
                
                sync_log = self.sync_device_records(device, start_time)
                sync_logs.append(sync_log)
                
            except Exception as e:
                logger.error(f"Erro ao sincronizar dispositivo {device.device_id}: {e}")
        
        return sync_logs


class DeviceFallbackService:
    """Serviço para gerenciar fallback em caso de falhas de rede"""
    
    def __init__(self):
        self.max_retry_attempts = 3
        self.retry_delay = 60  # segundos
    
    def store_offline_record(self, device: Device, record_data: Dict) -> OfflineRecord:
        """Armazena registro offline para processamento posterior"""
        offline_record = OfflineRecord.objects.create(
            device=device,
            device_user_id=record_data.get('user_id', ''),
            device_timestamp=datetime.fromisoformat(record_data.get('timestamp', timezone.now().isoformat())),
            record_type=record_data.get('type', 'entrada'),
            device_record_id=record_data.get('id', ''),
            raw_data=record_data,
            status='pending'
        )
        
        logger.info(f"Registro offline armazenado: {offline_record.id}")
        return offline_record
    
    def process_offline_records(self, device: Device = None) -> Dict:
        """Processa registros offline pendentes"""
        queryset = OfflineRecord.objects.filter(status='pending')
        
        if device:
            queryset = queryset.filter(device=device)
        
        results = {
            'processed': 0,
            'failed': 0,
            'total': queryset.count()
        }
        
        integration_service = DeviceIntegrationService()
        
        for offline_record in queryset:
            try:
                # Tentar processar o registro
                success = integration_service._process_device_record(
                    offline_record.device,
                    offline_record.raw_data
                )
                
                if success:
                    offline_record.status = 'processed'
                    offline_record.processed_at = timezone.now()
                    results['processed'] += 1
                else:
                    offline_record.status = 'failed'
                    offline_record.error_message = 'Falha no processamento'
                    results['failed'] += 1
                
                offline_record.save()
                
            except Exception as e:
                offline_record.status = 'failed'
                offline_record.error_message = str(e)
                offline_record.save()
                results['failed'] += 1
                logger.error(f"Erro ao processar registro offline {offline_record.id}: {e}")
        
        return results
    
    def cleanup_old_offline_records(self, days: int = 30):
        """Remove registros offline antigos"""
        cutoff_date = timezone.now() - timedelta(days=days)
        
        deleted_count = OfflineRecord.objects.filter(
            created_at__lt=cutoff_date,
            status__in=['processed', 'failed']
        ).delete()[0]
        
        logger.info(f"Removidos {deleted_count} registros offline antigos")
        return deleted_count


class DeviceMonitoringService:
    """Serviço para monitoramento de dispositivos"""
    
    def check_device_health(self, device: Device) -> Dict:
        """Verifica saúde do dispositivo"""
        health_status = {
            'device_id': device.device_id,
            'is_online': device.is_online,
            'last_heartbeat': device.last_heartbeat,
            'last_sync': device.last_sync,
            'status': device.status,
            'issues': []
        }
        
        now = timezone.now()
        
        # Verificar se está offline há muito tempo
        if device.last_heartbeat:
            offline_duration = now - device.last_heartbeat
            if offline_duration > timedelta(minutes=10):
                health_status['issues'].append({
                    'type': 'offline',
                    'message': f'Dispositivo offline há {offline_duration}',
                    'severity': 'high' if offline_duration > timedelta(hours=1) else 'medium'
                })
        
        # Verificar última sincronização
        if device.last_sync:
            sync_delay = now - device.last_sync
            expected_interval = timedelta(seconds=device.sync_interval * 2)  # 2x o intervalo normal
            
            if sync_delay > expected_interval:
                health_status['issues'].append({
                    'type': 'sync_delay',
                    'message': f'Última sincronização há {sync_delay}',
                    'severity': 'medium'
                })
        
        # Verificar registros offline pendentes
        pending_offline = OfflineRecord.objects.filter(
            device=device,
            status='pending'
        ).count()
        
        if pending_offline > 0:
            health_status['issues'].append({
                'type': 'offline_records',
                'message': f'{pending_offline} registros offline pendentes',
                'severity': 'low' if pending_offline < 10 else 'medium'
            })
        
        # Determinar status geral
        if not health_status['issues']:
            health_status['overall_status'] = 'healthy'
        elif any(issue['severity'] == 'high' for issue in health_status['issues']):
            health_status['overall_status'] = 'critical'
        elif any(issue['severity'] == 'medium' for issue in health_status['issues']):
            health_status['overall_status'] = 'warning'
        else:
            health_status['overall_status'] = 'minor_issues'
        
        return health_status
    
    def get_devices_summary(self) -> Dict:
        """Retorna resumo do status de todos os dispositivos"""
        devices = Device.objects.all()
        
        summary = {
            'total_devices': devices.count(),
            'online_devices': devices.filter(is_online=True).count(),
            'offline_devices': devices.filter(is_online=False).count(),
            'active_devices': devices.filter(status='active').count(),
            'inactive_devices': devices.filter(status='inactive').count(),
            'devices_with_issues': 0,
            'pending_offline_records': OfflineRecord.objects.filter(status='pending').count(),
            'devices_status': []
        }
        
        for device in devices:
            health = self.check_device_health(device)
            summary['devices_status'].append(health)
            
            if health['overall_status'] in ['warning', 'critical']:
                summary['devices_with_issues'] += 1
        
        return summary