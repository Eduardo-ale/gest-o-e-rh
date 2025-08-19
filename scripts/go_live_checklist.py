#!/usr/bin/env python
"""
Checklist de Go-Live - Sistema de Gestão de RH
Validação final antes da entrada em produção
"""

import os
import sys
import json
import subprocess
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Tuple

# Adicionar o diretório raiz ao path
sys.path.append(str(Path(__file__).parent.parent))

import django
from django.conf import settings

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings_test')
django.setup()

from django.db import connection
from django.core.management import call_command
from django.contrib.auth.models import User
from authentication.models import UserProfile
from admissao.models import Employee


class GoLiveChecker:
    """Verificador de prontidão para go-live"""
    
    def __init__(self):
        self.checks = []
        self.passed_checks = 0
        self.failed_checks = 0
        self.warnings = 0
        self.critical_issues = []
        self.recommendations = []
        
    def check_database_readiness(self) -> Tuple[bool, str, str]:
        """Verificar prontidão do banco de dados"""
        try:
            with connection.cursor() as cursor:
                # Verificar conexão
                cursor.execute("SELECT 1")
                
                # Verificar se todas as migrações foram aplicadas
                from django.db.migrations.executor import MigrationExecutor
                executor = MigrationExecutor(connection)
                plan = executor.migration_plan(executor.loader.graph.leaf_nodes())
                
                if plan:
                    return False, "FALHOU", f"{len(plan)} migrações pendentes"
                
                # Verificar integridade dos dados
                cursor.execute("""
                    SELECT COUNT(*) FROM information_schema.tables 
                    WHERE table_schema = 'public'
                """)
                table_count = cursor.fetchone()[0]
                
                if table_count < 10:  # Esperamos pelo menos 10 tabelas
                    return False, "FALHOU", f"Apenas {table_count} tabelas encontradas"
                
                # Verificar índices críticos
                cursor.execute("""
                    SELECT COUNT(*) FROM pg_indexes 
                    WHERE schemaname = 'public'
                """)
                index_count = cursor.fetchone()[0]
                
                if index_count < 20:  # Esperamos pelo menos 20 índices
                    return False, "AVISO", f"Apenas {index_count} índices encontrados"
                    
                return True, "PASSOU", f"{table_count} tabelas, {index_count} índices"
                
        except Exception as e:
            return False, "FALHOU", f"Erro de conexão: {str(e)}"
            
    def check_environment_configuration(self) -> Tuple[bool, str, str]:
        """Verificar configuração do ambiente"""
        issues = []
        
        # Verificar variáveis de ambiente críticas
        required_env_vars = [
            'SECRET_KEY',
            'DATABASE_URL',
            'REDIS_URL',
            'EMAIL_HOST',
            'EMAIL_HOST_USER'
        ]
        
        for var in required_env_vars:
            if not os.getenv(var):
                issues.append(f"Variável {var} não configurada")
                
        # Verificar configurações de segurança
        if settings.DEBUG:
            issues.append("DEBUG=True em produção")
            
        if not settings.ALLOWED_HOSTS or settings.ALLOWED_HOSTS == ['*']:
            issues.append("ALLOWED_HOSTS não configurado adequadamente")
            
        if not hasattr(settings, 'SECURE_SSL_REDIRECT') or not settings.SECURE_SSL_REDIRECT:
            issues.append("SSL não configurado")
            
        if issues:
            return False, "FALHOU", "; ".join(issues)
        else:
            return True, "PASSOU", "Todas as configurações OK"
            
    def check_security_configuration(self) -> Tuple[bool, str, str]:
        """Verificar configurações de segurança"""
        issues = []
        
        # Verificar configurações de segurança do Django
        security_settings = [
            ('SECURE_BROWSER_XSS_FILTER', True),
            ('SECURE_CONTENT_TYPE_NOSNIFF', True),
            ('X_FRAME_OPTIONS', 'DENY'),
            ('SECURE_HSTS_SECONDS', 31536000),  # 1 ano
            ('SESSION_COOKIE_SECURE', True),
            ('CSRF_COOKIE_SECURE', True),
        ]
        
        for setting_name, expected_value in security_settings:
            if not hasattr(settings, setting_name):
                issues.append(f"{setting_name} não configurado")
            elif getattr(settings, setting_name) != expected_value:
                issues.append(f"{setting_name} com valor incorreto")
                
        # Verificar usuários padrão
        try:
            default_users = User.objects.filter(
                username__in=['admin', 'root', 'test', 'demo']
            )
            if default_users.exists():
                issues.append(f"{default_users.count()} usuários padrão encontrados")
        except Exception:
            pass
            
        if issues:
            return False, "FALHOU", "; ".join(issues)
        else:
            return True, "PASSOU", "Configurações de segurança OK"
            
    def check_performance_readiness(self) -> Tuple[bool, str, str]:
        """Verificar prontidão de performance"""
        issues = []
        
        # Verificar cache
        try:
            from django.core.cache import cache
            cache.set('test_key', 'test_value', 30)
            if cache.get('test_key') != 'test_value':
                issues.append("Cache não funcionando")
        except Exception as e:
            issues.append(f"Erro no cache: {str(e)}")
            
        # Verificar compressão de arquivos estáticos
        if not hasattr(settings, 'COMPRESS_ENABLED') or not settings.COMPRESS_ENABLED:
            issues.append("Compressão de arquivos estáticos não habilitada")
            
        # Verificar configuração de logging
        if not hasattr(settings, 'LOGGING'):
            issues.append("Logging não configurado")
            
        # Verificar se arquivos estáticos foram coletados
        static_root = getattr(settings, 'STATIC_ROOT', None)
        if static_root and not os.path.exists(static_root):
            issues.append("Arquivos estáticos não coletados")
            
        if issues:
            return False, "AVISO", "; ".join(issues)
        else:
            return True, "PASSOU", "Performance configurada adequadamente"
            
    def check_backup_strategy(self) -> Tuple[bool, str, str]:
        """Verificar estratégia de backup"""
        issues = []
        
        # Verificar se diretório de backup existe
        backup_dir = 'backups'
        if not os.path.exists(backup_dir):
            issues.append("Diretório de backup não existe")
            
        # Verificar script de backup
        backup_script = 'scripts/backup.sh'
        if not os.path.exists(backup_script):
            issues.append("Script de backup não encontrado")
        elif not os.access(backup_script, os.X_OK):
            issues.append("Script de backup não executável")
            
        # Verificar configuração de backup automático
        cron_backup = subprocess.run(
            ['crontab', '-l'], 
            capture_output=True, 
            text=True
        )
        if cron_backup.returncode == 0:
            if 'backup' not in cron_backup.stdout:
                issues.append("Backup automático não configurado no cron")
        else:
            issues.append("Não foi possível verificar cron")
            
        if issues:
            return False, "AVISO", "; ".join(issues)
        else:
            return True, "PASSOU", "Estratégia de backup configurada"
            
    def check_monitoring_setup(self) -> Tuple[bool, str, str]:
        """Verificar configuração de monitoramento"""
        issues = []
        
        # Verificar arquivos de configuração do monitoramento
        monitoring_files = [
            'monitoring/prometheus.yml',
            'monitoring/grafana/dashboards/sistema-rh-dashboard.json'
        ]
        
        for file_path in monitoring_files:
            if not os.path.exists(file_path):
                issues.append(f"Arquivo de monitoramento {file_path} não encontrado")
                
        # Verificar configuração de alertas
        alert_file = 'monitoring/alert_rules.yml'
        if not os.path.exists(alert_file):
            issues.append("Regras de alerta não configuradas")
            
        # Verificar logs
        log_dir = 'logs'
        if not os.path.exists(log_dir):
            issues.append("Diretório de logs não existe")
            
        if issues:
            return False, "AVISO", "; ".join(issues)
        else:
            return True, "PASSOU", "Monitoramento configurado"
            
    def check_ssl_certificates(self) -> Tuple[bool, str, str]:
        """Verificar certificados SSL"""
        issues = []
        
        # Verificar arquivos de certificado
        ssl_files = [
            'nginx/ssl/cert.pem',
            'nginx/ssl/key.pem'
        ]
        
        for ssl_file in ssl_files:
            if not os.path.exists(ssl_file):
                issues.append(f"Certificado SSL {ssl_file} não encontrado")
                
        # Verificar configuração do Nginx
        nginx_config = 'nginx/nginx.conf'
        if os.path.exists(nginx_config):
            with open(nginx_config, 'r') as f:
                content = f.read()
                if 'ssl_certificate' not in content:
                    issues.append("SSL não configurado no Nginx")
        else:
            issues.append("Configuração do Nginx não encontrada")
            
        if issues:
            return False, "AVISO", "; ".join(issues)
        else:
            return True, "PASSOU", "SSL configurado adequadamente"
            
    def check_data_integrity(self) -> Tuple[bool, str, str]:
        """Verificar integridade dos dados"""
        issues = []
        
        try:
            # Verificar se existem dados básicos
            user_count = User.objects.count()
            if user_count == 0:
                issues.append("Nenhum usuário cadastrado")
                
            # Verificar se existe pelo menos um usuário admin
            admin_users = User.objects.filter(is_superuser=True)
            if not admin_users.exists():
                issues.append("Nenhum usuário administrador")
                
            # Verificar integridade referencial básica
            employees_without_profile = Employee.objects.filter(user_profile__isnull=True)
            if employees_without_profile.exists():
                issues.append(f"{employees_without_profile.count()} funcionários sem perfil")
                
            # Verificar dados obrigatórios
            employees_without_cpf = Employee.objects.filter(cpf__isnull=True)
            if employees_without_cpf.exists():
                issues.append(f"{employees_without_cpf.count()} funcionários sem CPF")
                
        except Exception as e:
            issues.append(f"Erro ao verificar dados: {str(e)}")
            
        if issues:
            return False, "FALHOU", "; ".join(issues)
        else:
            return True, "PASSOU", f"{user_count} usuários, dados íntegros"
            
    def check_external_integrations(self) -> Tuple[bool, str, str]:
        """Verificar integrações externas"""
        issues = []
        
        # Verificar configuração de email
        try:
            from django.core.mail import send_mail
            # Não enviar email real, apenas verificar configuração
            if not settings.EMAIL_HOST:
                issues.append("Servidor de email não configurado")
        except Exception as e:
            issues.append(f"Erro na configuração de email: {str(e)}")
            
        # Verificar APIs externas (simulado)
        api_configs = [
            'ESOCIAL_API_URL',
            'BANKING_API_URL',
            'GOVERNMENT_API_URL'
        ]
        
        for api_config in api_configs:
            if not os.getenv(api_config):
                issues.append(f"API {api_config} não configurada")
                
        if issues:
            return False, "AVISO", "; ".join(issues)
        else:
            return True, "PASSOU", "Integrações configuradas"
            
    def check_documentation_completeness(self) -> Tuple[bool, str, str]:
        """Verificar completude da documentação"""
        issues = []
        
        # Verificar arquivos de documentação essenciais
        doc_files = [
            'README.md',
            'DEPLOY.md',
            'docs/PRODUCTION_SETUP.md',
            'docs/user-guide/README.md',
            'docs/api/README.md'
        ]
        
        for doc_file in doc_files:
            if not os.path.exists(doc_file):
                issues.append(f"Documentação {doc_file} não encontrada")
            else:
                # Verificar se arquivo não está vazio
                with open(doc_file, 'r', encoding='utf-8') as f:
                    content = f.read().strip()
                    if len(content) < 100:  # Muito pequeno
                        issues.append(f"Documentação {doc_file} incompleta")
                        
        if issues:
            return False, "AVISO", "; ".join(issues)
        else:
            return True, "PASSOU", f"{len(doc_files)} documentos verificados"
            
    def run_all_checks(self):
        """Executar todas as verificações"""
        print("🚀 Iniciando checklist de Go-Live do Sistema de Gestão de RH")
        print(f"Data/Hora: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
        print("=" * 80)
        
        # Lista de verificações
        checks_to_run = [
            ("Banco de Dados", self.check_database_readiness),
            ("Configuração do Ambiente", self.check_environment_configuration),
            ("Configuração de Segurança", self.check_security_configuration),
            ("Prontidão de Performance", self.check_performance_readiness),
            ("Estratégia de Backup", self.check_backup_strategy),
            ("Configuração de Monitoramento", self.check_monitoring_setup),
            ("Certificados SSL", self.check_ssl_certificates),
            ("Integridade dos Dados", self.check_data_integrity),
            ("Integrações Externas", self.check_external_integrations),
            ("Completude da Documentação", self.check_documentation_completeness)
        ]
        
        # Executar verificações
        for check_name, check_function in checks_to_run:
            try:
                passed, status, details = check_function()
                
                # Determinar ícone e cor
                if status == "PASSOU":
                    icon = "✅"
                    self.passed_checks += 1
                elif status == "AVISO":
                    icon = "⚠️"
                    self.warnings += 1
                else:  # FALHOU
                    icon = "❌"
                    self.failed_checks += 1
                    if status == "FALHOU":
                        self.critical_issues.append(f"{check_name}: {details}")
                
                print(f"{icon} {check_name:<30} {status:<8} {details}")
                
                # Armazenar resultado
                self.checks.append({
                    'name': check_name,
                    'passed': passed,
                    'status': status,
                    'details': details
                })
                
            except Exception as e:
                print(f"❌ {check_name:<30} ERRO    {str(e)}")
                self.failed_checks += 1
                self.critical_issues.append(f"{check_name}: Erro na verificação - {str(e)}")
                
        # Mostrar resumo
        self.show_summary()
        
        # Gerar relatório
        self.generate_report()
        
    def show_summary(self):
        """Mostrar resumo das verificações"""
        print("\n" + "=" * 80)
        print("RESUMO DO CHECKLIST DE GO-LIVE")
        print("=" * 80)
        
        total_checks = len(self.checks)
        print(f"Total de verificações: {total_checks}")
        print(f"✅ Passou: {self.passed_checks}")
        print(f"⚠️  Avisos: {self.warnings}")
        print(f"❌ Falhou: {self.failed_checks}")
        
        # Calcular score
        score = (self.passed_checks / total_checks) * 100 if total_checks > 0 else 0
        print(f"\n📊 Score de Prontidão: {score:.1f}%")
        
        # Determinar status geral
        if self.failed_checks == 0 and self.warnings <= 2:
            print("\n🎉 SISTEMA PRONTO PARA GO-LIVE!")
            print("   Todas as verificações críticas passaram.")
        elif self.failed_checks == 0:
            print(f"\n⚠️  SISTEMA QUASE PRONTO PARA GO-LIVE")
            print(f"   {self.warnings} avisos encontrados - revisar antes do go-live.")
        else:
            print(f"\n🚨 SISTEMA NÃO PRONTO PARA GO-LIVE")
            print(f"   {self.failed_checks} problemas críticos devem ser corrigidos.")
            
        # Mostrar problemas críticos
        if self.critical_issues:
            print(f"\n🔥 PROBLEMAS CRÍTICOS:")
            for issue in self.critical_issues:
                print(f"   • {issue}")
                
        # Gerar recomendações
        self.generate_recommendations()
        
        if self.recommendations:
            print(f"\n💡 RECOMENDAÇÕES:")
            for rec in self.recommendations:
                print(f"   • {rec}")
                
    def generate_recommendations(self):
        """Gerar recomendações baseadas nos resultados"""
        if self.failed_checks > 0:
            self.recommendations.append("Corrigir todos os problemas críticos antes do go-live")
            
        if self.warnings > 3:
            self.recommendations.append("Revisar e corrigir avisos para melhor estabilidade")
            
        # Recomendações específicas baseadas nos checks
        for check in self.checks:
            if not check['passed']:
                if 'SSL' in check['name']:
                    self.recommendations.append("Configurar certificados SSL para segurança")
                elif 'Backup' in check['name']:
                    self.recommendations.append("Implementar estratégia de backup antes do go-live")
                elif 'Monitoramento' in check['name']:
                    self.recommendations.append("Configurar monitoramento para acompanhar sistema em produção")
                    
        # Recomendações gerais
        self.recommendations.extend([
            "Realizar teste de carga antes do go-live",
            "Preparar plano de rollback em caso de problemas",
            "Treinar equipe de suporte para o novo sistema",
            "Agendar janela de manutenção para a migração"
        ])
        
    def generate_report(self):
        """Gerar relatório detalhado"""
        report = {
            'timestamp': datetime.now().isoformat(),
            'summary': {
                'total_checks': len(self.checks),
                'passed': self.passed_checks,
                'warnings': self.warnings,
                'failed': self.failed_checks,
                'score': (self.passed_checks / len(self.checks)) * 100 if self.checks else 0,
                'ready_for_golive': self.failed_checks == 0 and self.warnings <= 2
            },
            'checks': self.checks,
            'critical_issues': self.critical_issues,
            'recommendations': self.recommendations
        }
        
        # Salvar relatório JSON
        os.makedirs('reports', exist_ok=True)
        with open('reports/go_live_checklist_report.json', 'w') as f:
            json.dump(report, f, indent=2, default=str)
            
        # Gerar relatório HTML
        self._generate_html_report(report)
        
        print(f"\n📋 Relatório salvo em:")
        print(f"   - reports/go_live_checklist_report.json")
        print(f"   - reports/go_live_checklist_report.html")
        
        return report
        
    def _generate_html_report(self, report):
        """Gerar relatório HTML"""
        status_color = "#27ae60" if report['summary']['ready_for_golive'] else "#e74c3c"
        status_text = "PRONTO" if report['summary']['ready_for_golive'] else "NÃO PRONTO"
        
        html_content = f"""
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Checklist de Go-Live - Sistema RH</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        .header {{ background: {status_color}; color: white; padding: 20px; border-radius: 5px; }}
        .summary {{ display: flex; gap: 20px; margin: 20px 0; }}
        .metric {{ background: #ecf0f1; padding: 15px; border-radius: 5px; flex: 1; text-align: center; }}
        .passed {{ background: #d5f4e6; }}
        .warning {{ background: #ffeaa7; }}
        .failed {{ background: #fab1a0; }}
        .check {{ margin: 10px 0; padding: 15px; border-radius: 5px; border-left: 5px solid #ccc; }}
        .check.passed {{ border-left-color: #27ae60; background: #d5f4e6; }}
        .check.warning {{ border-left-color: #f39c12; background: #fef9f3; }}
        .check.failed {{ border-left-color: #e74c3c; background: #fdf2f2; }}
        .critical {{ background: #e74c3c; color: white; padding: 15px; border-radius: 5px; margin: 20px 0; }}
        .recommendations {{ background: #3498db; color: white; padding: 15px; border-radius: 5px; margin: 20px 0; }}
        .score {{ font-size: 48px; font-weight: bold; text-align: center; margin: 20px 0; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>Checklist de Go-Live - Sistema de Gestão de RH</h1>
        <p>{datetime.now().strftime('%d/%m/%Y %H:%M:%S')}</p>
        <h2>Status: {status_text} PARA GO-LIVE</h2>
    </div>
    
    <div class="score" style="color: {status_color};">
        {report['summary']['score']:.1f}%
    </div>
    
    <div class="summary">
        <div class="metric passed">
            <h3>{report['summary']['passed']}</h3>
            <p>Passou</p>
        </div>
        <div class="metric warning">
            <h3>{report['summary']['warnings']}</h3>
            <p>Avisos</p>
        </div>
        <div class="metric failed">
            <h3>{report['summary']['failed']}</h3>
            <p>Falhou</p>
        </div>
    </div>
    
    <h2>Verificações Realizadas</h2>
    """
        
        for check in report['checks']:
            status_class = 'passed' if check['status'] == 'PASSOU' else ('warning' if check['status'] == 'AVISO' else 'failed')
            icon = '✅' if check['status'] == 'PASSOU' else ('⚠️' if check['status'] == 'AVISO' else '❌')
            
            html_content += f"""
    <div class="check {status_class}">
        <h3>{icon} {check['name']} - {check['status']}</h3>
        <p>{check['details']}</p>
    </div>
    """
    
        if report['critical_issues']:
            html_content += '<div class="critical"><h2>🔥 Problemas Críticos</h2><ul>'
            for issue in report['critical_issues']:
                html_content += f'<li>{issue}</li>'
            html_content += '</ul></div>'
            
        if report['recommendations']:
            html_content += '<div class="recommendations"><h2>💡 Recomendações</h2><ul>'
            for rec in report['recommendations']:
                html_content += f'<li>{rec}</li>'
            html_content += '</ul></div>'
            
        html_content += """
</body>
</html>
"""
        
        with open('reports/go_live_checklist_report.html', 'w', encoding='utf-8') as f:
            f.write(html_content)


def main():
    """Função principal"""
    checker = GoLiveChecker()
    checker.run_all_checks()
    
    # Retornar código de saída baseado no resultado
    if checker.failed_checks > 0:
        return 1  # Falhas críticas
    elif checker.warnings > 3:
        return 2  # Muitos avisos
    else:
        return 0  # Pronto para go-live


if __name__ == '__main__':
    exit_code = main()
    sys.exit(exit_code)