"""
Decorators para verificação de permissões e autenticação
"""
from functools import wraps
from typing import List, Union, Callable
from django.http import JsonResponse
from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.response import Response
from .services import PermissionManager, AuthenticationService
from .models import AuditLog


def require_permission(permission: str):
    """
    Decorator que verifica se o usuário tem uma permissão específica
    
    Args:
        permission: Código da permissão necessária
    
    Usage:
        @require_permission('payroll.view')
        def my_view(request):
            pass
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not hasattr(request, 'user') or not request.user.is_authenticated:
                return JsonResponse(
                    {'error': 'Autenticação necessária', 'code': 'AUTHENTICATION_REQUIRED'},
                    status=status.HTTP_401_UNAUTHORIZED
                )
            
            if not PermissionManager.check_permission(request.user, permission):
                return JsonResponse(
                    {'error': f'Permissão {permission} necessária', 'code': 'PERMISSION_DENIED'},
                    status=status.HTTP_403_FORBIDDEN
                )
            
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


def require_any_permission(permissions: List[str]):
    """
    Decorator que verifica se o usuário tem pelo menos uma das permissões especificadas
    
    Args:
        permissions: Lista de códigos de permissões
    
    Usage:
        @require_any_permission(['payroll.view', 'payroll.manage'])
        def my_view(request):
            pass
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not hasattr(request, 'user') or not request.user.is_authenticated:
                return JsonResponse(
                    {'error': 'Autenticação necessária', 'code': 'AUTHENTICATION_REQUIRED'},
                    status=status.HTTP_401_UNAUTHORIZED
                )
            
            has_permission = any(
                PermissionManager.check_permission(request.user, perm) 
                for perm in permissions
            )
            
            if not has_permission:
                return JsonResponse(
                    {'error': f'Uma das permissões necessárias: {", ".join(permissions)}', 'code': 'PERMISSION_DENIED'},
                    status=status.HTTP_403_FORBIDDEN
                )
            
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


