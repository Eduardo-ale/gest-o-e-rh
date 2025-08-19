"""
Exceções para integrações externas
"""


class IntegrationError(Exception):
    """Exceção base para erros de integração"""
    pass


class APIError(IntegrationError):
    """Erro genérico de API"""
    pass


class RetryExhaustedError(IntegrationError):
    """Erro quando todas as tentativas de retry foram esgotadas"""
    pass


class FallbackError(IntegrationError):
    """Erro no sistema de fallback"""
    pass


class BankingAPIError(APIError):
    """Erro específico da API bancária"""
    pass


class GovernmentAPIError(APIError):
    """Erro específico das APIs governamentais"""
    pass


class ValidationError(IntegrationError):
    """Erro de validação de dados"""
    pass


class CircuitBreakerOpenError(IntegrationError):
    """Erro quando circuit breaker está aberto"""
    pass


class CacheError(IntegrationError):
    """Erro relacionado ao cache"""
    pass


class ConfigurationError(IntegrationError):
    """Erro de configuração"""
    pass