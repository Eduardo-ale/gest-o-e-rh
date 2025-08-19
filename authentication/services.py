"""
Serviços de autenticação e autorização para o sistema de RH
"""
import jwt
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from rest_framework_simplejwt.tokens import RefreshToken, AccessToken
from rest_framework_simplejwt.exceptions import TokenError, InvalidToken
from .models import UserProfile, Role, Permission, AuditLog


class AuthenticationService:
    """
    Serviço responsável pela autenticação de usuários e geração de tokens JWT
    """
    
    @staticmethod
    def authenticate_user(username: str, password: str, request=None) -> Dict[str, Any]:
        """
        Autentica um usuário e retorna tokens JWT
        
        Args:
            username: Nome de usuário ou email
            password: Senha do usuário
            request: Objeto request para auditoria
            
        Returns:
            Dict contendo tokens e informações do usuário
            
        Raises:
            ValidationError: Se as credenciais forem inválidas
        """
        # Tenta autenticar por username
        user = authenticate(username=username, password=password)
        
        # Se não conseguiu, tenta por email
        if not user:
            try:
                user_obj = User.objects.get(email=username)
                user = authenticate(username=user_obj.username, password=password)
            except User.DoesNotExist:
                pass
        
        if not user:
            raise ValidationError("Credenciais inválidas")
        
        if not user.is_active:
            raise ValidationError("Usuário inativo")
        
        # Gera tokens JWT
        refresh = RefreshToken.for_user(user)
        access_token = refresh.access_token
        
        # Atualiza último login
        user.last_login = datetime.now()
        user.save(update_fields=['last_login'])
        
        # Atualiza IP no perfil se disponível
        if hasattr(user, 'profile') and request:
            user.profile.last_login_ip = AuthenticationService._get_client_ip(request)
            user.profile.save(update_fields=['last_login_ip'])
        
        # Log de auditoria
        if request:
            AuditLog.log_action(
                user=user,
                action='login',
                obj=user,
                request=request
            )
        
        return {
            'access_token': str(access_token),
            'refresh_token': str(refresh),
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'profile_type': user.profile.profile_type if hasattr(user, 'profile') else 'colaborador',
                'permissions': user.profile.get_permissions() if hasattr(user, 'profile') else []
            }
        }
    
    @staticmethod
    def refresh_token(refresh_token: str) -> Dict[str, str]:
        """
        Renova um token de acesso usando o refresh token
        
        Args:
            refresh_token: Token de refresh
            
        Returns:
            Dict contendo novo access token
            
        Raises:
            ValidationError: Se o refresh token for inválido
        """
        try:
            refresh = RefreshToken(refresh_token)
            access_token = refresh.access_token
            
            return {
                'access_token': str(access_token),
                'refresh_token': str(refresh)
            }
        except TokenError as e:
            raise ValidationError(f"Token inválido: {str(e)}")
    
    @staticmethod
    def validate_token(token: str) -> Optional[User]:
        """
        Valida um token JWT e retorna o usuário associado
        
        Args:
            token: Token JWT para validação
            
        Returns:
            User object se válido, None caso contrário
        """
        try:
            access_token = AccessToken(token)
            user_id = access_token.get('user_id')
            return User.objects.get(id=user_id, is_active=True)
        except (TokenError, InvalidToken, User.DoesNotExist):
            return None
    
    @staticmethod
    def logout_user(refresh_token: str, user: User, request=None) -> bool:
        """
        Faz logout do usuário invalidando o refresh token
        
        Args:
            refresh_token: Token de refresh para invalidar
            user: Usuário fazendo logout
            request: Objeto request para auditoria
            
        Returns:
            True se logout foi bem-sucedido
        """
        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
            
            # Log de auditoria
            if request:
                AuditLog.log_action(
                    user=user,
                    action='logout',
                    obj=user,
                    request=request
                )
            
            return True
        except (TokenError, Exception):
            return False
    
    @staticmethod
    def change_password(user: User, old_password: str, new_password: str, request=None) -> bool:
        """
        Altera a senha do usuário
        
        Args:
            user: Usuário para alterar senha
            old_password: Senha atual
            new_password: Nova senha
            request: Objeto request para auditoria
            
        Returns:
            True se senha foi alterada com sucesso
            
        Raises:
            ValidationError: Se a senha atual estiver incorreta
        """
        if not user.check_password(old_password):
            raise ValidationError("Senha atual incorreta")
        
        user.set_password(new_password)
        user.save()
        
        # Log de auditoria
        if request:
            AuditLog.log_action(
                user=user,
                action='update',
                obj=user,
                changes={'password': 'alterada'},
                request=request
            )
        
        return True
    
    @staticmethod
    def reset_password(email: str) -> bool:
        """
        Inicia processo de reset de senha
        
        Args:
            email: Email do usuário
            
        Returns:
            True se email foi enviado (sempre retorna True por segurança)
        """
        try:
            user = User.objects.get(email=email, is_active=True)
            # Aqui seria implementado o envio de email
            # Por enquanto apenas registra no log
            AuditLog.log_action(
                user=user,
                action='view',
                obj=user,
                changes={'password_reset_requested': True}
            )
        except User.DoesNotExist:
            pass
        
        return True
    
    @staticmethod
    def _get_client_ip(request) -> str:
        """
        Obtém o IP real do cliente
        
        Args:
            request: Objeto request
            
        Returns:
            Endereço IP do cliente
        """
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip


