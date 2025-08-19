"""
Middleware para rastreamento automático de ações do usuário.
"""
import uuid
import json
from django.utils.deprecation import MiddlewareMixin
from django.contrib.auth.models import AnonymousUser
from django.http import JsonResponse
from .logging_config import audit_logger
from .models import AuditLog
from .security_monitor import check_request_security


class AuditMiddleware(MiddlewareMixin):
    """Middleware para capturar e registrar ações do usuário automaticamente."""
    
    # Métodos HTTP que devem ser auditados
    AUDITED_METHODS = ['POST', 'PUT', 'PATCH', 'DELETE']
    
    # Paths que devem ser ignorados
    IGNORED_PATHS = [
        '/static/',
        '/media/',
        '/favicon.ico',
        '/admin/jsi18n/',
        '/health/',
        '/metrics/'
    ]
    
    def process_request(self, request):
        """Processa a requisição e adiciona ID único."""
        request.audit_id = str(uuid.uuid4())
        request.start_time = None
        
        # Captura informações da requisição
        request.client_ip = self.get_client_ip(request)
        request.user_agent = request.META.get('HTTP_USER_AGENT', '')
        
        return None
    
    def process_response(self, request, response):
        """Processa a resposta e registra a ação se necessário."""
        
        # Ignora paths específicos
        if any(request.path.startswith(path) for path in self.IGNORED_PATHS):
            return response
        
        # Só audita métodos específicos ou falhas de autenticação
        should_audit = (
            request.method in self.AUDITED_METHODS or
            response.status_code in [401, 403, 404, 500]
        )
        
        if should_audit:
            self._log_request(request, response)
        
        # Verifica segurança da requisição
        check_request_security(request, response)
        
        return response
    
    def process_exception(self, request, exception):
        """Processa exceções e registra erros."""
        self._log_exception(request, exception)
        return None
    
    def _log_request(self, request, response):
        """Registra a requisição no sistema de auditoria."""
        try:
            user = request.user if hasattr(request, 'user') else None
            
            # Determina a ação baseada no método e path
            action = self._determine_action(request.method, request.path)
            resource = self._determine_resource(request.path)
            
            # Captura dados da requisição (cuidado com dados sensíveis)
            request_data = self._sanitize_request_data(request)
            
            # Determina se foi bem-sucedida
            success = 200 <= response.status_code < 400
            
            # Registra no audit logger
            try:
                audit_logger.log_user_action(
                    user=user,
                    action=action,
                    resource=resource,
                    details={
                        'method': request.method,
                        'path': request.path,
                        'status_code': response.status_code,
                        'request_data': request_data,
                        'query_params': dict(request.GET)
                    },
                    ip_address=request.client_ip,
                    user_agent=request.user_agent,
                    request_id=request.audit_id,
                    success=success
                )
            except Exception as e:
                print(f"Erro no audit logger: {e}")
            
            # Salva no banco de dados para consultas rápidas
            self._save_audit_log(request, response, action, resource, success)
            
        except Exception as e:
            # Não deve quebrar a aplicação se o audit falhar
            import logging
            logging.getLogger('sistema_rh').error(
                f"Erro no audit middleware: {str(e)}"
            )
    
    def _log_exception(self, request, exception):
        """Registra exceções no sistema de auditoria."""
        try:
            user = request.user if hasattr(request, 'user') else None
            
            audit_logger.log_security_event(
                event_type='SYSTEM_ERROR',
                user=user,
                details={
                    'exception_type': type(exception).__name__,
                    'exception_message': str(exception),
                    'path': request.path,
                    'method': request.method
                },
                ip_address=getattr(request, 'client_ip', None),
                severity='ERROR'
            )
            
        except Exception:
            pass  # Falha silenciosa para não quebrar a aplicação
    
    def _determine_action(self, method, path):
        """Determina a ação baseada no método HTTP e path."""
        method_map = {
            'POST': 'CREATE',
            'PUT': 'UPDATE',
            'PATCH': 'UPDATE',
            'DELETE': 'DELETE',
            'GET': 'VIEW'
        }
        
        base_action = method_map.get(method, 'UNKNOWN')
        
        # Ações específicas baseadas no path
        if '/login' in path:
            return 'LOGIN'
        elif '/logout' in path:
            return 'LOGOUT'
        elif '/password' in path:
            return 'PASSWORD_CHANGE'
        elif '/export' in path:
            return 'EXPORT'
        elif '/import' in path:
            return 'IMPORT'
        
        return base_action
    
    def _determine_resource(self, path):
        """Determina o recurso baseado no path."""
        path_lower = path.lower()
        
        if '/employee' in path_lower or '/funcionario' in path_lower:
            return 'EMPLOYEE'
        elif '/payroll' in path_lower or '/folha' in path_lower:
            return 'PAYROLL'
        elif '/timecard' in path_lower or '/ponto' in path_lower:
            return 'TIMECARD'
        elif '/vacation' in path_lower or '/ferias' in path_lower:
            return 'VACATION'
        elif '/hiring' in path_lower or '/admissao' in path_lower:
            return 'HIRING'
        elif '/report' in path_lower or '/relatorio' in path_lower:
            return 'REPORT'
        elif '/user' in path_lower or '/usuario' in path_lower:
            return 'USER'
        elif '/admin' in path_lower:
            return 'ADMIN'
        
        return 'SYSTEM'
    
    def _sanitize_request_data(self, request):
        """Remove dados sensíveis dos dados da requisição."""
        sensitive_fields = [
            'password', 'senha', 'token', 'secret', 'key',
            'cpf', 'pis', 'bank_account', 'salary'
        ]
        
        try:
            if request.content_type == 'application/json':
                data = json.loads(request.body.decode('utf-8'))
            else:
                data = dict(request.POST)
            
            # Remove campos sensíveis
            sanitized = {}
            for key, value in data.items():
                if any(field in key.lower() for field in sensitive_fields):
                    sanitized[key] = '[REDACTED]'
                else:
                    sanitized[key] = value
            
            return sanitized
            
        except Exception:
            return {'error': 'Could not parse request data'}
    
    def _save_audit_log(self, request, response, action, resource, success):
        """Salva o log de auditoria no banco de dados."""
        try:
            user = request.user if hasattr(request, 'user') and not isinstance(request.user, AnonymousUser) else None
            
            AuditLog.objects.create(
                user=user,
                action=action,
                resource=resource,
                ip_address=request.client_ip,
                user_agent=request.user_agent[:500],  # Limita tamanho
                request_path=request.path,
                request_method=request.method,
                response_status=response.status_code,
                success=success,
                request_id=request.audit_id
            )
            
        except Exception as e:
            import logging
            logging.getLogger('sistema_rh').error(
                f"Erro ao salvar audit log: {str(e)}"
            )
    
    def get_client_ip(self, request):
        """Obtém o IP real do cliente considerando proxies."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip