"""
Serviço principal de coordenação das integrações externas
"""
import logging
from typing import Dict, List, Optional, Any
from django.conf import settings
from .banking_client import BankingService
from .government_client import GovernmentSyncService
from .health_monitor import IntegrationHealthMonitor, AlertManager
from .cache_manager import cache_warmer, cache_invalidator, smart_cache
from .exceptions import IntegrationError

logger = logging.getLogger(__name__)


class IntegrationService:
    """Serviço principal para coordenação de todas as integrações externas"""
    
    def __init__(self):
        self.banking_service = BankingService()
        self.government_service = GovernmentSyncService()
        self.health_monitor = IntegrationHealthMonitor()
        self.alert_manager = AlertManager()
        
        # Configurar logging
        self._setup_logging()
    
    def _setup_logging(self):
        """Configura logging específico para integrações"""
        integration_logger = logging.getLogger('sistema_rh.integrations')
        integration_logger.setLevel(logging.INFO)
        
        # Handler para arquivo específico de integrações
        if not integration_logger.handlers:
            handler = logging.FileHandler('logs/integrations.log')
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            integration_logger.addHandler(handler)
    
    # Métodos de validação bancária
    def validate_employee_banking_data(self, employee_data: Dict) -> Dict:
        """
        Valida dados bancários de um funcionário
        
        Args:
            employee_data: Dados do funcionário incluindo informações bancárias
            
        Returns:
            Dict com resultado da validação
        """
        try:
            logger.info(f"Validando dados bancários do funcionário: {employee_data.get('name', 'N/A')}")
            
            result = self.banking_service.validate_employee_bank_data(employee_data)
            
            # Registrar uso do cache
            smart_cache.record_cache_usage(
                'banking', 'validate_employee_bank_data', 
                result.get('cached', False)
            )
            
            logger.info(f"Validação bancária concluída: {'sucesso' if result['valid'] else 'falha'}")
            return result
            
        except Exception as e:
            logger.error(f"Erro na validação bancária: {str(e)}")
            raise IntegrationError(f"Falha na validação bancária: {str(e)}")
    
    # Métodos de sincronização governamental
    def sync_employee_admission_to_government(self, employee_data: Dict) -> Dict:
        """
        Sincroniza admissão de funcionário com órgãos governamentais
        
        Args:
            employee_data: Dados do funcionário para admissão
            
        Returns:
            Dict com resultado da sincronização
        """
        try:
            logger.info(f"Sincronizando admissão com governo: CPF {employee_data.get('cpf', 'N/A')}")
            
            result = self.government_service.sync_employee_admission(employee_data)
            
            if result['success']:
                logger.info(f"Admissão sincronizada com sucesso: {result.get('esocial_receipt', 'N/A')}")
            else:
                logger.warning(f"Falha na sincronização: {result.get('error', 'Erro desconhecido')}")
            
            return result
            
        except Exception as e:
            logger.error(f"Erro na sincronização de admissão: {str(e)}")
            raise IntegrationError(f"Falha na sincronização de admissão: {str(e)}")
    
    def sync_payroll_to_government(self, payroll_data: List[Dict]) -> Dict:
        """
        Sincroniza período de folha com órgãos governamentais
        
        Args:
            payroll_data: Lista com dados da folha de todos os funcionários
            
        Returns:
            Dict com resultado da sincronização
        """
        try:
            logger.info(f"Sincronizando folha com governo: {len(payroll_data)} funcionários")
            
            result = self.government_service.sync_payroll_period(payroll_data)
            
            logger.info(f"Sincronização de folha concluída: "
                       f"{result['successful_sends']}/{result['total_employees']} enviados")
            
            return result
            
        except Exception as e:
            logger.error(f"Erro na sincronização de folha: {str(e)}")
            raise IntegrationError(f"Falha na sincronização de folha: {str(e)}")
    
    # Métodos de monitoramento
    def get_integrations_health_status(self, use_cache: bool = True) -> Dict:
        """
        Obtém status de saúde de todas as integrações
        
        Args:
            use_cache: Se deve usar cache ou forçar nova verificação
            
        Returns:
            Dict com status de saúde
        """
        try:
            if use_cache:
                cached_status = self.health_monitor.get_cached_status()
                if cached_status:
                    logger.debug("Status de saúde obtido do cache")
                    return cached_status
            
            logger.info("Executando verificação de saúde das integrações")
            status = self.health_monitor.check_all_integrations()
            
            # Verificar e gerar alertas
            alerts = self.alert_manager.check_alerts(status)
            if alerts:
                logger.warning(f"Gerados {len(alerts)} alertas de integração")
            
            return status
            
        except Exception as e:
            logger.error(f"Erro ao verificar saúde das integrações: {str(e)}")
            raise IntegrationError(f"Falha na verificação de saúde: {str(e)}")
    
    def get_integration_alerts(self) -> List[Dict]:
        """
        Obtém alertas ativos das integrações
        
        Returns:
            Lista de alertas ativos
        """
        try:
            alerts = self.alert_manager.get_active_alerts()
            logger.debug(f"Obtidos {len(alerts)} alertas ativos")
            return alerts
            
        except Exception as e:
            logger.error(f"Erro ao obter alertas: {str(e)}")
            return []
    
    def clear_integration_alerts(self, integration_name: Optional[str] = None):
        """
        Limpa alertas das integrações
        
        Args:
            integration_name: Nome da integração (None para limpar todos)
        """
        try:
            self.alert_manager.clear_alerts(integration_name)
            logger.info(f"Alertas limpos: {integration_name or 'todos'}")
            
        except Exception as e:
            logger.error(f"Erro ao limpar alertas: {str(e)}")
    
    # Métodos de cache
    def warm_integration_caches(self):
        """Aquece caches das integrações"""
        try:
            logger.info("Iniciando aquecimento de caches das integrações")
            cache_warmer.warm_all_caches()
            logger.info("Aquecimento de caches concluído")
            
        except Exception as e:
            logger.error(f"Erro no aquecimento de caches: {str(e)}")
    
    def invalidate_employee_cache(self, employee_id: str):
        """
        Invalida cache relacionado a um funcionário
        
        Args:
            employee_id: ID do funcionário
        """
        try:
            cache_invalidator.invalidate_employee_cache(employee_id)
            logger.info(f"Cache do funcionário {employee_id} invalidado")
            
        except Exception as e:
            logger.error(f"Erro ao invalidar cache do funcionário: {str(e)}")
    
    def get_cache_efficiency_report(self) -> Dict:
        """
        Obtém relatório de eficiência do cache
        
        Returns:
            Dict com estatísticas de eficiência do cache
        """
        try:
            report = smart_cache.get_cache_efficiency_report()
            logger.debug("Relatório de eficiência do cache gerado")
            return report
            
        except Exception as e:
            logger.error(f"Erro ao gerar relatório de cache: {str(e)}")
            return {'error': str(e)}
    
    # Métodos utilitários
    def test_all_integrations(self) -> Dict:
        """
        Testa todas as integrações com dados fictícios
        
        Returns:
            Dict com resultado dos testes
        """
        test_results = {
            'banking': {'status': 'unknown', 'details': ''},
            'government': {'status': 'unknown', 'details': ''},
            'overall_status': 'unknown'
        }
        
        try:
            logger.info("Iniciando teste de todas as integrações")
            
            # Testar integração bancária
            try:
                test_data = {
                    'bank_code': '001',
                    'agency': '0001',
                    'account': '00000-0'
                }
                banking_result = self.banking_service.validate_employee_bank_data(test_data)
                test_results['banking']['status'] = 'success' if not banking_result.get('errors') else 'warning'
                test_results['banking']['details'] = 'Integração bancária respondendo'
                
            except Exception as e:
                test_results['banking']['status'] = 'error'
                test_results['banking']['details'] = str(e)
            
            # Testar integração governamental
            try:
                # Teste simplificado - apenas verificar se serviços estão disponíveis
                health_status = self.get_integrations_health_status(use_cache=False)
                gov_integrations = [
                    i for i in health_status.get('integrations', []) 
                    if i['name'] in ['esocial_api', 'receita_federal_api']
                ]
                
                if gov_integrations:
                    healthy_count = sum(1 for i in gov_integrations if i['status'] == 'HEALTHY')
                    if healthy_count == len(gov_integrations):
                        test_results['government']['status'] = 'success'
                        test_results['government']['details'] = 'Todas as integrações governamentais saudáveis'
                    elif healthy_count > 0:
                        test_results['government']['status'] = 'warning'
                        test_results['government']['details'] = f'{healthy_count}/{len(gov_integrations)} integrações saudáveis'
                    else:
                        test_results['government']['status'] = 'error'
                        test_results['government']['details'] = 'Nenhuma integração governamental saudável'
                else:
                    test_results['government']['status'] = 'warning'
                    test_results['government']['details'] = 'Integrações governamentais não configuradas'
                    
            except Exception as e:
                test_results['government']['status'] = 'error'
                test_results['government']['details'] = str(e)
            
            # Determinar status geral
            statuses = [test_results['banking']['status'], test_results['government']['status']]
            if all(s == 'success' for s in statuses):
                test_results['overall_status'] = 'success'
            elif any(s == 'error' for s in statuses):
                test_results['overall_status'] = 'error'
            else:
                test_results['overall_status'] = 'warning'
            
            logger.info(f"Teste de integrações concluído: {test_results['overall_status']}")
            return test_results
            
        except Exception as e:
            logger.error(f"Erro no teste de integrações: {str(e)}")
            test_results['overall_status'] = 'error'
            test_results['error'] = str(e)
            return test_results
    
    def get_integration_summary(self) -> Dict:
        """
        Obtém resumo do status de todas as integrações
        
        Returns:
            Dict com resumo das integrações
        """
        try:
            health_status = self.get_integrations_health_status()
            alerts = self.get_integration_alerts()
            cache_report = self.get_cache_efficiency_report()
            
            summary = {
                'health': {
                    'overall_status': health_status.get('overall_status', 'UNKNOWN'),
                    'healthy_count': health_status.get('healthy_count', 0),
                    'unhealthy_count': health_status.get('unhealthy_count', 0),
                    'last_check': health_status.get('timestamp')
                },
                'alerts': {
                    'total_alerts': len(alerts),
                    'critical_alerts': len([a for a in alerts if a.get('severity') == 'CRITICAL']),
                    'warning_alerts': len([a for a in alerts if a.get('severity') == 'WARNING'])
                },
                'cache': {
                    'overall_hit_rate': cache_report.get('overall_hit_rate', 0),
                    'total_methods': len(cache_report.get('methods', {})),
                    'recommendations_count': len(cache_report.get('recommendations', []))
                },
                'integrations': {}
            }
            
            # Adicionar detalhes por integração
            for integration in health_status.get('integrations', []):
                summary['integrations'][integration['name']] = {
                    'status': integration['status'],
                    'last_check': integration.get('last_check'),
                    'response_time': integration.get('response_time'),
                    'has_alerts': any(
                        a.get('integration') == integration['name'] for a in alerts
                    )
                }
            
            logger.debug("Resumo de integrações gerado")
            return summary
            
        except Exception as e:
            logger.error(f"Erro ao gerar resumo de integrações: {str(e)}")
            return {'error': str(e)}


# Instância global do serviço de integração
integration_service = IntegrationService()