class PermissionManager:
    """
    Gerenciador de permissões do sistema
    """
    
    @staticmethod
    def check_permission(user: User, permission_codename: str) -> bool:
        """
        Verifica se um usuário tem uma permissão específica
        
        Args:
            user: Usuário para verificar
            permission_codename: Código da permissão
            
        Returns:
            True se usuário tem a permissão
        """
        if not user.is_authenticated:
            return False
        
        # Superusuário tem todas as permissões
        if user.is_superuser:
            return True
        
        # Verifica através do perfil
        if hasattr(user, 'profile'):
            return user.profile.has_permission(permission_codename)
        
        return False
    
    @staticmethod
    def get_user_permissions(user: User) -> List[str]:
        """
        Obtém todas as permissões de um usuário
        
        Args:
            user: Usuário para obter permissões
            
        Returns:
            Lista de códigos de permissões
        """
        if not user.is_authenticated:
            return []
        
        # Superusuário tem todas as permissões
        if user.is_superuser:
            return list(Permission.objects.filter(is_active=True).values_list('codename', flat=True))
        
        # Obtém através do perfil
        if hasattr(user, 'profile'):
            return user.profile.get_permissions()
        
        return []
    
    @staticmethod
    def assign_role(user: User, role: Role) -> bool:
        """
        Atribui um papel a um usuário
        
        Args:
            user: Usuário para atribuir papel
            role: Papel para atribuir
            
        Returns:
            True se papel foi atribuído com sucesso
        """
        if not hasattr(user, 'profile'):
            UserProfile.objects.create(user=user)
        
        user.profile.roles.add(role)
        return True
    
    @staticmethod
    def remove_role(user: User, role: Role) -> bool:
        """
        Remove um papel de um usuário
        
        Args:
            user: Usuário para remover papel
            role: Papel para remover
            
        Returns:
            True se papel foi removido com sucesso
        """
        if hasattr(user, 'profile'):
            user.profile.roles.remove(role)
            return True
        return False
    
    @staticmethod
    def get_user_roles(user: User) -> List[Role]:
        """
        Obtém todos os papéis de um usuário
        
        Args:
            user: Usuário para obter papéis
            
        Returns:
            Lista de papéis do usuário
        """
        if hasattr(user, 'profile'):
            return list(user.profile.roles.filter(is_active=True))
        return []
    
    @staticmethod
    def create_permission(name: str, codename: str, module: str, description: str = "") -> Permission:
        """
        Cria uma nova permissão
        
        Args:
            name: Nome da permissão
            codename: Código da permissão
            module: Módulo da permissão
            description: Descrição da permissão
            
        Returns:
            Objeto Permission criado
        """
        permission = Permission.objects.create(
            name=name,
            codename=codename,
            module=module,
            description=description
        )
        return permission
    
    @staticmethod
    def create_role(name: str, description: str = "", permissions: List[Permission] = None) -> Role:
        """
        Cria um novo papel
        
        Args:
            name: Nome do papel
            description: Descrição do papel
            permissions: Lista de permissões para o papel
            
        Returns:
            Objeto Role criado
        """
        role = Role.objects.create(
            name=name,
            description=description
        )
        
        if permissions:
            for permission in permissions:
                role.permissions.create(permission=permission)
        
        return role