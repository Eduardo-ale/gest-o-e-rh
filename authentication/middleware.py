from django.http import JsonResponse
from django.urls import resolve
from django.conf import settings
from rest_framework import status
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from .signals import set_current_request
from .services import PermissionManager
from .models import AuditLog
import json


class AuditMiddleware:
    """Middleware para capturar a requisição atual e disponibilizar para os signals"""
    
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Armazena a requisição atual no thread local
        set_current_request(request)
        
        response = self.get_response(request)
        
        # Limpa a requisição do thread local
        set_current_request(None)
        
        return response


class AuthorizationMiddleware:
    """
    Middleware para verificação de autorização baseada em permissões
    """
    
    # URLs que não precisam de autenticação
    EXEMPT_URLS = [
        '/admin/',
        '/api/auth/login/',
        '/api/auth/register/',
        '/api/auth/refresh/',
        '/api/auth/password-reset/',
        '/static/',
        '/media/',
    ]
    
    # Mapeamento de URLs para permissões necessárias
    URL_PERMISSIONS = {
        # Folha de pagamento
        '/api/payroll/': 'payroll.view',
        '/api/payroll/calculate/': 'payroll.calculate',
        '/api/payroll/export/': 'payroll.export',
        
        # Controle de ponto
        '/api/timetracking/': 'timetracking.view',
        '/api/timetracking/record/': 'timetracking.record',
        '/api/timetracking/reports/': 'timetracking.reports',
        
        # Gestão de férias
        '/api/vacation/': 'vacation.view',
        '/api/vacation/request/': 'vacation.request',
        '/api/vacation/approve/': 'vacation.approve',
        
        # Admissão
        '/api/hiring/': 'hiring.view',
        '/api/hiring/process/': 'hiring.manage',
        
        # Relatórios
        '/api/reports/': 'reports.view',
        '/api/reports/generate/': 'reports.generate',
        
        # Administração
        '/api/admin/': 'admin.access',
        '/api/users/': 'users.manage',
    }
    
    def __init__(self, get_response):
        self.get_response = get_response
        self.jwt_auth = JWTAuthentication()

    def __call__(self, request):
        # Verifica se a URL está isenta de autenticação
        if self._is_exempt_url(request.path):
            return self.get_response(request)
        
        # Verifica se é uma requisição para API
        if not request.path.startswith('/api/'):
            return self.get_response(request)
        
        # Se já há um usuário autenticado (por exemplo, em testes), pula a autenticação JWT
        if hasattr(request, 'user') and request.user.is_authenticated:
            # Verifica permissões
            if not self._check_permissions(request):
                return self._forbidden_response("Permissão insuficiente para acessar este recurso")
            
            # Log da ação se for uma operação sensível
            self._log_sensitive_action(request)
            
            response = self.get_response(request)
            return response
        
        # Autentica o usuário via JWT
        try:
            auth_result = self.jwt_auth.authenticate(request)
            if auth_result is not None:
                user, token = auth_result
                request.user = user
                request.auth = token
            else:
                return self._unauthorized_response("Token de autenticação necessário")
        except (InvalidToken, TokenError) as e:
            return self._unauthorized_response(f"Token inválido: {str(e)}")
        
        # Verifica permissões
        if not self._check_permissions(request):
            return self._forbidden_response("Permissão insuficiente para acessar este recurso")
        
        # Log da ação se for uma operação sensível
        self._log_sensitive_action(request)
        
        response = self.get_response(request)
        return response
    
    def _is_exempt_url(self, path: str) -> bool:
        """Verifica se a URL está isenta de autenticação"""
        return any(path.startswith(exempt_url) for exempt_url in self.EXEMPT_URLS)
    
    def _check_permissions(self, request) -> bool:
        """Verifica se o usuário tem permissão para acessar o recurso"""
        user = request.user
        
        # Superusuário tem acesso total
        if user.is_superuser:
            return True
        
        # Verifica permissão específica para a URL
        required_permission = self._get_required_permission(request.path, request.method)
        if required_permission:
            return PermissionManager.check_permission(user, required_permission)
        
        # Se não há permissão específica definida, permite acesso para usuários autenticados
        return user.is_authenticated
    
    def _get_required_permission(self, path: str, method: str) -> str:
        """Obtém a permissão necessária para uma URL e método HTTP"""
        # Verifica mapeamento direto
        for url_pattern, permission in self.URL_PERMISSIONS.items():
            if path.startswith(url_pattern):
                # Adiciona sufixo baseado no método HTTP
                if method in ['POST', 'PUT', 'PATCH']:
                    return f"{permission}.write"
                elif method == 'DELETE':
                    return f"{permission}.delete"
                else:
                    return permission
        
        return None
    
    def _log_sensitive_action(self, request):
        """Registra ações sensíveis no log de auditoria"""
        sensitive_paths = [
            '/api/payroll/',
            '/api/admin/',
            '/api/users/',
            '/api/reports/export/',
        ]
        
        if any(request.path.startswith(path) for path in sensitive_paths):
            try:
                # Tenta obter dados do corpo da requisição
                body_data = {}
                if hasattr(request, 'body') and request.body:
                    try:
                        body_data = json.loads(request.body.decode('utf-8'))
                    except (json.JSONDecodeError, UnicodeDecodeError):
                        body_data = {'raw_body': str(request.body)[:200]}
                
                AuditLog.objects.create(
                    user=request.user,
                    action='view',
                    model_name='api_access',
                    object_repr=f"{request.method} {request.path}",
                    changes={
                        'method': request.method,
                        'path': request.path,
                        'query_params': dict(request.GET),
                        'body_data': body_data
                    },
                    ip_address=self._get_client_ip(request),
                    user_agent=request.META.get('HTTP_USER_AGENT', '')
                )
            except Exception:
                # Se falhar ao criar log, não deve interromper a requisição
                pass
    
    def _get_client_ip(self, request) -> str:
        """Obtém o IP real do cliente"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
    
    def _unauthorized_response(self, message: str) -> JsonResponse:
        """Retorna resposta de não autorizado"""
        return JsonResponse(
            {'error': message, 'code': 'UNAUTHORIZED'},
            status=status.HTTP_401_UNAUTHORIZED
        )
    
    def _forbidden_response(self, message: str) -> JsonResponse:
        """Retorna resposta de acesso negado"""
        return JsonResponse(
            {'error': message, 'code': 'FORBIDDEN'},
            status=status.HTTP_403_FORBIDDEN
        )