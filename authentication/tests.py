import uuid
from datetime import date, timedelta
from django.test import TestCase, RequestFactory
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.utils import timezone
from .models import Role, Permission, RolePermission, UserProfile, Employee, AuditLog


class RoleModelTest(TestCase):
    """Testes para o modelo Role"""

    def setUp(self):
        self.role_data = {
            'name': 'Gestor',
            'description': 'Papel de gestor de equipe',
            'is_active': True
        }

    def test_create_role(self):
        """Testa criação de um papel"""
        role = Role.objects.create(**self.role_data)
        self.assertEqual(role.name, 'Gestor')
        self.assertEqual(role.description, 'Papel de gestor de equipe')
        self.assertTrue(role.is_active)
        self.assertIsInstance(role.id, uuid.UUID)

    def test_role_str_representation(self):
        """Testa representação string do papel"""
        role = Role.objects.create(**self.role_data)
        self.assertEqual(str(role), 'Gestor')

    def test_role_unique_name(self):
        """Testa que o nome do papel deve ser único"""
        Role.objects.create(**self.role_data)
        with self.assertRaises(IntegrityError):
            Role.objects.create(**self.role_data)

    def test_role_ordering(self):
        """Testa ordenação dos papéis por nome"""
        Role.objects.create(name='Zebra')
        Role.objects.create(name='Alpha')
        roles = Role.objects.all()
        self.assertEqual(roles[0].name, 'Alpha')
        self.assertEqual(roles[1].name, 'Zebra')


class PermissionModelTest(TestCase):
    """Testes para o modelo Permission"""

    def setUp(self):
        self.permission_data = {
            'name': 'Visualizar Folha',
            'codename': 'view_payroll',
            'description': 'Permissão para visualizar folha de pagamento',
            'module': 'folha_pagamento',
            'is_active': True
        }

    def test_create_permission(self):
        """Testa criação de uma permissão"""
        permission = Permission.objects.create(**self.permission_data)
        self.assertEqual(permission.name, 'Visualizar Folha')
        self.assertEqual(permission.codename, 'view_payroll')
        self.assertEqual(permission.module, 'folha_pagamento')
        self.assertTrue(permission.is_active)

    def test_permission_str_representation(self):
        """Testa representação string da permissão"""
        permission = Permission.objects.create(**self.permission_data)
        self.assertEqual(str(permission), 'folha_pagamento - Visualizar Folha')

    def test_permission_unique_constraints(self):
        """Testa que nome e codename devem ser únicos"""
        from django.db import transaction
        
        Permission.objects.create(**self.permission_data)
        
        # Teste nome único
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Permission.objects.create(**self.permission_data)
        
        # Teste codename único
        permission_data_2 = self.permission_data.copy()
        permission_data_2['name'] = 'Outro Nome'
        permission_data_2['codename'] = 'view_payroll'  # Mesmo codename
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Permission.objects.create(**permission_data_2)


class RolePermissionModelTest(TestCase):
    """Testes para o modelo RolePermission"""

    def setUp(self):
        self.role = Role.objects.create(name='Gestor')
        self.permission = Permission.objects.create(
            name='Visualizar Folha',
            codename='view_payroll',
            module='folha_pagamento'
        )

    def test_create_role_permission(self):
        """Testa criação de relacionamento papel-permissão"""
        role_permission = RolePermission.objects.create(
            role=self.role,
            permission=self.permission
        )
        self.assertEqual(role_permission.role, self.role)
        self.assertEqual(role_permission.permission, self.permission)

    def test_role_permission_unique_together(self):
        """Testa que a combinação papel-permissão deve ser única"""
        RolePermission.objects.create(role=self.role, permission=self.permission)
        with self.assertRaises(IntegrityError):
            RolePermission.objects.create(role=self.role, permission=self.permission)

    def test_role_permission_str_representation(self):
        """Testa representação string do relacionamento"""
        role_permission = RolePermission.objects.create(
            role=self.role,
            permission=self.permission
        )
        self.assertEqual(str(role_permission), 'Gestor - Visualizar Folha')


