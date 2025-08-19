"""
Cliente base para integrações com sistema de retry e fallback
"""
import requests
import time
import logging
from typing import Dict, Optional, Any, Callable
from abc import ABC, abstractmethod
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from django.conf import settings
from .exceptions import APIError, RetryExhaustedError, FallbackError

logger = logging.getLogger(__name__)


class BaseAPIClient(ABC):
    """Cliente base para APIs externas com retry e fallback"""
    
    def __init__(self, base_url: str, timeout: int = 30, max_retries: int = 3):
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
        self.max_retries = max_retries
        self.session = self._create_session()
        
    def _create_session(self) -> requests.Session:
        """Cria sessão HTTP com configurações de retry"""
        session = requests.Session()
        
        # Configurar estratégia de retry
        retry_strategy = Retry(
            total=self.max_retries,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["HEAD", "GET", "OPTIONS", "POST", "PUT"],
            backoff_factor=1,
            raise_on_status=False
        )
        
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        return session
    
    @abstractmethod
    def get_headers(self) -> Dict[str, str]:
        """Headers padrão para requisições"""
        pass
    
    def get(self, endpoint: str, params: Optional[Dict] = None, **kwargs) -> Dict:
        """Executa requisição GET com retry"""
        return self._request('GET', endpoint, params=params, **kwargs)
    
    def post(self, endpoint: str, data: Optional[Dict] = None, **kwargs) -> Dict:
        """Executa requisição POST com retry"""
        return self._request('POST', endpoint, json=data, **kwargs)
    
    def put(self, endpoint: str, data: Optional[Dict] = None, **kwargs) -> Dict:
        """Executa requisição PUT com retry"""
        return self._request('PUT', endpoint, json=data, **kwargs)
    
    def delete(self, endpoint: str, **kwargs) -> Dict:
        """Executa requisição DELETE com retry"""
        return self._request('DELETE', endpoint, **kwargs)
    
    def _request(self, method: str, endpoint: str, **kwargs) -> Dict:
        """
        Executa requisição HTTP com retry automático e fallback
        
        Args:
            method: Método HTTP
            endpoint: Endpoint da API
            **kwargs: Argumentos adicionais para requests
            
        Returns:
            Dict com resposta da API
            
        Raises:
            RetryExhaustedError: Quando todas as tentativas falharam
        """
        url = f"{self.base_url}{endpoint}"
        headers = kwargs.pop('headers', {})
        headers.update(self.get_headers())
        
        last_exception = None
        
        for attempt in range(self.max_retries + 1):
            try:
                logger.info(f"Tentativa {attempt + 1}/{self.max_retries + 1}: {method} {url}")
                
                response = self.session.request(
                    method=method,
                    url=url,
                    headers=headers,
                    timeout=self.timeout,
                    **kwargs
                )
                
                # Log da resposta
                logger.info(f"Resposta: {response.status_code} - {url}")
                
                if response.status_code == 200:
                    return self._parse_response(response)
                elif response.status_code in [429, 500, 502, 503, 504]:
                    # Erros que justificam retry
                    raise APIError(f"Erro HTTP {response.status_code}: {response.text}")
                else:
                    # Erros que não justificam retry
                    return self._handle_error_response(response)
                    
            except requests.exceptions.RequestException as e:
                last_exception = e
                logger.warning(f"Erro na tentativa {attempt + 1}: {str(e)}")
                
                if attempt < self.max_retries:
                    wait_time = self._calculate_backoff(attempt)
                    logger.info(f"Aguardando {wait_time}s antes da próxima tentativa")
                    time.sleep(wait_time)
                else:
                    break
            
            except APIError as e:
                last_exception = e
                logger.warning(f"Erro de API na tentativa {attempt + 1}: {str(e)}")
                
                if attempt < self.max_retries:
                    wait_time = self._calculate_backoff(attempt)
                    time.sleep(wait_time)
                else:
                    break
        
        # Tentar fallback se disponível
        fallback_result = self._try_fallback(method, endpoint, **kwargs)
        if fallback_result is not None:
            return fallback_result
        
        # Todas as tentativas falharam
        logger.error(f"Todas as tentativas falharam para {method} {url}")
        raise RetryExhaustedError(
            f"Falha após {self.max_retries + 1} tentativas: {str(last_exception)}"
        )
    
    def _calculate_backoff(self, attempt: int) -> float:
        """
        Calcula tempo de espera exponencial
        
        Args:
            attempt: Número da tentativa (0-based)
            
        Returns:
            Tempo de espera em segundos
        """
        base_delay = 1
        max_delay = 60
        delay = min(base_delay * (2 ** attempt), max_delay)
        
        # Adicionar jitter para evitar thundering herd
        import random
        jitter = random.uniform(0.1, 0.3) * delay
        
        return delay + jitter
    
    def _parse_response(self, response: requests.Response) -> Dict:
        """
        Parse da resposta HTTP
        
        Args:
            response: Resposta HTTP
            
        Returns:
            Dict com dados da resposta
        """
        try:
            if response.headers.get('content-type', '').startswith('application/json'):
                return response.json()
            else:
                return {'content': response.text, 'status_code': response.status_code}
        except ValueError:
            return {'content': response.text, 'status_code': response.status_code}
    
    def _handle_error_response(self, response: requests.Response) -> Dict:
        """
        Trata respostas de erro que não justificam retry
        
        Args:
            response: Resposta HTTP com erro
            
        Returns:
            Dict com informações do erro
        """
        error_data = {
            'error': True,
            'status_code': response.status_code,
            'message': response.text
        }
        
        try:
            if response.headers.get('content-type', '').startswith('application/json'):
                error_data.update(response.json())
        except ValueError:
            pass
        
        logger.error(f"Erro HTTP {response.status_code}: {response.text}")
        return error_data
    
    def _try_fallback(self, method: str, endpoint: str, **kwargs) -> Optional[Dict]:
        """
        Tenta executar fallback se disponível
        
        Args:
            method: Método HTTP
            endpoint: Endpoint da API
            **kwargs: Argumentos da requisição
            
        Returns:
            Resultado do fallback ou None se não disponível
        """
        fallback_method = getattr(self, f'_fallback_{method.lower()}_{endpoint.replace("/", "_").strip("_")}', None)
        
        if fallback_method and callable(fallback_method):
            try:
                logger.info(f"Executando fallback para {method} {endpoint}")
                return fallback_method(**kwargs)
            except Exception as e:
                logger.error(f"Fallback falhou: {str(e)}")
                raise FallbackError(f"Fallback falhou: {str(e)}")
        
        return None


