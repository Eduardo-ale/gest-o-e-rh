"""
Sistema de monitoramento de saúde das integrações externas
"""
import time
import logging
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from django.core.cache import cache
from django.conf import settings
from .banking_client import BankingAPIClient
from .government_client import eSocialClient, ReceitaFederalClient
from .exceptions import IntegrationError

logger = logging.getLogger(__name__)


class HealthCheck:
    """Classe para verificação de saúde de uma integração"""
    
    def __init__(self, name: str, client, check_method: str, timeout: int = 30):
        self.name = name
        self.client = client
        self.check_method = check_method
        self.timeout = timeout
        self.last_check = None
        self.status = 'UNKNOWN'
        self.response_time = None
        self.error_message = None
    
    def check_health(self) -> Dict:
        """
        Executa verificação de saúde
        
        Returns:
            Dict com resultado da verificação
        """
        start_time = time.time()
        
        try:
            # Executar método de verificação específico
            method = getattr(self.client, self.check_method)
            result = method()
            
            self.response_time = time.time() - start_time
            self.status = 'HEALTHY' if result else 'UNHEALTHY'
            self.error_message = None
            self.last_check = datetime.now()
            
            logger.info(f"Health check {self.name}: {self.status} ({self.response_time:.2f}s)")
            
        except Exception as e:
            self.response_time = time.time() - start_time
            self.status = 'UNHEALTHY'
            self.error_message = str(e)
            self.last_check = datetime.now()
            
            logger.error(f"Health check {self.name} falhou: {str(e)}")
        
        return self.get_status()
    
    def get_status(self) -> Dict:
        """
        Retorna status atual da verificação
        
        Returns:
            Dict com informações de status
        """
        return {
            'name': self.name,
            'status': self.status,
            'last_check': self.last_check.isoformat() if self.last_check else None,
            'response_time': self.response_time,
            'error_message': self.error_message
        }


class IntegrationHealthMonitor:
    """Monitor de saúde das integrações externas"""
    
    def __init__(self):
        self.health_checks = []
        self._setup_health_checks()
    
    def _setup_health_checks(self):
        """Configura verificações de saúde para todas as integrações"""
        
        # Banking API
        try:
            banking_client = BankingAPIClient()
            self.health_checks.append(
                HealthCheck('banking_api', banking_client, '_health_check')
            )
        except Exception as e:
            logger.warning(f"Não foi possível configurar health check bancário: {str(e)}")
        
        # eSocial
        try:
            esocial_client = eSocialClient()
            self.health_checks.append(
                HealthCheck('esocial_api', esocial_client, '_health_check')
            )
        except Exception as e:
            logger.warning(f"Não foi possível configurar health check eSocial: {str(e)}")
        
        # Receita Federal
        try:
            receita_client = ReceitaFederalClient()
            self.health_checks.append(
                HealthCheck('receita_federal_api', receita_client, '_health_check')
            )
        except Exception as e:
            logger.warning(f"Não foi possível configurar health check Receita: {str(e)}")
    
    def check_all_integrations(self) -> Dict:
        """
        Executa verificação de saúde em todas as integrações
        
        Returns:
            Dict com status de todas as integrações
        """
        results = {
            'timestamp': datetime.now().isoformat(),
            'overall_status': 'HEALTHY',
            'integrations': [],
            'healthy_count': 0,
            'unhealthy_count': 0,
            'unknown_count': 0
        }
        
        for health_check in self.health_checks:
            try:
                status = health_check.check_health()
                results['integrations'].append(status)
                
                if status['status'] == 'HEALTHY':
                    results['healthy_count'] += 1
                elif status['status'] == 'UNHEALTHY':
                    results['unhealthy_count'] += 1
                else:
                    results['unknown_count'] += 1
                    
            except Exception as e:
                logger.error(f"Erro ao verificar {health_check.name}: {str(e)}")
                results['integrations'].append({
                    'name': health_check.name,
                    'status': 'ERROR',
                    'error_message': str(e)
                })
                results['unhealthy_count'] += 1
        
        # Determinar status geral
        if results['unhealthy_count'] > 0:
            results['overall_status'] = 'DEGRADED' if results['healthy_count'] > 0 else 'UNHEALTHY'
        
        # Cache do resultado por 5 minutos
        cache.set('integration_health_status', results, 300)
        
        logger.info(f"Health check completo: {results['overall_status']} "
                   f"({results['healthy_count']} saudáveis, {results['unhealthy_count']} com problemas)")
        
        return results
    
    def get_integration_status(self, integration_name: str) -> Optional[Dict]:
        """
        Obtém status de uma integração específica
        
        Args:
            integration_name: Nome da integração
            
        Returns:
            Dict com status da integração ou None se não encontrada
        """
        for health_check in self.health_checks:
            if health_check.name == integration_name:
                return health_check.get_status()
        
        return None
    
    def get_cached_status(self) -> Optional[Dict]:
        """
        Obtém status em cache das integrações
        
        Returns:
            Dict com status em cache ou None se não disponível
        """
        return cache.get('integration_health_status')
    
    def get_integration_metrics(self, hours: int = 24) -> Dict:
        """
        Obtém métricas das integrações nas últimas horas
        
        Args:
            hours: Número de horas para análise
            
        Returns:
            Dict com métricas das integrações
        """
        metrics = {
            'period_hours': hours,
            'integrations': {},
            'summary': {
                'total_checks': 0,
                'successful_checks': 0,
                'failed_checks': 0,
                'average_response_time': 0
            }
        }
        
        # Buscar dados do cache ou logs
        for health_check in self.health_checks:
            integration_metrics = self._get_integration_metrics(health_check.name, hours)
            metrics['integrations'][health_check.name] = integration_metrics
            
            # Atualizar sumário
            metrics['summary']['total_checks'] += integration_metrics['total_checks']
            metrics['summary']['successful_checks'] += integration_metrics['successful_checks']
            metrics['summary']['failed_checks'] += integration_metrics['failed_checks']
        
        # Calcular média de tempo de resposta
        if metrics['summary']['total_checks'] > 0:
            total_response_time = sum(
                m['average_response_time'] * m['total_checks'] 
                for m in metrics['integrations'].values()
            )
            metrics['summary']['average_response_time'] = (
                total_response_time / metrics['summary']['total_checks']
            )
        
        return metrics
    
    def _get_integration_metrics(self, integration_name: str, hours: int) -> Dict:
        """
        Obtém métricas de uma integração específica
        
        Args:
            integration_name: Nome da integração
            hours: Período em horas
            
        Returns:
            Dict com métricas da integração
        """
        cache_key = f"integration_metrics_{integration_name}_{hours}h"
        cached_metrics = cache.get(cache_key)
        
        if cached_metrics:
            return cached_metrics
        
        # Simular métricas (em produção, buscar de logs ou banco)
        metrics = {
            'total_checks': 0,
            'successful_checks': 0,
            'failed_checks': 0,
            'average_response_time': 0,
            'uptime_percentage': 0,
            'last_failure': None,
            'error_rate': 0
        }
        
        # Cache por 15 minutos
        cache.set(cache_key, metrics, 900)
        
        return metrics


class AlertManager:
    """Gerenciador de alertas para integrações"""
    
    def __init__(self):
        self.alert_thresholds = {
            'response_time': 5.0,  # segundos
            'error_rate': 0.1,     # 10%
            'uptime': 0.95         # 95%
        }
    
    def check_alerts(self, health_status: Dict) -> List[Dict]:
        """
        Verifica se há alertas a serem disparados
        
        Args:
            health_status: Status de saúde das integrações
            
        Returns:
            Lista de alertas
        """
        alerts = []
        
        for integration in health_status['integrations']:
            # Alerta de integração inativa
            if integration['status'] == 'UNHEALTHY':
                alerts.append({
                    'type': 'INTEGRATION_DOWN',
                    'severity': 'CRITICAL',
                    'integration': integration['name'],
                    'message': f"Integração {integration['name']} está inativa",
                    'details': integration.get('error_message', ''),
                    'timestamp': datetime.now().isoformat()
                })
            
            # Alerta de tempo de resposta alto
            if (integration.get('response_time', 0) > self.alert_thresholds['response_time']):
                alerts.append({
                    'type': 'HIGH_RESPONSE_TIME',
                    'severity': 'WARNING',
                    'integration': integration['name'],
                    'message': f"Tempo de resposta alto: {integration['response_time']:.2f}s",
                    'threshold': self.alert_thresholds['response_time'],
                    'timestamp': datetime.now().isoformat()
                })
        
        # Salvar alertas no cache
        if alerts:
            existing_alerts = cache.get('integration_alerts', [])
            existing_alerts.extend(alerts)
            cache.set('integration_alerts', existing_alerts, 3600)  # 1 hora
            
            logger.warning(f"Gerados {len(alerts)} alertas de integração")
        
        return alerts
    
    def get_active_alerts(self) -> List[Dict]:
        """
        Obtém alertas ativos
        
        Returns:
            Lista de alertas ativos
        """
        return cache.get('integration_alerts', [])
    
    def clear_alerts(self, integration_name: Optional[str] = None):
        """
        Limpa alertas
        
        Args:
            integration_name: Nome da integração (None para limpar todos)
        """
        try:
            if integration_name:
                alerts = cache.get('integration_alerts', [])
                filtered_alerts = [
                    alert for alert in alerts 
                    if alert.get('integration') != integration_name
                ]
                cache.set('integration_alerts', filtered_alerts, 3600)
            else:
                cache.delete('integration_alerts')
            
            logger.info(f"Alertas limpos para: {integration_name or 'todas as integrações'}")
        except Exception as e:
            logger.error(f"Erro ao limpar alertas: {str(e)}")


# Adicionar métodos de health check aos clientes existentes
def _add_health_check_methods():
    """Adiciona métodos de health check aos clientes"""
    
    def banking_health_check(self):
        """Health check para API bancária"""
        try:
            # Tentar obter lista de bancos como teste
            banks = self.get_bank_list()
            return len(banks) > 0
        except Exception:
            return False
    
    def esocial_health_check(self):
        """Health check para eSocial"""
        try:
            # Tentar consultar status de um evento fictício
            # Em produção, usar endpoint de status da API
            return True  # Simplificado para exemplo
        except Exception:
            return False
    
    def receita_health_check(self):
        """Health check para Receita Federal"""
        try:
            # Tentar validar um CPF de teste
            # Em produção, usar endpoint de status da API
            return True  # Simplificado para exemplo
        except Exception:
            return False
    
    # Adicionar métodos às classes
    BankingAPIClient._health_check = banking_health_check
    eSocialClient._health_check = esocial_health_check
    ReceitaFederalClient._health_check = receita_health_check


# Executar configuração
_add_health_check_methods()