class UserProfileModelTest(TestCase):
    """Testes para o modelo UserProfile"""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            first_name='João',
            last_name='Silva'
        )
        self.role = Role.objects.create(name='Colaborador')
        self.permission = Permission.objects.create(
            name='Visualizar Próprio Perfil',
            codename='view_own_profile',
            module='authentication'
        )
        RolePermission.objects.create(role=self.role, permission=self.permission)

    def test_create_user_profile(self):
        """Testa criação de perfil de usuário"""
        # Usa o profile criado automaticamente e atualiza os campos
        profile = self.user.profile
        profile.employee_code = 'EMP001'
        profile.profile_type = 'colaborador'
        profile.phone = '+5511999999999'
        profile.save()
        self.assertEqual(profile.user, self.user)
        self.assertEqual(profile.employee_code, 'EMP001')
        self.assertEqual(profile.profile_type, 'colaborador')
        self.assertTrue(profile.is_active)

    def test_user_profile_str_representation(self):
        """Testa representação string do perfil"""
        profile = self.user.profile
        profile.profile_type = 'colaborador'
        profile.save()
        self.assertEqual(str(profile), 'João Silva (Colaborador)')

    def test_get_permissions(self):
        """Testa obtenção de permissões do usuário"""
        profile = self.user.profile
        profile.roles.add(self.role)
        
        permissions = profile.get_permissions()
        self.assertIn('view_own_profile', permissions)

    def test_has_permission(self):
        """Testa verificação de permissão específica"""
        profile = self.user.profile
        profile.roles.add(self.role)
        
        self.assertTrue(profile.has_permission('view_own_profile'))
        self.assertFalse(profile.has_permission('nonexistent_permission'))

    def test_phone_validation(self):
        """Testa validação do telefone"""
        with self.assertRaises(ValidationError):
            profile = self.user.profile
            profile.phone = 'invalid_phone'
            profile.full_clean()