class CircuitBreaker:
    """Implementação de Circuit Breaker para APIs externas"""
    
    def __init__(self, failure_threshold: int = 5, recovery_timeout: int = 60):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = 'CLOSED'  # CLOSED, OPEN, HALF_OPEN
    
    def call(self, func: Callable, *args, **kwargs) -> Any:
        """
        Executa função com circuit breaker
        
        Args:
            func: Função a ser executada
            *args: Argumentos posicionais
            **kwargs: Argumentos nomeados
            
        Returns:
            Resultado da função
            
        Raises:
            CircuitBreakerOpenError: Quando circuit está aberto
        """
        if self.state == 'OPEN':
            if self._should_attempt_reset():
                self.state = 'HALF_OPEN'
            else:
                raise CircuitBreakerOpenError("Circuit breaker está aberto")
        
        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result
        except Exception as e:
            self._on_failure()
            raise e
    
    def _should_attempt_reset(self) -> bool:
        """Verifica se deve tentar resetar o circuit"""
        if self.last_failure_time is None:
            return False
        
        return time.time() - self.last_failure_time >= self.recovery_timeout
    
    def _on_success(self):
        """Callback de sucesso"""
        self.failure_count = 0
        self.state = 'CLOSED'
    
    def _on_failure(self):
        """Callback de falha"""
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.failure_count >= self.failure_threshold:
            self.state = 'OPEN'


class CircuitBreakerOpenError(Exception):
    """Exceção quando circuit breaker está aberto"""
    pass