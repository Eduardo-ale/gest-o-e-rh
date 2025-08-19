from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from .services import AuthenticationService, PermissionManager
from .decorators import require_permission, audit_action, rate_limit
from .models import UserProfile, Role, Permission

User = get_user_model()


class LoginView(APIView):
    """
    View para autenticação de usuários
    """
    permission_classes = [AllowAny]
    
    @rate_limit(max_requests=5, window_minutes=15)
    def post(self, request):
        username = request.data.get('username')
        password = request.data.get('password')
        
        if not username or not password:
            return Response(
                {'error': 'Username e password são obrigatórios'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            auth_data = AuthenticationService.authenticate_user(
                username=username,
                password=password,
                request=request
            )
            return Response(auth_data, status=status.HTTP_200_OK)
        except ValidationError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_401_UNAUTHORIZED
            )


class RefreshTokenView(APIView):
    """
    View para renovar token de acesso
    """
    permission_classes = [AllowAny]
    
    def post(self, request):
        refresh_token = request.data.get('refresh')
        
        if not refresh_token:
            return Response(
                {'error': 'Refresh token é obrigatório'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            tokens = AuthenticationService.refresh_token(refresh_token)
            return Response(tokens, status=status.HTTP_200_OK)
        except ValidationError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_401_UNAUTHORIZED
            )


class LogoutView(APIView):
    """
    View para logout do usuário, invalidando o refresh token
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get('refresh')
        
        if not refresh_token:
            return Response(
                {'error': 'Refresh token é obrigatório'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        success = AuthenticationService.logout_user(
            refresh_token=refresh_token,
            user=request.user,
            request=request
        )
        
        if success:
            return Response(
                {'message': 'Logout realizado com sucesso'},
                status=status.HTTP_200_OK
            )
        else:
            return Response(
                {'error': 'Token inválido'},
                status=status.HTTP_400_BAD_REQUEST
            )


class UserProfileView(APIView):
    """
    View para obter e atualizar informações do perfil do usuário autenticado
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        profile_data = {
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'is_staff': user.is_staff,
            'is_active': user.is_active,
            'date_joined': user.date_joined,
            'last_login': user.last_login,
        }
        
        # Adiciona dados do perfil se existir
        if hasattr(user, 'profile'):
            profile = user.profile
            profile_data.update({
                'employee_code': profile.employee_code,
                'profile_type': profile.profile_type,
                'phone': profile.phone,
                'last_login_ip': profile.last_login_ip,
                'permissions': profile.get_permissions(),
                'roles': [{'id': str(role.id), 'name': role.name} for role in profile.roles.filter(is_active=True)]
            })
        
        return Response(profile_data, status=status.HTTP_200_OK)
    
    def put(self, request):
        user = request.user
        data = request.data
        
        # Atualiza dados básicos do usuário
        if 'first_name' in data:
            user.first_name = data['first_name']
        if 'last_name' in data:
            user.last_name = data['last_name']
        if 'email' in data:
            user.email = data['email']
        
        user.save()
        
        # Atualiza dados do perfil
        if hasattr(user, 'profile'):
            profile = user.profile
            if 'phone' in data:
                profile.phone = data['phone']
            profile.save()
        
        return Response(
            {'message': 'Perfil atualizado com sucesso'},
            status=status.HTTP_200_OK
        )


class ChangePasswordView(APIView):
    """
    View para alteração de senha
    """
    permission_classes = [IsAuthenticated]
    
    @audit_action('update', 'user_password')
    def post(self, request):
        old_password = request.data.get('old_password')
        new_password = request.data.get('new_password')
        
        if not old_password or not new_password:
            return Response(
                {'error': 'Senha atual e nova senha são obrigatórias'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            AuthenticationService.change_password(
                user=request.user,
                old_password=old_password,
                new_password=new_password,
                request=request
            )
            return Response(
                {'message': 'Senha alterada com sucesso'},
                status=status.HTTP_200_OK
            )
        except ValidationError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


class PasswordResetView(APIView):
    """
    View para solicitação de reset de senha
    """
    permission_classes = [AllowAny]
    
    @rate_limit(max_requests=3, window_minutes=60)
    def post(self, request):
        email = request.data.get('email')
        
        if not email:
            return Response(
                {'error': 'Email é obrigatório'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        AuthenticationService.reset_password(email)
        return Response(
            {'message': 'Se o email existir, instruções de reset foram enviadas'},
            status=status.HTTP_200_OK
        )


class UserPermissionsView(APIView):
    """
    View para obter permissões do usuário
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        permissions = PermissionManager.get_user_permissions(request.user)
        roles = PermissionManager.get_user_roles(request.user)
        
        return Response({
            'permissions': permissions,
            'roles': [{'id': str(role.id), 'name': role.name, 'description': role.description} for role in roles]
        }, status=status.HTTP_200_OK)


class RoleManagementView(APIView):
    """
    View para gerenciamento de papéis (apenas para administradores)
    """
    permission_classes = [IsAuthenticated]
    
    @require_permission('admin.manage_roles')
    def get(self, request):
        roles = Role.objects.filter(is_active=True)
        roles_data = []
        
        for role in roles:
            role_permissions = role.permissions.filter(permission__is_active=True)
            roles_data.append({
                'id': str(role.id),
                'name': role.name,
                'description': role.description,
                'permissions': [rp.permission.codename for rp in role_permissions],
                'user_count': role.user_profiles.count()
            })
        
        return Response(roles_data, status=status.HTTP_200_OK)
    
    @require_permission('admin.manage_roles')
    @audit_action('create', 'role')
    def post(self, request):
        name = request.data.get('name')
        description = request.data.get('description', '')
        permission_codes = request.data.get('permissions', [])
        
        if not name:
            return Response(
                {'error': 'Nome do papel é obrigatório'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            # Obtém permissões
            permissions = Permission.objects.filter(codename__in=permission_codes, is_active=True)
            
            # Cria papel
            role = PermissionManager.create_role(
                name=name,
                description=description,
                permissions=list(permissions)
            )
            
            return Response({
                'id': str(role.id),
                'name': role.name,
                'description': role.description,
                'message': 'Papel criado com sucesso'
            }, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response(
                {'error': f'Erro ao criar papel: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST
            )


class UserRoleAssignmentView(APIView):
    """
    View para atribuição de papéis a usuários
    """
    permission_classes = [IsAuthenticated]
    
    @require_permission('admin.assign_roles')
    @audit_action('update', 'user_roles')
    def post(self, request):
        user_id = request.data.get('user_id')
        role_id = request.data.get('role_id')
        action = request.data.get('action', 'assign')  # assign ou remove
        
        if not user_id or not role_id:
            return Response(
                {'error': 'user_id e role_id são obrigatórios'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            user = User.objects.get(id=user_id)
            role = Role.objects.get(id=role_id, is_active=True)
            
            if action == 'assign':
                success = PermissionManager.assign_role(user, role)
                message = 'Papel atribuído com sucesso'
            else:
                success = PermissionManager.remove_role(user, role)
                message = 'Papel removido com sucesso'
            
            if success:
                return Response({'message': message}, status=status.HTTP_200_OK)
            else:
                return Response(
                    {'error': 'Erro ao processar atribuição de papel'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        except (User.DoesNotExist, Role.DoesNotExist) as e:
            return Response(
                {'error': 'Usuário ou papel não encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )
