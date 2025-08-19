"""
Comando para verificar status das integrações
"""
from django.core.management.base import BaseCommand
from sistema_rh.integrations.integration_service import integration_service


class Command(BaseCommand):
    help = 'Verifica status de saúde das integrações externas'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--detailed',
            action='store_true',
            help='Exibe informações detalhadas'
        )
        parser.add_argument(
            '--alerts',
            action='store_true',
            help='Exibe alertas ativos'
        )
        parser.add_argument(
            '--cache-report',
            action='store_true',
            help='Exibe relatório de eficiência do cache'
        )
    
    def handle(self, *args, **options):
        detailed = options['detailed']
        show_alerts = options['alerts']
        cache_report = options['cache_report']
        
        self.stdout.write(
            self.style.SUCCESS('=== Status das Integrações ===')
        )
        
        try:
            # Status geral
            summary = integration_service.get_integration_summary()
            self.display_summary(summary, detailed)
            
            # Alertas
            if show_alerts:
                self.display_alerts()
            
            # Relatório de cache
            if cache_report:
                self.display_cache_report()
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Erro ao obter status: {str(e)}')
            )
    
    def display_summary(self, summary, detailed=False):
        """Exibe resumo do status"""
        
        # Status geral de saúde
        health = summary.get('health', {})
        overall_status = health.get('overall_status', 'UNKNOWN')
        
        status_colors = {
            'HEALTHY': self.style.SUCCESS,
            'DEGRADED': self.style.WARNING,
            'UNHEALTHY': self.style.ERROR,
            'UNKNOWN': self.style.WARNING
        }
        
        color_func = status_colors.get(overall_status, self.style.WARNING)
        self.stdout.write(f'Status Geral: {color_func(overall_status)}')
        
        # Contadores
        healthy_count = health.get('healthy_count', 0)
        unhealthy_count = health.get('unhealthy_count', 0)
        
        self.stdout.write(f'Integrações Saudáveis: {healthy_count}')
        self.stdout.write(f'Integrações com Problemas: {unhealthy_count}')
        
        # Alertas
        alerts = summary.get('alerts', {})
        total_alerts = alerts.get('total_alerts', 0)
        critical_alerts = alerts.get('critical_alerts', 0)
        
        if total_alerts > 0:
            self.stdout.write(
                self.style.WARNING(f'Alertas Ativos: {total_alerts} (Críticos: {critical_alerts})')
            )
        else:
            self.stdout.write(
                self.style.SUCCESS('Nenhum alerta ativo')
            )
        
        # Cache
        cache_info = summary.get('cache', {})
        hit_rate = cache_info.get('overall_hit_rate', 0)
        self.stdout.write(f'Taxa de Acerto do Cache: {hit_rate:.1%}')
        
        # Detalhes por integração
        if detailed:
            self.stdout.write('\n--- Detalhes por Integração ---')
            integrations = summary.get('integrations', {})
            
            for name, details in integrations.items():
                status = details.get('status', 'UNKNOWN')
                color_func = status_colors.get(status, self.style.WARNING)
                
                self.stdout.write(f'{name}: {color_func(status)}')
                
                if details.get('response_time'):
                    self.stdout.write(f'  Tempo de Resposta: {details["response_time"]:.2f}s')
                
                if details.get('has_alerts'):
                    self.stdout.write('  ⚠ Possui alertas ativos')
    
    def display_alerts(self):
        """Exibe alertas ativos"""
        self.stdout.write('\n--- Alertas Ativos ---')
        
        try:
            alerts = integration_service.get_integration_alerts()
            
            if not alerts:
                self.stdout.write(
                    self.style.SUCCESS('Nenhum alerta ativo')
                )
                return
            
            for alert in alerts:
                severity = alert.get('severity', 'UNKNOWN')
                integration = alert.get('integration', 'N/A')
                message = alert.get('message', 'Sem mensagem')
                
                color_func = self.style.ERROR if severity == 'CRITICAL' else self.style.WARNING
                
                self.stdout.write(f'{color_func(severity)}: {integration} - {message}')
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Erro ao obter alertas: {str(e)}')
            )
    
    def display_cache_report(self):
        """Exibe relatório de cache"""
        self.stdout.write('\n--- Relatório de Cache ---')
        
        try:
            report = integration_service.get_cache_efficiency_report()
            
            if 'error' in report:
                self.stdout.write(
                    self.style.ERROR(f'Erro no relatório: {report["error"]}')
                )
                return
            
            # Taxa geral
            overall_hit_rate = report.get('overall_hit_rate', 0)
            self.stdout.write(f'Taxa Geral de Acerto: {overall_hit_rate:.1%}')
            
            # Métodos
            methods = report.get('methods', {})
            if methods:
                self.stdout.write('\nEficiência por Método:')
                for method, stats in methods.items():
                    hit_rate = stats.get('hit_rate', 0)
                    total_requests = stats.get('total_requests', 0)
                    
                    self.stdout.write(f'  {method}: {hit_rate:.1%} ({total_requests} requisições)')
            
            # Recomendações
            recommendations = report.get('recommendations', [])
            if recommendations:
                self.stdout.write('\nRecomendações:')
                for rec in recommendations:
                    self.stdout.write(f'  • {rec}')
                    
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Erro ao obter relatório de cache: {str(e)}')
            )