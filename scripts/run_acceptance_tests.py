#!/usr/bin/env python
"""
Script para executar testes de aceitação do Sistema de Gestão de RH
Gera relatório completo de conformidade e usabilidade
"""

import os
import sys
import subprocess
import json
import time
from datetime import datetime
from pathlib import Path

# Adicionar o diretório raiz ao path
sys.path.append(str(Path(__file__).parent.parent))

import django
from django.conf import settings
from django.test.utils import get_runner

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings_test')
django.setup()


class AcceptanceTestRunner:
    """Executor de testes de aceitação com relatórios detalhados"""
    
    def __init__(self):
        self.results = {
            'start_time': datetime.now(),
            'test_suites': {},
            'summary': {
                'total_tests': 0,
                'passed': 0,
                'failed': 0,
                'errors': 0,
                'skipped': 0
            },
            'performance_metrics': {},
            'compliance_issues': [],
            'usability_issues': [],
            'recommendations': []
        }
        
    def run_test_suite(self, suite_name, test_path):
        """Executar uma suíte de testes específica"""
        print(f"\n{'='*60}")
        print(f"Executando: {suite_name}")
        print(f"{'='*60}")
        
        start_time = time.time()
        
        try:
            # Executar testes com pytest
            cmd = [
                'python', '-m', 'pytest',
                test_path,
                '-v',
                '--tb=short'
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                cwd=Path(__file__).parent.parent
            )
            
            end_time = time.time()
            execution_time = end_time - start_time
            
            # Processar resultados
            suite_result = {
                'execution_time': execution_time,
                'return_code': result.returncode,
                'stdout': result.stdout,
                'stderr': result.stderr,
                'status': 'PASSED' if result.returncode == 0 else 'FAILED'
            }
            
            # Tentar carregar relatório JSON se disponível
            json_report_path = f'reports/acceptance_{suite_name.lower().replace(" ", "_")}.json'
            if os.path.exists(json_report_path):
                try:
                    with open(json_report_path, 'r') as f:
                        json_data = json.load(f)
                        suite_result['detailed_results'] = json_data
                        
                        # Atualizar estatísticas
                        if 'summary' in json_data:
                            summary = json_data['summary']
                            self.results['summary']['total_tests'] += summary.get('total', 0)
                            self.results['summary']['passed'] += summary.get('passed', 0)
                            self.results['summary']['failed'] += summary.get('failed', 0)
                            self.results['summary']['errors'] += summary.get('error', 0)
                            self.results['summary']['skipped'] += summary.get('skipped', 0)
                            
                except Exception as e:
                    print(f"Erro ao processar relatório JSON: {e}")
            
            self.results['test_suites'][suite_name] = suite_result
            
            # Mostrar resultado
            status_color = '\033[92m' if result.returncode == 0 else '\033[91m'
            print(f"{status_color}{suite_result['status']}\033[0m - {execution_time:.2f}s")
            
            if result.returncode != 0:
                print(f"STDERR: {result.stderr}")
                
        except Exception as e:
            print(f"Erro ao executar {suite_name}: {e}")
            self.results['test_suites'][suite_name] = {
                'status': 'ERROR',
                'error': str(e),
                'execution_time': 0
            }
            
    def analyze_results(self):
        """Analisar resultados e gerar recomendações"""
        print(f"\n{'='*60}")
        print("ANÁLISE DE RESULTADOS")
        print(f"{'='*60}")
        
        # Analisar conformidade legal
        legal_suite = self.results['test_suites'].get('Conformidade Legal', {})
        if legal_suite.get('status') == 'FAILED':
            self.results['compliance_issues'].append({
                'type': 'legal_compliance',
                'severity': 'HIGH',
                'description': 'Falhas detectadas nos testes de conformidade legal',
                'recommendation': 'Revisar cálculos trabalhistas e validações de dados'
            })
            
        # Analisar usabilidade
        usability_suite = self.results['test_suites'].get('Usabilidade', {})
        if usability_suite.get('status') == 'FAILED':
            self.results['usability_issues'].append({
                'type': 'usability',
                'severity': 'MEDIUM',
                'description': 'Problemas de usabilidade detectados',
                'recommendation': 'Melhorar interface e experiência do usuário'
            })
            
        # Analisar performance
        performance_suite = self.results['test_suites'].get('Performance', {})
        if performance_suite.get('execution_time', 0) > 300:  # 5 minutos
            self.results['performance_metrics']['slow_tests'] = True
            self.results['recommendations'].append({
                'type': 'performance',
                'description': 'Testes de performance demorados',
                'recommendation': 'Otimizar queries e implementar cache'
            })
            
        # Gerar recomendações gerais
        total_failed = self.results['summary']['failed'] + self.results['summary']['errors']
        if total_failed > 0:
            self.results['recommendations'].append({
                'type': 'quality',
                'description': f'{total_failed} testes falharam',
                'recommendation': 'Corrigir falhas antes do go-live'
            })
            
    def generate_report(self):
        """Gerar relatório final"""
        self.results['end_time'] = datetime.now()
        self.results['total_execution_time'] = (
            self.results['end_time'] - self.results['start_time']
        ).total_seconds()
        
        # Criar diretório de relatórios se não existir
        os.makedirs('reports', exist_ok=True)
        
        # Salvar relatório JSON
        with open('reports/acceptance_test_report.json', 'w') as f:
            json.dump(self.results, f, indent=2, default=str)
            
        # Gerar relatório HTML
        self.generate_html_report()
        
        # Mostrar resumo no console
        self.print_summary()
        
    def generate_html_report(self):
        """Gerar relatório HTML"""
        html_content = f"""
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Relatório de Testes de Aceitação - Sistema RH</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        .header {{ background: #2c3e50; color: white; padding: 20px; border-radius: 5px; }}
        .summary {{ display: flex; gap: 20px; margin: 20px 0; }}
        .metric {{ background: #ecf0f1; padding: 15px; border-radius: 5px; flex: 1; text-align: center; }}
        .passed {{ background: #d5f4e6; }}
        .failed {{ background: #ffeaa7; }}
        .error {{ background: #fab1a0; }}
        .suite {{ margin: 20px 0; padding: 15px; border: 1px solid #ddd; border-radius: 5px; }}
        .suite.passed {{ border-left: 5px solid #00b894; }}
        .suite.failed {{ border-left: 5px solid #e17055; }}
        .recommendations {{ background: #74b9ff; color: white; padding: 15px; border-radius: 5px; margin: 20px 0; }}
        .issue {{ background: #fdcb6e; padding: 10px; margin: 10px 0; border-radius: 5px; }}
        .issue.high {{ background: #e17055; color: white; }}
        .issue.medium {{ background: #fdcb6e; }}
        .issue.low {{ background: #81ecec; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>Relatório de Testes de Aceitação</h1>
        <p>Sistema de Gestão de RH - {self.results['start_time'].strftime('%d/%m/%Y %H:%M:%S')}</p>
    </div>
    
    <div class="summary">
        <div class="metric passed">
            <h3>{self.results['summary']['passed']}</h3>
            <p>Testes Aprovados</p>
        </div>
        <div class="metric failed">
            <h3>{self.results['summary']['failed']}</h3>
            <p>Testes Falharam</p>
        </div>
        <div class="metric error">
            <h3>{self.results['summary']['errors']}</h3>
            <p>Erros</p>
        </div>
        <div class="metric">
            <h3>{self.results['total_execution_time']:.1f}s</h3>
            <p>Tempo Total</p>
        </div>
    </div>
    
    <h2>Suítes de Teste</h2>
    """
        
        for suite_name, suite_data in self.results['test_suites'].items():
            status_class = 'passed' if suite_data['status'] == 'PASSED' else 'failed'
            html_content += f"""
    <div class="suite {status_class}">
        <h3>{suite_name}</h3>
        <p><strong>Status:</strong> {suite_data['status']}</p>
        <p><strong>Tempo:</strong> {suite_data.get('execution_time', 0):.2f}s</p>
        {f'<p><strong>Erro:</strong> {suite_data.get("error", "")}</p>' if suite_data.get('error') else ''}
    </div>
    """
    
        # Adicionar problemas de conformidade
        if self.results['compliance_issues']:
            html_content += "<h2>Problemas de Conformidade</h2>"
            for issue in self.results['compliance_issues']:
                html_content += f"""
    <div class="issue {issue['severity'].lower()}">
        <h4>{issue['type'].replace('_', ' ').title()}</h4>
        <p>{issue['description']}</p>
        <p><strong>Recomendação:</strong> {issue['recommendation']}</p>
    </div>
    """
    
        # Adicionar problemas de usabilidade
        if self.results['usability_issues']:
            html_content += "<h2>Problemas de Usabilidade</h2>"
            for issue in self.results['usability_issues']:
                html_content += f"""
    <div class="issue {issue['severity'].lower()}">
        <h4>{issue['type'].replace('_', ' ').title()}</h4>
        <p>{issue['description']}</p>
        <p><strong>Recomendação:</strong> {issue['recommendation']}</p>
    </div>
    """
    
        # Adicionar recomendações
        if self.results['recommendations']:
            html_content += """
    <div class="recommendations">
        <h2>Recomendações para Go-Live</h2>
        <ul>
    """
            for rec in self.results['recommendations']:
                html_content += f"<li><strong>{rec['type'].title()}:</strong> {rec['recommendation']}</li>"
            
            html_content += """
        </ul>
    </div>
    """
    
        html_content += """
</body>
</html>
"""
        
        with open('reports/acceptance_test_report.html', 'w', encoding='utf-8') as f:
            f.write(html_content)
            
    def print_summary(self):
        """Imprimir resumo no console"""
        print(f"\n{'='*60}")
        print("RESUMO DOS TESTES DE ACEITAÇÃO")
        print(f"{'='*60}")
        
        print(f"Total de testes: {self.results['summary']['total_tests']}")
        print(f"✅ Aprovados: {self.results['summary']['passed']}")
        print(f"❌ Falharam: {self.results['summary']['failed']}")
        print(f"🔥 Erros: {self.results['summary']['errors']}")
        print(f"⏭️  Pulados: {self.results['summary']['skipped']}")
        
        print(f"\nTempo total: {self.results['total_execution_time']:.1f}s")
        
        # Status geral
        total_issues = self.results['summary']['failed'] + self.results['summary']['errors']
        if total_issues == 0:
            print(f"\n🎉 SISTEMA PRONTO PARA GO-LIVE!")
        else:
            print(f"\n⚠️  {total_issues} problemas encontrados - REVISAR ANTES DO GO-LIVE")
            
        print(f"\nRelatórios salvos em:")
        print(f"  - reports/acceptance_test_report.json")
        print(f"  - reports/acceptance_test_report.html")
        
    def run_all_tests(self):
        """Executar todos os testes de aceitação"""
        print("Iniciando Testes de Aceitação do Sistema de Gestão de RH")
        print(f"Data/Hora: {self.results['start_time'].strftime('%d/%m/%Y %H:%M:%S')}")
        
        # Definir suítes de teste
        test_suites = [
            ("Aceitação do Usuário", "tests/acceptance/test_user_acceptance.py"),
            ("Conformidade Legal", "tests/acceptance/test_legal_compliance.py"),
            ("Usabilidade", "tests/acceptance/test_usability.py"),
            ("Performance", "tests/acceptance/test_performance_acceptance.py")
        ]
        
        # Executar cada suíte
        for suite_name, test_path in test_suites:
            if os.path.exists(test_path):
                self.run_test_suite(suite_name, test_path)
            else:
                print(f"⚠️  Arquivo de teste não encontrado: {test_path}")
                
        # Analisar resultados
        self.analyze_results()
        
        # Gerar relatório
        self.generate_report()


def main():
    """Função principal"""
    runner = AcceptanceTestRunner()
    runner.run_all_tests()
    
    # Retornar código de saída baseado nos resultados
    total_issues = runner.results['summary']['failed'] + runner.results['summary']['errors']
    return 0 if total_issues == 0 else 1


if __name__ == '__main__':
    exit_code = main()
    sys.exit(exit_code)