class EmployeeModelTest(TestCase):
    """Testes para o modelo Employee"""

    def setUp(self):
        self.user = User.objects.create_user(username='empuser', email='emp@example.com')
        self.user_profile = self.user.profile  # Usa o profile criado automaticamente pelo signal
        self.employee_data = {
            'user_profile': self.user_profile,
            'employee_code': 'EMP001',
            'full_name': 'João Silva Santos',
            'cpf': '123.456.789-09',
            'pis': '123.45678.90-1',
            'birth_date': date(1990, 1, 1),
            'gender': 'M',
            'marital_status': 'solteiro',
            'email': 'joao@example.com',
            'phone': '+5511999999999',
            'address': {
                'street': 'Rua das Flores, 123',
                'city': 'São Paulo',
                'state': 'SP',
                'zip_code': '01234-567'
            },
            'hire_date': date(2023, 1, 1),
            'status': 'ativo',
            'base_salary': 5000.00,
            'department': 'TI',
            'position': 'Desenvolvedor',
            'bank_details': {
                'bank': '001',
                'agency': '1234',
                'account': '12345-6'
            },
            'emergency_contact': {
                'name': 'Maria Silva',
                'phone': '+5511888888888',
                'relationship': 'Mãe'
            }
        }

    def test_create_employee(self):
        """Testa criação de funcionário"""
        employee = Employee.objects.create(**self.employee_data)
        self.assertEqual(employee.employee_code, 'EMP001')
        self.assertEqual(employee.full_name, 'João Silva Santos')
        self.assertEqual(employee.cpf, '123.456.789-09')
        self.assertEqual(employee.status, 'ativo')

    def test_employee_str_representation(self):
        """Testa representação string do funcionário"""
        employee = Employee.objects.create(**self.employee_data)
        self.assertEqual(str(employee), 'EMP001 - João Silva Santos')

    def test_employee_unique_constraints(self):
        """Testa constraints únicos do funcionário"""
        Employee.objects.create(**self.employee_data)
        
        # Teste employee_code único
        employee_data_2 = self.employee_data.copy()
        employee_data_2['user_profile'] = None
        employee_data_2['cpf'] = '987.654.321-00'
        employee_data_2['pis'] = '987.65432.10-9'
        employee_data_2['email'] = 'outro@example.com'
        
        with self.assertRaises(IntegrityError):
            Employee.objects.create(**employee_data_2)

    def test_cpf_validation(self):
        """Testa validação do CPF"""
        # CPF inválido
        invalid_employee_data = self.employee_data.copy()
        invalid_employee_data['cpf'] = '111.111.111-11'
        
        employee = Employee(**invalid_employee_data)
        with self.assertRaises(ValidationError):
            employee.full_clean()

    def test_pis_validation(self):
        """Testa validação do PIS"""
        # PIS inválido
        invalid_employee_data = self.employee_data.copy()
        invalid_employee_data['pis'] = '111.11111.11-1'
        
        employee = Employee(**invalid_employee_data)
        with self.assertRaises(ValidationError):
            employee.full_clean()

    def test_birth_date_validation(self):
        """Testa validação da data de nascimento"""
        # Data de nascimento no futuro
        invalid_employee_data = self.employee_data.copy()
        invalid_employee_data['birth_date'] = date.today() + timedelta(days=1)
        
        employee = Employee(**invalid_employee_data)
        with self.assertRaises(ValidationError):
            employee.full_clean()

    def test_hire_date_validation(self):
        """Testa validação da data de admissão"""
        # Data de admissão antes do nascimento
        invalid_employee_data = self.employee_data.copy()
        invalid_employee_data['hire_date'] = date(1989, 1, 1)
        
        employee = Employee(**invalid_employee_data)
        with self.assertRaises(ValidationError):
            employee.full_clean()

    def test_age_property(self):
        """Testa cálculo da idade"""
        employee = Employee.objects.create(**self.employee_data)
        expected_age = date.today().year - 1990
        if (date.today().month, date.today().day) < (1, 1):
            expected_age -= 1
        self.assertEqual(employee.age, expected_age)

    def test_years_of_service_property(self):
        """Testa cálculo dos anos de serviço"""
        employee = Employee.objects.create(**self.employee_data)
        expected_years = date.today().year - 2023
        if (date.today().month, date.today().day) < (1, 1):
            expected_years -= 1
        self.assertEqual(employee.years_of_service, expected_years)

    def test_cpf_digit_validation(self):
        """Testa validação específica dos dígitos do CPF"""
        employee = Employee(**self.employee_data)
        
        # Teste CPF válido
        self.assertTrue(employee._validate_cpf('12345678909'))
        
        # Teste CPF inválido
        self.assertFalse(employee._validate_cpf('12345678901'))
        self.assertFalse(employee._validate_cpf('11111111111'))
        self.assertFalse(employee._validate_cpf('123456789'))

    def test_pis_digit_validation(self):
        """Testa validação específica dos dígitos do PIS"""
        employee = Employee(**self.employee_data)
        
        # Teste PIS válido (17033259504 é um PIS válido)
        self.assertTrue(employee._validate_pis('17033259504'))
        
        # Teste PIS inválido
        self.assertFalse(employee._validate_pis('12345678902'))
        self.assertFalse(employee._validate_pis('123456789'))


class AuditLogModelTest(TestCase):
    """Testes para o modelo AuditLog"""

    def setUp(self):
        self.user = User.objects.create_user(username='testuser', email='test@example.com')
        self.employee = Employee.objects.create(
            employee_code='EMP001',
            full_name='João Silva',
            cpf='123.456.789-09',
            pis='123.45678.90-1',
            birth_date=date(1990, 1, 1),
            gender='M',
            marital_status='solteiro',
            email='joao@example.com',
            phone='+5511999999999',
            hire_date=date(2023, 1, 1),
            base_salary=5000.00,
            department='TI',
            position='Desenvolvedor'
        )
        self.factory = RequestFactory()

    def test_create_audit_log(self):
        """Testa criação de log de auditoria"""
        audit_log = AuditLog.objects.create(
            user=self.user,
            action='create',
            model_name='employee',
            object_id=str(self.employee.id),
            object_repr=str(self.employee),
            changes={'field': 'value'},
            ip_address='127.0.0.1'
        )
        
        self.assertEqual(audit_log.user, self.user)
        self.assertEqual(audit_log.action, 'create')
        self.assertEqual(audit_log.model_name, 'employee')
        self.assertEqual(audit_log.changes, {'field': 'value'})

    def test_audit_log_str_representation(self):
        """Testa representação string do log"""
        audit_log = AuditLog.objects.create(
            user=self.user,
            action='create',
            model_name='employee',
            object_id=str(self.employee.id),
            object_repr=str(self.employee)
        )
        
        expected_str = f"{self.user} - Criação - employee - {audit_log.timestamp}"
        self.assertEqual(str(audit_log), expected_str)

    def test_log_action_class_method(self):
        """Testa método de classe para criar logs"""
        request = self.factory.get('/')
        request.META['HTTP_USER_AGENT'] = 'Test Browser'
        request.META['REMOTE_ADDR'] = '127.0.0.1'
        
        changes = {'name': {'old': 'João', 'new': 'João Silva'}}
        
        audit_log = AuditLog.log_action(
            user=self.user,
            action='update',
            obj=self.employee,
            changes=changes,
            request=request
        )
        
        self.assertEqual(audit_log.user, self.user)
        self.assertEqual(audit_log.action, 'update')
        self.assertEqual(audit_log.changes, changes)
        self.assertEqual(audit_log.ip_address, '127.0.0.1')
        self.assertEqual(audit_log.user_agent, 'Test Browser')

    def test_get_client_ip_with_forwarded_header(self):
        """Testa obtenção de IP com header X-Forwarded-For"""
        request = self.factory.get('/')
        request.META['HTTP_X_FORWARDED_FOR'] = '192.168.1.1, 10.0.0.1'
        request.META['REMOTE_ADDR'] = '127.0.0.1'
        
        ip = AuditLog._get_client_ip(request)
        self.assertEqual(ip, '192.168.1.1')

    def test_get_client_ip_without_forwarded_header(self):
        """Testa obtenção de IP sem header X-Forwarded-For"""
        request = self.factory.get('/')
        request.META['REMOTE_ADDR'] = '127.0.0.1'
        
        ip = AuditLog._get_client_ip(request)
        self.assertEqual(ip, '127.0.0.1')

    def test_audit_log_ordering(self):
        """Testa ordenação dos logs por timestamp decrescente"""
        import time
        
        log1 = AuditLog.objects.create(
            user=self.user,
            action='create',
            model_name='employee',
            object_repr='Test 1'
        )
        
        # Pequena pausa para garantir timestamps diferentes
        time.sleep(0.01)
        
        log2 = AuditLog.objects.create(
            user=self.user,
            action='update',
            model_name='employee',
            object_repr='Test 2'
        )
        
        logs = AuditLog.objects.all()
        self.assertEqual(logs[0], log2)  # Mais recente primeiro
        self.assertEqual(logs[1], log1)


class AuthenticationServiceTest(TestCase):
    """Testes para o AuthenticationService"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
            first_name='Test',
            last_name='User'
        )
        self.profile = UserProfile.objects.get(user=self.user)
    
    def test_authenticate_user_success(self):
        """Testa autenticação bem-sucedida"""
        from .services import AuthenticationService
        
        result = AuthenticationService.authenticate_user('testuser', 'testpass123')
        
        self.assertIn('access_token', result)
        self.assertIn('refresh_token', result)
        self.assertIn('user', result)
        self.assertEqual(result['user']['username'], 'testuser')
        self.assertEqual(result['user']['email'], 'test@example.com')
    
    def test_authenticate_user_by_email(self):
        """Testa autenticação por email"""
        from .services import AuthenticationService
        
        result = AuthenticationService.authenticate_user('test@example.com', 'testpass123')
        
        self.assertIn('access_token', result)
        self.assertEqual(result['user']['username'], 'testuser')
    
    def test_authenticate_user_invalid_credentials(self):
        """Testa autenticação com credenciais inválidas"""
        from .services import AuthenticationService
        
        with self.assertRaises(ValidationError):
            AuthenticationService.authenticate_user('testuser', 'wrongpass')
    
    def test_authenticate_user_inactive(self):
        """Testa autenticação com usuário inativo"""
        from .services import AuthenticationService
        
        self.user.is_active = False
        self.user.save()
        
        with self.assertRaises(ValidationError):
            AuthenticationService.authenticate_user('testuser', 'testpass123')
    
    def test_refresh_token_success(self):
        """Testa renovação de token bem-sucedida"""
        from .services import AuthenticationService
        from rest_framework_simplejwt.tokens import RefreshToken
        
        refresh = RefreshToken.for_user(self.user)
        
        result = AuthenticationService.refresh_token(str(refresh))
        
        self.assertIn('access_token', result)
        self.assertIn('refresh_token', result)
    
    def test_refresh_token_invalid(self):
        """Testa renovação com token inválido"""
        from .services import AuthenticationService
        
        with self.assertRaises(ValidationError):
            AuthenticationService.refresh_token('invalid_token')
    
    def test_validate_token_success(self):
        """Testa validação de token bem-sucedida"""
        from .services import AuthenticationService
        from rest_framework_simplejwt.tokens import RefreshToken
        
        refresh = RefreshToken.for_user(self.user)
        access_token = refresh.access_token
        
        result = AuthenticationService.validate_token(str(access_token))
        
        self.assertEqual(result, self.user)
    
    def test_validate_token_invalid(self):
        """Testa validação com token inválido"""
        from .services import AuthenticationService
        
        result = AuthenticationService.validate_token('invalid_token')
        
        self.assertIsNone(result)
    
    def test_logout_user_success(self):
        """Testa logout bem-sucedido"""
        from .services import AuthenticationService
        from rest_framework_simplejwt.tokens import RefreshToken
        
        refresh = RefreshToken.for_user(self.user)
        
        result = AuthenticationService.logout_user(str(refresh), self.user)
        
        self.assertTrue(result)
    
    def test_change_password_success(self):
        """Testa alteração de senha bem-sucedida"""
        from .services import AuthenticationService
        
        result = AuthenticationService.change_password(
            self.user, 'testpass123', 'newpass123'
        )
        
        self.assertTrue(result)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('newpass123'))
    
    def test_change_password_wrong_old_password(self):
        """Testa alteração de senha com senha atual incorreta"""
        from .services import AuthenticationService
        
        with self.assertRaises(ValidationError):
            AuthenticationService.change_password(
                self.user, 'wrongpass', 'newpass123'
            )


class PermissionManagerTest(TestCase):
    """Testes para o PermissionManager"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        self.profile = UserProfile.objects.get(user=self.user)
        
        # Cria permissões de teste
        self.permission1 = Permission.objects.create(
            name='View Payroll',
            codename='payroll.view',
            module='payroll'
        )
        self.permission2 = Permission.objects.create(
            name='Manage Payroll',
            codename='payroll.manage',
            module='payroll'
        )
        
        # Cria papel de teste
        self.role = Role.objects.create(
            name='HR Manager',
            description='Human Resources Manager'
        )
        RolePermission.objects.create(role=self.role, permission=self.permission1)
        RolePermission.objects.create(role=self.role, permission=self.permission2)
    
    def test_check_permission_with_role(self):
        """Testa verificação de permissão através de papel"""
        from .services import PermissionManager
        
        self.profile.roles.add(self.role)
        
        result = PermissionManager.check_permission(self.user, 'payroll.view')
        self.assertTrue(result)
        
        result = PermissionManager.check_permission(self.user, 'payroll.manage')
        self.assertTrue(result)
        
        result = PermissionManager.check_permission(self.user, 'nonexistent.permission')
        self.assertFalse(result)
    
    def test_check_permission_superuser(self):
        """Testa que superusuário tem todas as permissões"""
        from .services import PermissionManager
        
        self.user.is_superuser = True
        self.user.save()
        
        result = PermissionManager.check_permission(self.user, 'any.permission')
        self.assertTrue(result)
    
    def test_get_user_permissions(self):
        """Testa obtenção de permissões do usuário"""
        from .services import PermissionManager
        
        self.profile.roles.add(self.role)
        
        permissions = PermissionManager.get_user_permissions(self.user)
        
        self.assertIn('payroll.view', permissions)
        self.assertIn('payroll.manage', permissions)
    
    def test_assign_role(self):
        """Testa atribuição de papel"""
        from .services import PermissionManager
        
        result = PermissionManager.assign_role(self.user, self.role)
        
        self.assertTrue(result)
        self.assertIn(self.role, self.profile.roles.all())
    
    def test_remove_role(self):
        """Testa remoção de papel"""
        from .services import PermissionManager
        
        self.profile.roles.add(self.role)
        
        result = PermissionManager.remove_role(self.user, self.role)
        
        self.assertTrue(result)
        self.assertNotIn(self.role, self.profile.roles.all())
    
    def test_get_user_roles(self):
        """Testa obtenção de papéis do usuário"""
        from .services import PermissionManager
        
        self.profile.roles.add(self.role)
        
        roles = PermissionManager.get_user_roles(self.user)
        
        self.assertIn(self.role, roles)
    
    def test_create_permission(self):
        """Testa criação de permissão"""
        from .services import PermissionManager
        
        permission = PermissionManager.create_permission(
            name='Test Permission',
            codename='test.permission',
            module='test',
            description='Test description'
        )
        
        self.assertEqual(permission.name, 'Test Permission')
        self.assertEqual(permission.codename, 'test.permission')
        self.assertEqual(permission.module, 'test')
    
    def test_create_role(self):
        """Testa criação de papel"""
        from .services import PermissionManager
        
        role = PermissionManager.create_role(
            name='Test Role',
            description='Test description',
            permissions=[self.permission1]
        )
        
        self.assertEqual(role.name, 'Test Role')
        self.assertEqual(role.description, 'Test description')


class AuthenticationAPITest(TestCase):
    """Testes de integração para as APIs de autenticação"""
    
    def setUp(self):
        from rest_framework.test import APIClient
        
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
            first_name='Test',
            last_name='User'
        )
        self.profile = UserProfile.objects.get(user=self.user)
    
    def test_login_success(self):
        """Testa login bem-sucedido via API"""
        from django.urls import reverse
        from rest_framework import status
        
        url = reverse('authentication:login')
        data = {
            'username': 'testuser',
            'password': 'testpass123'
        }
        
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access_token', response.data)
        self.assertIn('refresh_token', response.data)
        self.assertIn('user', response.data)
    
    def test_login_invalid_credentials(self):
        """Testa login com credenciais inválidas"""
        from django.urls import reverse
        from rest_framework import status
        
        url = reverse('authentication:login')
        data = {
            'username': 'testuser',
            'password': 'wrongpass'
        }
        
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertIn('error', response.data)
    
    def test_login_missing_data(self):
        """Testa login com dados faltando"""
        from django.urls import reverse
        from rest_framework import status
        
        url = reverse('authentication:login')
        data = {'username': 'testuser'}
        
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_refresh_token_success(self):
        """Testa renovação de token via API"""
        from django.urls import reverse
        from rest_framework import status
        from rest_framework_simplejwt.tokens import RefreshToken
        
        refresh = RefreshToken.for_user(self.user)
        
        url = reverse('authentication:refresh')
        data = {'refresh': str(refresh)}
        
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access_token', response.data)
    
    def test_logout_success(self):
        """Testa logout via API"""
        from django.urls import reverse
        from rest_framework import status
        from rest_framework_simplejwt.tokens import RefreshToken
        
        refresh = RefreshToken.for_user(self.user)
        access_token = refresh.access_token
        
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
        
        url = reverse('authentication:logout')
        data = {'refresh': str(refresh)}
        
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
    
    def test_profile_view_authenticated(self):
        """Testa visualização de perfil autenticado"""
        from django.urls import reverse
        from rest_framework import status
        from rest_framework_simplejwt.tokens import RefreshToken
        
        refresh = RefreshToken.for_user(self.user)
        access_token = refresh.access_token
        
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
        
        url = reverse('authentication:profile')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['username'], 'testuser')
        self.assertEqual(response.data['email'], 'test@example.com')
    
    def test_profile_view_unauthenticated(self):
        """Testa visualização de perfil sem autenticação"""
        from django.urls import reverse
        from rest_framework import status
        
        url = reverse('authentication:profile')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_change_password_success(self):
        """Testa alteração de senha via API"""
        from django.urls import reverse
        from rest_framework import status
        from rest_framework_simplejwt.tokens import RefreshToken
        
        refresh = RefreshToken.for_user(self.user)
        access_token = refresh.access_token
        
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
        
        url = reverse('authentication:change_password')
        data = {
            'old_password': 'testpass123',
            'new_password': 'newpass123'
        }
        
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Verifica se a senha foi alterada
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('newpass123'))
    
    def test_password_reset_request(self):
        """Testa solicitação de reset de senha"""
        from django.urls import reverse
        from rest_framework import status
        
        url = reverse('authentication:password_reset')
        data = {'email': 'test@example.com'}
        
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class PermissionDecoratorTest(TestCase):
    """Testes para os decorators de permissão"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        self.profile = UserProfile.objects.get(user=self.user)
        
        # Cria permissão de teste
        self.permission = Permission.objects.create(
            name='Test Permission',
            codename='test.permission',
            module='test'
        )
        
        # Cria papel e atribui permissão
        self.role = Role.objects.create(name='Test Role')
        RolePermission.objects.create(role=self.role, permission=self.permission)
        self.profile.roles.add(self.role)
    
    def test_require_permission_decorator_success(self):
        """Testa decorator de permissão com sucesso"""
        from django.http import HttpRequest, JsonResponse
        from .decorators import require_permission
        
        @require_permission('test.permission')
        def test_view(request):
            return JsonResponse({'success': True})
        
        request = HttpRequest()
        request.user = self.user
        
        response = test_view(request)
        
        self.assertEqual(response.status_code, 200)
    
    def test_require_permission_decorator_denied(self):
        """Testa decorator de permissão negada"""
        from django.http import HttpRequest
        from .decorators import require_permission
        
        @require_permission('nonexistent.permission')
        def test_view(request):
            return JsonResponse({'success': True})
        
        request = HttpRequest()
        request.user = self.user
        
        response = test_view(request)
        
        self.assertEqual(response.status_code, 403)


class IntegrationTest(TestCase):
    """Testes de integração completos"""
    
    def setUp(self):
        from rest_framework.test import APIClient
        
        self.client = APIClient()
        
        # Cria usuário administrador
        self.admin_user = User.objects.create_user(
            username='admin',
            password='admin123',
            is_superuser=True
        )
        
        # Cria usuário comum
        self.user = User.objects.create_user(
            username='user',
            password='user123'
        )
        
        # Cria permissões
        self.permission = Permission.objects.create(
            name='Manage Roles',
            codename='admin.manage_roles',
            module='admin'
        )
        
        # Cria papel
        self.role = Role.objects.create(
            name='Admin',
            description='Administrator role'
        )
        RolePermission.objects.create(role=self.role, permission=self.permission)
    
    def test_complete_authentication_flow(self):
        """Testa fluxo completo de autenticação"""
        from django.urls import reverse
        from rest_framework import status
        
        # 1. Login
        login_url = reverse('authentication:login')
        login_data = {
            'username': 'admin',
            'password': 'admin123'
        }
        
        response = self.client.post(login_url, login_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        access_token = response.data['access_token']
        refresh_token = response.data['refresh_token']
        
        # 2. Acesso a recurso protegido
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
        
        profile_url = reverse('authentication:profile')
        response = self.client.get(profile_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # 3. Renovação de token
        refresh_url = reverse('authentication:refresh')
        refresh_data = {'refresh': refresh_token}
        
        response = self.client.post(refresh_url, refresh_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # 4. Logout
        logout_url = reverse('authentication:logout')
        logout_data = {'refresh': refresh_token}
        
        response = self.client.post(logout_url, logout_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
    
    def test_permission_based_access(self):
        """Testa acesso baseado em permissões"""
        from django.urls import reverse
        from rest_framework import status
        from rest_framework_simplejwt.tokens import RefreshToken
        
        # Login como usuário comum
        refresh = RefreshToken.for_user(self.user)
        access_token = refresh.access_token
        
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
        
        # Tenta acessar recurso que requer permissão admin
        roles_url = reverse('authentication:role_management')
        response = self.client.get(roles_url)
        # Como o usuário não tem a permissão, deve retornar 403
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        
        # Atribui papel com permissão
        user_profile = UserProfile.objects.get(user=self.user)
        user_profile.roles.add(self.role)
        
        # Tenta novamente - agora deve funcionar
        response = self.client.get(roles_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)