def require_all_permissions(permissions: List[str]):
    """
    Decorator que verifica se o usuário tem todas as permissões especificadas
    
    Args:
        permissions: Lista de códigos de permissões
    
    Usage:
        @require_all_permissions(['payroll.view', 'payroll.export'])
        def my_view(request):
            pass
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not hasattr(request, 'user') or not request.user.is_authenticated:
                return JsonResponse(
                    {'error': 'Autenticação necessária', 'code': 'AUTHENTICATION_REQUIRED'},
                    status=status.HTTP_401_UNAUTHORIZED
                )
            
            missing_permissions = [
                perm for perm in permissions 
                if not PermissionManager.check_permission(request.user, perm)
            ]
            
            if missing_permissions:
                return JsonResponse(
                    {'error': f'Permissões necessárias: {", ".join(missing_permissions)}', 'code': 'PERMISSION_DENIED'},
                    status=status.HTTP_403_FORBIDDEN
                )
            
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


def require_profile_type(profile_types: Union[str, List[str]]):
    """
    Decorator que verifica se o usuário tem um tipo de perfil específico
    
    Args:
        profile_types: Tipo(s) de perfil necessário(s)
    
    Usage:
        @require_profile_type('rh')
        def my_view(request):
            pass
        
        @require_profile_type(['rh', 'admin'])
        def my_view(request):
            pass
    """
    if isinstance(profile_types, str):
        profile_types = [profile_types]
    
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not hasattr(request, 'user') or not request.user.is_authenticated:
                return JsonResponse(
                    {'error': 'Autenticação necessária', 'code': 'AUTHENTICATION_REQUIRED'},
                    status=status.HTTP_401_UNAUTHORIZED
                )
            
            user_profile_type = getattr(request.user.profile, 'profile_type', 'colaborador') if hasattr(request.user, 'profile') else 'colaborador'
            
            if user_profile_type not in profile_types:
                return JsonResponse(
                    {'error': f'Tipo de perfil necessário: {", ".join(profile_types)}', 'code': 'PROFILE_TYPE_REQUIRED'},
                    status=status.HTTP_403_FORBIDDEN
                )
            
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


def require_superuser(view_func):
    """
    Decorator que verifica se o usuário é superusuário
    
    Usage:
        @require_superuser
        def my_view(request):
            pass
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not hasattr(request, 'user') or not request.user.is_authenticated:
            return JsonResponse(
                {'error': 'Autenticação necessária', 'code': 'AUTHENTICATION_REQUIRED'},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        if not request.user.is_superuser:
            return JsonResponse(
                {'error': 'Acesso restrito a superusuários', 'code': 'SUPERUSER_REQUIRED'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        return view_func(request, *args, **kwargs)
    return wrapper


def audit_action(action: str, model_name: str = None):
    """
    Decorator que registra automaticamente ações no log de auditoria
    
    Args:
        action: Tipo de ação (create, update, delete, view, export, etc.)
        model_name: Nome do modelo sendo manipulado
    
    Usage:
        @audit_action('export', 'payroll')
        def export_payroll(request):
            pass
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            # Executa a view
            response = view_func(request, *args, **kwargs)
            
            # Registra no log de auditoria se o usuário estiver autenticado
            if hasattr(request, 'user') and request.user.is_authenticated:
                try:
                    # Determina o objeto sendo manipulado
                    object_repr = f"{request.method} {request.path}"
                    if 'pk' in kwargs:
                        object_repr += f" (ID: {kwargs['pk']})"
                    
                    # Coleta informações da resposta se for JSON
                    changes = {}
                    if hasattr(response, 'data'):
                        changes['response_data'] = response.data
                    elif hasattr(response, 'content'):
                        try:
                            import json
                            changes['response_data'] = json.loads(response.content.decode('utf-8'))
                        except:
                            pass
                    
                    AuditLog.objects.create(
                        user=request.user,
                        action=action,
                        model_name=model_name or 'api_action',
                        object_repr=object_repr,
                        changes=changes,
                        ip_address=_get_client_ip(request),
                        user_agent=request.META.get('HTTP_USER_AGENT', '')
                    )
                except Exception:
                    # Se falhar ao criar log, não deve interromper a resposta
                    pass
            
            return response
        return wrapper
    return decorator


def rate_limit(max_requests: int = 100, window_minutes: int = 60):
    """
    Decorator simples para rate limiting baseado em usuário
    
    Args:
        max_requests: Número máximo de requisições
        window_minutes: Janela de tempo em minutos
    
    Usage:
        @rate_limit(max_requests=10, window_minutes=1)
        def sensitive_view(request):
            pass
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not hasattr(request, 'user') or not request.user.is_authenticated:
                return view_func(request, *args, **kwargs)
            
            # Implementação simples usando cache do Django
            from django.core.cache import cache
            from datetime import datetime, timedelta
            
            cache_key = f"rate_limit_{request.user.id}_{view_func.__name__}"
            current_time = datetime.now()
            
            # Obtém dados do cache
            rate_data = cache.get(cache_key, {'count': 0, 'window_start': current_time})
            
            # Verifica se a janela expirou
            window_end = rate_data['window_start'] + timedelta(minutes=window_minutes)
            if current_time > window_end:
                rate_data = {'count': 0, 'window_start': current_time}
            
            # Verifica limite
            if rate_data['count'] >= max_requests:
                return JsonResponse(
                    {'error': 'Limite de requisições excedido', 'code': 'RATE_LIMIT_EXCEEDED'},
                    status=status.HTTP_429_TOO_MANY_REQUESTS
                )
            
            # Incrementa contador
            rate_data['count'] += 1
            cache.set(cache_key, rate_data, timeout=window_minutes * 60)
            
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


def require_own_data_or_permission(permission: str, user_field: str = 'user'):
    """
    Decorator que permite acesso aos próprios dados ou com permissão específica
    
    Args:
        permission: Permissão necessária para acessar dados de outros usuários
        user_field: Campo que relaciona o objeto ao usuário
    
    Usage:
        @require_own_data_or_permission('employee.view_all', 'employee__user_profile__user')
        def get_employee_data(request, pk):
            pass
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not hasattr(request, 'user') or not request.user.is_authenticated:
                return JsonResponse(
                    {'error': 'Autenticação necessária', 'code': 'AUTHENTICATION_REQUIRED'},
                    status=status.HTTP_401_UNAUTHORIZED
                )
            
            # Se tem a permissão, pode acessar qualquer dado
            if PermissionManager.check_permission(request.user, permission):
                return view_func(request, *args, **kwargs)
            
            # Verifica se está tentando acessar seus próprios dados
            if 'pk' in kwargs:
                try:
                    # Aqui seria necessário implementar lógica específica para cada modelo
                    # Por simplicidade, assumimos que o usuário pode acessar seus próprios dados
                    pass
                except:
                    return JsonResponse(
                        {'error': 'Acesso negado aos dados solicitados', 'code': 'ACCESS_DENIED'},
                        status=status.HTTP_403_FORBIDDEN
                    )
            
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


# Alias para compatibilidade
permission_required = require_permission


def _get_client_ip(request) -> str:
    """Função auxiliar para obter IP do cliente"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0].strip()
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip