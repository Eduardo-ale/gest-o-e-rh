"""
Configuração de logging estruturado em JSON para o sistema de RH.
"""
import json
import logging
import sys
from datetime import datetime
from typing import Dict, Any, Optional
from django.conf import settings
from django.contrib.auth.models import User


class JSONFormatter(logging.Formatter):
    """Formatador personalizado para logs em JSON."""
    
    def format(self, record):
        """Formata o log em estrutura JSON."""
        log_entry = {
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno,
        }
        
        # Adiciona informações extras se disponíveis
        if hasattr(record, 'user_id'):
            log_entry['user_id'] = record.user_id
        if hasattr(record, 'user_email'):
            log_entry['user_email'] = record.user_email
        if hasattr(record, 'action'):
            log_entry['action'] = record.action
        if hasattr(record, 'resource'):
            log_entry['resource'] = record.resource
        if hasattr(record, 'ip_address'):
            log_entry['ip_address'] = record.ip_address
        if hasattr(record, 'user_agent'):
            log_entry['user_agent'] = record.user_agent
        if hasattr(record, 'request_id'):
            log_entry['request_id'] = record.request_id
        if hasattr(record, 'extra_data'):
            log_entry['extra_data'] = record.extra_data
            
        # Adiciona informações de exceção se houver
        if record.exc_info:
            log_entry['exception'] = {
                'type': record.exc_info[0].__name__,
                'message': str(record.exc_info[1]),
                'traceback': self.formatException(record.exc_info)
            }
            
        return json.dumps(log_entry, ensure_ascii=False, default=str)


class AuditLogger:
    """Logger especializado para auditoria de ações do usuário."""
    
    def __init__(self):
        self.logger = logging.getLogger('audit')
    
    def log_user_action(
        self,
        user: Optional[User],
        action: str,
        resource: str,
        details: Dict[str, Any] = None,
        ip_address: str = None,
        user_agent: str = None,
        request_id: str = None,
        success: bool = True
    ):
        """
        Registra uma ação do usuário no sistema.
        
        Args:
            user: Usuário que executou a ação
            action: Tipo de ação (CREATE, UPDATE, DELETE, VIEW, etc.)
            resource: Recurso afetado (Employee, Payroll, etc.)
            details: Detalhes adicionais da ação
            ip_address: Endereço IP do usuário
            user_agent: User agent do navegador
            request_id: ID único da requisição
            success: Se a ação foi bem-sucedida
        """
        level = logging.INFO if success else logging.WARNING
        
        extra = {
            'user_id': user.id if user else None,
            'user_email': user.email if user else None,
            'action': action,
            'resource': resource,
            'ip_address': ip_address,
            'user_agent': user_agent,
            'request_id': request_id,
            'extra_data': {
                'success': success,
                'details': details or {}
            }
        }
        
        message = f"User action: {action} on {resource}"
        if not success:
            message += " (FAILED)"
            
        self.logger.log(level, message, extra=extra)
    
    def log_security_event(
        self,
        event_type: str,
        user: Optional[User],
        details: Dict[str, Any] = None,
        ip_address: str = None,
        severity: str = 'INFO'
    ):
        """
        Registra eventos de segurança.
        
        Args:
            event_type: Tipo do evento (LOGIN_FAILED, PERMISSION_DENIED, etc.)
            user: Usuário relacionado ao evento
            details: Detalhes do evento
            ip_address: Endereço IP
            severity: Severidade (INFO, WARNING, ERROR, CRITICAL)
        """
        level_map = {
            'INFO': logging.INFO,
            'WARNING': logging.WARNING,
            'ERROR': logging.ERROR,
            'CRITICAL': logging.CRITICAL
        }
        
        level = level_map.get(severity, logging.INFO)
        
        extra = {
            'user_id': user.id if user else None,
            'user_email': user.email if user else None,
            'action': 'SECURITY_EVENT',
            'resource': 'SYSTEM',
            'ip_address': ip_address,
            'extra_data': {
                'event_type': event_type,
                'severity': severity,
                'details': details or {}
            }
        }
        
        message = f"Security event: {event_type}"
        self.logger.log(level, message, extra=extra)


def setup_logging():
    """Configura o sistema de logging estruturado."""
    
    # Configuração base
    logging_config = {
        'version': 1,
        'disable_existing_loggers': False,
        'formatters': {
            'json': {
                '()': JSONFormatter,
            },
            'console': {
                'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            }
        },
        'handlers': {
            'audit_file': {
                'level': 'INFO',
                'class': 'logging.handlers.RotatingFileHandler',
                'filename': 'logs/audit.log',
                'maxBytes': 50 * 1024 * 1024,  # 50MB
                'backupCount': 10,
                'formatter': 'json',
                'encoding': 'utf-8'
            },
            'system_file': {
                'level': 'INFO',
                'class': 'logging.handlers.RotatingFileHandler',
                'filename': 'logs/sistema_rh.log',
                'maxBytes': 50 * 1024 * 1024,  # 50MB
                'backupCount': 10,
                'formatter': 'json',
                'encoding': 'utf-8'
            },
            'security_file': {
                'level': 'WARNING',
                'class': 'logging.handlers.RotatingFileHandler',
                'filename': 'logs/security.log',
                'maxBytes': 50 * 1024 * 1024,  # 50MB
                'backupCount': 20,
                'formatter': 'json',
                'encoding': 'utf-8'
            },
            'console': {
                'level': 'DEBUG' if settings.DEBUG else 'INFO',
                'class': 'logging.StreamHandler',
                'stream': sys.stdout,
                'formatter': 'console'
            }
        },
        'loggers': {
            'audit': {
                'handlers': ['audit_file', 'security_file'],
                'level': 'INFO',
                'propagate': False
            },
            'sistema_rh': {
                'handlers': ['system_file', 'console'],
                'level': 'INFO',
                'propagate': False
            },
            'django': {
                'handlers': ['system_file'],
                'level': 'INFO',
                'propagate': True
            },
            'django.security': {
                'handlers': ['security_file'],
                'level': 'WARNING',
                'propagate': False
            }
        },
        'root': {
            'handlers': ['console'],
            'level': 'INFO'
        }
    }
    
    from logging.config import dictConfig
    dictConfig(logging_config)


# Instância global do audit logger
audit_logger = AuditLogger()