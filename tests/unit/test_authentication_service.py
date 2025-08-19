"""
Testes unitários para o serviço de autenticação
"""
import pytest
from unittest.mock import Mock, patch
from django.contrib.auth.models import User
from django.test import TestCase
from rest_framework_simplejwt.tokens import RefreshToken

from authentication.services import AuthenticationService, PermissionManager
from authentication.models import UserProfile
from tests.factories import UserFactory, UserProfileFactory


@pytest.mark.unit
class TestAuthenticationService:
    """Testes para AuthenticationService"""
    
    def setup_method(self):
        """Setup para cada teste"""
        self.auth_service = AuthenticationService()
    
    @pytest.mark.django_db
    def test_authenticate_user_success(self):
        """Testa autenticação bem-sucedida"""
        user = UserFactory(username='testuser')
        user.set_password('testpass123')
        user.save()
        
        token = self.auth_service.authenticate_user('testuser', 'testpass123')
        
        assert token is not None
        assert 'access' in token
        assert 'refresh' in token
    
    @pytest.mark.django_db
    def test_authenticate_user_invalid_credentials(self):
        """Testa autenticação com credenciais inválidas"""
        user = UserFactory(username='testuser')
        user.set_password('testpass123')
        user.save()
        
        token = self.auth_service.authenticate_user('testuser', 'wrongpass')
        
        assert token is None
    
    @pytest.mark.django_db
    def test_authenticate_user_inactive(self):
        """Testa autenticação com usuário inativo"""
        user = UserFactory(username='testuser', is_active=False)
        user.set_password('testpass123')
        user.save()
        
        token = self.auth_service.authenticate_user('testuser', 'testpass123')
        
        assert token is None
    
    @pytest.mark.django_db
    def test_refresh_token(self):
        """Testa renovação de token"""
        user = UserFactory()
        refresh = RefreshToken.for_user(user)
        
        new_token = self.auth_service.refresh_token(str(refresh))
        
        assert new_token is not None
        assert 'access' in new_token
    
    @pytest.mark.django_db
    def test_validate_token_valid(self):
        """Testa validação de token válido"""
        user = UserFactory()
        refresh = RefreshToken.for_user(user)
        access_token = str(refresh.access_token)
        
        is_valid = self.auth_service.validate_token(access_token)
        
        assert is_valid is True
    
    def test_validate_token_invalid(self):
        """Testa validação de token inválido"""
        invalid_token = "invalid.token.here"
        
        is_valid = self.auth_service.validate_token(invalid_token)
        
        assert is_valid is False


@pytest.mark.unit
class TestPermissionManager:
    """Testes para PermissionManager"""
    
    def setup_method(self):
        """Setup para cada teste"""
        self.permission_manager = PermissionManager()
    
    @pytest.mark.django_db
    def test_check_permission_admin(self):
        """Testa verificação de permissão para admin"""
        user = UserFactory(is_superuser=True)
        
        has_permission = self.permission_manager.check_permission(user, 'any_permission')
        
        assert has_permission is True
    
    @pytest.mark.django_db
    def test_check_permission_hr_role(self):
        """Testa verificação de permissão para papel de RH"""
        user = UserFactory()
        profile = UserProfileFactory(user=user, role='hr')
        
        has_permission = self.permission_manager.check_permission(user, 'view_payroll')
        
        assert has_permission is True
    
    @pytest.mark.django_db
    def test_check_permission_employee_role(self):
        """Testa verificação de permissão para funcionário comum"""
        user = UserFactory()
        profile = UserProfileFactory(user=user, role='employee')
        
        has_permission = self.permission_manager.check_permission(user, 'view_payroll')
        
        assert has_permission is False
    
    @pytest.mark.django_db
    def test_get_user_permissions_hr(self):
        """Testa obtenção de permissões para RH"""
        user = UserFactory()
        profile = UserProfileFactory(user=user, role='hr')
        
        permissions = self.permission_manager.get_user_permissions(user)
        
        assert 'view_payroll' in permissions
        assert 'manage_employees' in permissions
        assert 'view_reports' in permissions
    
    @pytest.mark.django_db
    def test_get_user_permissions_employee(self):
        """Testa obtenção de permissões para funcionário"""
        user = UserFactory()
        profile = UserProfileFactory(user=user, role='employee')
        
        permissions = self.permission_manager.get_user_permissions(user)
        
        assert 'view_own_payroll' in permissions
        assert 'record_time' in permissions
        assert 'request_vacation' in permissions
        assert 'view_payroll' not in permissions
    
    @pytest.mark.django_db
    def test_log_user_action(self):
        """Testa log de ação do usuário"""
        user = UserFactory()
        
        with patch('authentication.models.AuditLog.objects.create') as mock_create:
            self.permission_manager.log_user_action(
                user, 
                'login', 
                {'ip': '127.0.0.1', 'user_agent': 'test'}
            )
            
            mock_create.assert_called_once()
            args, kwargs = mock_create.call_args
            assert kwargs['user'] == user
            assert kwargs['action'] == 'login'
            assert kwargs['details']['ip'] == '127.0.0.1'