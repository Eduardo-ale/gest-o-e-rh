from datetime import datetime, date
from django.test import TestCase
from django.utils import timezone
from authentication.models import Employee, User, UserProfile
from .models import TimeRecord
from .device_models import Device, DeviceEmployee
from .device_services import DeviceIntegrationService


class SimpleDeviceTest(TestCase):
    """Teste simples para verificar a integração com dispositivos"""
    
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
            birth_date=date(1990, 1, 1),
            hire_date=date(2020, 1, 1),
            email='joao@test.com',
            department='TI',
            position='Desenvolvedor',
            base_salary=5000.00,
            status='ativo'
        )
        
        # Criar dispositivo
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
    
    def test_device_creation(self):
        """Testa criação de dispositivo"""
        self.assertEqual(self.device.device_id, 'TEST_DEVICE_001')
        self.assertEqual(self.device.name, 'Dispositivo de Teste')
        self.assertEqual(self.device.status, 'active')
    
    def test_device_employee_association(self):
        """Testa associação funcionário-dispositivo"""
        self.assertEqual(self.device_employee.device, self.device)
        self.assertEqual(self.device_employee.employee, self.employee)
        self.assertEqual(self.device_employee.device_user_id, '001')
        self.assertTrue(self.device_employee.is_active)