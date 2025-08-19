#!/usr/bin/env python
"""
Analisador e Corretor de Bugs - Sistema de Gestão de RH
Identifica problemas comuns e sugere correções
"""

import os
import sys
import json
import re
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any

# Adicionar o diretório raiz ao path
sys.path.append(str(Path(__file__).parent.parent))

import django
from django.conf import settings

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings_test')
django.setup()

from django.db import connection
from django.core.management import call_command


class BugAnalyzer:
    """Analisador de bugs e problemas do sistema"""
    
    def __init__(self):
        self.issues = []
        self.fixes_applied = []
        self.recommendations = []
        
    def analyze_database_issues(self):
        """Analisar problemas no banco de dados"""
        print("🔍 Analisando problemas no banco de dados...")
        
        with connection.cursor() as cursor:
            # Verificar índices faltantes
            cursor.execute("""
                SELECT schemaname, tablename, attname, n_distinct, correlation
                FROM pg_stats 
                WHERE schemaname = 'public' 
                AND n_distinct > 100
                AND correlation < 0.1
            """)
            
            missing_indexes = cursor.fetchall()
            if missing_indexes:
                self.issues.append({
                    'type': 'database',
                    'severity': 'medium',
                    'description': f'Possíveis índices faltantes em {len(missing_indexes)} colunas',
                    'details': missing_indexes,
                    'fix': 'create_missing_indexes'
                })
                
            # Verificar queries lentas
            cursor.execute("""
                SELECT query, mean_time, calls
                FROM pg_stat_statements 
                WHERE mean_time > 1000
                ORDER BY mean_time DESC
                LIMIT 10
            """)
            
            slow_queries = cursor.fetchall()
            if slow_queries:
                self.issues.append({
                    'type': 'performance',
                    'severity': 'high',
                    'description': f'{len(slow_queries)} queries lentas detectadas',
                    'details': slow_queries,
                    'fix': 'optimize_queries'
                })
                
    def analyze_code_issues(self):
        """Analisar problemas no código"""
        print("🔍 Analisando problemas no código...")
        
        # Verificar imports não utilizados
        unused_imports = self._find_unused_imports()
        if unused_imports:
            self.issues.append({
                'type': 'code_quality',
                'severity': 'low',
                'description': f'{len(unused_imports)} imports não utilizados',
                'details': unused_imports,
                'fix': 'remove_unused_imports'
            })
            
        # Verificar N+1 queries
        n_plus_one_issues = self._find_n_plus_one_queries()
        if n_plus_one_issues:
            self.issues.append({
                'type': 'performance',
                'severity': 'high',
                'description': f'{len(n_plus_one_issues)} possíveis N+1 queries',
                'details': n_plus_one_issues,
                'fix': 'fix_n_plus_one_queries'
            })
            
        # Verificar validações faltantes
        missing_validations = self._find_missing_validations()
        if missing_validations:
            self.issues.append({
                'type': 'security',
                'severity': 'high',
                'description': f'{len(missing_validations)} validações faltantes',
                'details': missing_validations,
                'fix': 'add_missing_validations'
            })
            
    def analyze_security_issues(self):
        """Analisar problemas de segurança"""
        print("🔍 Analisando problemas de segurança...")
        
        # Verificar senhas hardcoded
        hardcoded_secrets = self._find_hardcoded_secrets()
        if hardcoded_secrets:
            self.issues.append({
                'type': 'security',
                'severity': 'critical',
                'description': f'{len(hardcoded_secrets)} possíveis senhas hardcoded',
                'details': hardcoded_secrets,
                'fix': 'remove_hardcoded_secrets'
            })
            
        # Verificar SQL injection vulnerabilities
        sql_injection_risks = self._find_sql_injection_risks()
        if sql_injection_risks:
            self.issues.append({
                'type': 'security',
                'severity': 'critical',
                'description': f'{len(sql_injection_risks)} riscos de SQL injection',
                'details': sql_injection_risks,
                'fix': 'fix_sql_injection_risks'
            })
            
    def analyze_performance_issues(self):
        """Analisar problemas de performance"""
        print("🔍 Analisando problemas de performance...")
        
        # Verificar queries sem select_related/prefetch_related
        missing_optimizations = self._find_missing_query_optimizations()
        if missing_optimizations:
            self.issues.append({
                'type': 'performance',
                'severity': 'medium',
                'description': f'{len(missing_optimizations)} queries não otimizadas',
                'details': missing_optimizations,
                'fix': 'optimize_database_queries'
            })
            
        # Verificar cache faltante
        missing_cache = self._find_missing_cache()
        if missing_cache:
            self.issues.append({
                'type': 'performance',
                'severity': 'medium',
                'description': f'{len(missing_cache)} endpoints sem cache',
                'details': missing_cache,
                'fix': 'add_missing_cache'
            })
            
    def _find_unused_imports(self) -> List[Dict]:
        """Encontrar imports não utilizados"""
        unused_imports = []
        
        for root, dirs, files in os.walk('.'):
            # Pular diretórios desnecessários
            dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ['__pycache__', 'node_modules']]
            
            for file in files:
                if file.endswith('.py'):
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                            
                        # Encontrar imports
                        import_pattern = r'^(from\s+\S+\s+)?import\s+(.+)$'
                        imports = re.findall(import_pattern, content, re.MULTILINE)
                        
                        for import_line in imports:
                            imported_items = import_line[1].split(',')
                            for item in imported_items:
                                item = item.strip().split(' as ')[0]
                                if item not in content.replace(f'import {item}', ''):
                                    unused_imports.append({
                                        'file': file_path,
                                        'import': item,
                                        'line': import_line
                                    })
                                    
                    except Exception as e:
                        continue
                        
        return unused_imports
        
    def _find_n_plus_one_queries(self) -> List[Dict]:
        """Encontrar possíveis N+1 queries"""
        n_plus_one_issues = []
        
        # Padrões que indicam N+1 queries
        patterns = [
            r'\.objects\.get\(',
            r'\.objects\.filter\(',
            r'for\s+\w+\s+in\s+\w+\.objects\.',
            r'for\s+\w+\s+in\s+\w+\.\w+\.all\(\)'
        ]
        
        for root, dirs, files in os.walk('.'):
            dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ['__pycache__']]
            
            for file in files:
                if file.endswith('.py') and ('views.py' in file or 'serializers.py' in file):
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            lines = f.readlines()
                            
                        for i, line in enumerate(lines):
                            for pattern in patterns:
                                if re.search(pattern, line):
                                    # Verificar se não há select_related ou prefetch_related próximo
                                    context = ''.join(lines[max(0, i-3):i+3])
                                    if 'select_related' not in context and 'prefetch_related' not in context:
                                        n_plus_one_issues.append({
                                            'file': file_path,
                                            'line': i + 1,
                                            'code': line.strip(),
                                            'pattern': pattern
                                        })
                                        
                    except Exception:
                        continue
                        
        return n_plus_one_issues
        
    def _find_missing_validations(self) -> List[Dict]:
        """Encontrar validações faltantes"""
        missing_validations = []
        
        # Verificar models sem validações
        for root, dirs, files in os.walk('.'):
            dirs[:] = [d for d in dirs if not d.startswith('.')]
            
            for file in files:
                if file == 'models.py':
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                            
                        # Verificar campos sem validação
                        if 'EmailField' in content and 'validators' not in content:
                            missing_validations.append({
                                'file': file_path,
                                'issue': 'EmailField sem validação customizada',
                                'suggestion': 'Adicionar validador de email'
                            })
                            
                        if 'CharField' in content and 'max_length' not in content:
                            missing_validations.append({
                                'file': file_path,
                                'issue': 'CharField sem max_length',
                                'suggestion': 'Definir max_length para CharField'
                            })
                            
                    except Exception:
                        continue
                        
        return missing_validations
        
    def _find_hardcoded_secrets(self) -> List[Dict]:
        """Encontrar possíveis senhas hardcoded"""
        secrets = []
        
        # Padrões suspeitos
        patterns = [
            r'password\s*=\s*["\'][^"\']+["\']',
            r'secret\s*=\s*["\'][^"\']+["\']',
            r'api_key\s*=\s*["\'][^"\']+["\']',
            r'token\s*=\s*["\'][^"\']+["\']'
        ]
        
        for root, dirs, files in os.walk('.'):
            dirs[:] = [d for d in dirs if not d.startswith('.')]
            
            for file in files:
                if file.endswith('.py'):
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                            
                        for pattern in patterns:
                            matches = re.finditer(pattern, content, re.IGNORECASE)
                            for match in matches:
                                secrets.append({
                                    'file': file_path,
                                    'match': match.group(),
                                    'line': content[:match.start()].count('\n') + 1
                                })
                                
                    except Exception:
                        continue
                        
        return secrets
        
    def _find_sql_injection_risks(self) -> List[Dict]:
        """Encontrar riscos de SQL injection"""
        risks = []
        
        # Padrões perigosos
        patterns = [
            r'\.raw\(["\'][^"\']*%s[^"\']*["\']',
            r'\.extra\(.*%s',
            r'cursor\.execute\(["\'][^"\']*%s[^"\']*["\']'
        ]
        
        for root, dirs, files in os.walk('.'):
            dirs[:] = [d for d in dirs if not d.startswith('.')]
            
            for file in files:
                if file.endswith('.py'):
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                            
                        for pattern in patterns:
                            matches = re.finditer(pattern, content)
                            for match in matches:
                                risks.append({
                                    'file': file_path,
                                    'match': match.group(),
                                    'line': content[:match.start()].count('\n') + 1,
                                    'risk': 'Possível SQL injection'
                                })
                                
                    except Exception:
                        continue
                        
        return risks
        
    def _find_missing_query_optimizations(self) -> List[Dict]:
        """Encontrar queries que precisam de otimização"""
        missing_opts = []
        
        for root, dirs, files in os.walk('.'):
            dirs[:] = [d for d in dirs if not d.startswith('.')]
            
            for file in files:
                if file.endswith('.py') and ('views.py' in file or 'serializers.py' in file):
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            lines = f.readlines()
                            
                        for i, line in enumerate(lines):
                            # Verificar ForeignKey access sem select_related
                            if '.objects.all()' in line or '.objects.filter(' in line:
                                context = ''.join(lines[i:i+10])
                                if ('.' in context and 
                                    'select_related' not in context and 
                                    'prefetch_related' not in context):
                                    missing_opts.append({
                                        'file': file_path,
                                        'line': i + 1,
                                        'code': line.strip(),
                                        'suggestion': 'Adicionar select_related ou prefetch_related'
                                    })
                                    
                    except Exception:
                        continue
                        
        return missing_opts
        
    def _find_missing_cache(self) -> List[Dict]:
        """Encontrar endpoints que precisam de cache"""
        missing_cache = []
        
        for root, dirs, files in os.walk('.'):
            dirs[:] = [d for d in dirs if not d.startswith('.')]
            
            for file in files:
                if file == 'views.py':
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                            
                        # Verificar views sem cache
                        if 'def get(' in content and '@cache_page' not in content:
                            missing_cache.append({
                                'file': file_path,
                                'issue': 'View GET sem cache',
                                'suggestion': 'Adicionar @cache_page decorator'
                            })
                            
                    except Exception:
                        continue
                        
        return missing_cache
        
    def apply_fixes(self):
        """Aplicar correções automáticas"""
        print("🔧 Aplicando correções automáticas...")
        
        for issue in self.issues:
            fix_method = getattr(self, f"fix_{issue['fix']}", None)
            if fix_method and issue['severity'] in ['low', 'medium']:
                try:
                    fix_method(issue)
                    self.fixes_applied.append(issue)
                    print(f"✅ Corrigido: {issue['description']}")
                except Exception as e:
                    print(f"❌ Erro ao corrigir {issue['description']}: {e}")
                    
    def fix_remove_unused_imports(self, issue):
        """Remover imports não utilizados"""
        for detail in issue['details']:
            file_path = detail['file']
            import_item = detail['import']
            
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    
                # Remover linha do import
                new_lines = []
                for line in lines:
                    if f'import {import_item}' not in line:
                        new_lines.append(line)
                        
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.writelines(new_lines)
                    
            except Exception as e:
                print(f"Erro ao remover import de {file_path}: {e}")
                
    def fix_add_missing_validations(self, issue):
        """Adicionar validações faltantes"""
        for detail in issue['details']:
            file_path = detail['file']
            
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    
                # Adicionar imports necessários
                if 'from django.core.validators import' not in content:
                    content = 'from django.core.validators import EmailValidator, RegexValidator\n' + content
                    
                # Adicionar validações específicas
                if 'EmailField' in content and 'validators' not in content:
                    content = content.replace(
                        'EmailField(',
                        'EmailField(validators=[EmailValidator()],'
                    )
                    
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                    
            except Exception as e:
                print(f"Erro ao adicionar validações em {file_path}: {e}")
                
    def fix_optimize_database_queries(self, issue):
        """Otimizar queries do banco"""
        for detail in issue['details']:
            file_path = detail['file']
            
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    
                # Adicionar select_related onde apropriado
                content = re.sub(
                    r'\.objects\.filter\(',
                    '.objects.select_related().filter(',
                    content
                )
                
                content = re.sub(
                    r'\.objects\.all\(\)',
                    '.objects.select_related().all()',
                    content
                )
                
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                    
            except Exception as e:
                print(f"Erro ao otimizar queries em {file_path}: {e}")
                
    def generate_report(self):
        """Gerar relatório de bugs e correções"""
        report = {
            'timestamp': datetime.now().isoformat(),
            'total_issues': len(self.issues),
            'issues_by_severity': {
                'critical': len([i for i in self.issues if i['severity'] == 'critical']),
                'high': len([i for i in self.issues if i['severity'] == 'high']),
                'medium': len([i for i in self.issues if i['severity'] == 'medium']),
                'low': len([i for i in self.issues if i['severity'] == 'low'])
            },
            'issues': self.issues,
            'fixes_applied': len(self.fixes_applied),
            'recommendations': self.recommendations
        }
        
        # Salvar relatório
        os.makedirs('reports', exist_ok=True)
        with open('reports/bug_analysis_report.json', 'w') as f:
            json.dump(report, f, indent=2, default=str)
            
        # Gerar relatório HTML
        self._generate_html_report(report)
        
        return report
        
    def _generate_html_report(self, report):
        """Gerar relatório HTML de bugs"""
        html_content = f"""
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Relatório de Análise de Bugs - Sistema RH</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        .header {{ background: #e74c3c; color: white; padding: 20px; border-radius: 5px; }}
        .summary {{ display: flex; gap: 20px; margin: 20px 0; }}
        .metric {{ background: #ecf0f1; padding: 15px; border-radius: 5px; flex: 1; text-align: center; }}
        .critical {{ background: #e74c3c; color: white; }}
        .high {{ background: #e67e22; color: white; }}
        .medium {{ background: #f39c12; }}
        .low {{ background: #27ae60; color: white; }}
        .issue {{ margin: 15px 0; padding: 15px; border-radius: 5px; border-left: 5px solid #ccc; }}
        .issue.critical {{ border-left-color: #e74c3c; background: #fdf2f2; }}
        .issue.high {{ border-left-color: #e67e22; background: #fef9f3; }}
        .issue.medium {{ border-left-color: #f39c12; background: #fefbf3; }}
        .issue.low {{ border-left-color: #27ae60; background: #f2f9f2; }}
        .fixes {{ background: #2ecc71; color: white; padding: 15px; border-radius: 5px; margin: 20px 0; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>Relatório de Análise de Bugs</h1>
        <p>Sistema de Gestão de RH - {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}</p>
    </div>
    
    <div class="summary">
        <div class="metric critical">
            <h3>{report['issues_by_severity']['critical']}</h3>
            <p>Críticos</p>
        </div>
        <div class="metric high">
            <h3>{report['issues_by_severity']['high']}</h3>
            <p>Altos</p>
        </div>
        <div class="metric medium">
            <h3>{report['issues_by_severity']['medium']}</h3>
            <p>Médios</p>
        </div>
        <div class="metric low">
            <h3>{report['issues_by_severity']['low']}</h3>
            <p>Baixos</p>
        </div>
    </div>
    
    <div class="fixes">
        <h2>✅ {report['fixes_applied']} correções aplicadas automaticamente</h2>
    </div>
    
    <h2>Problemas Identificados</h2>
    """
        
        for issue in report['issues']:
            html_content += f"""
    <div class="issue {issue['severity']}">
        <h3>{issue['type'].replace('_', ' ').title()} - {issue['severity'].upper()}</h3>
        <p><strong>Descrição:</strong> {issue['description']}</p>
        <p><strong>Correção sugerida:</strong> {issue['fix'].replace('_', ' ').title()}</p>
    </div>
    """
    
        html_content += """
</body>
</html>
"""
        
        with open('reports/bug_analysis_report.html', 'w', encoding='utf-8') as f:
            f.write(html_content)
            
    def run_analysis(self):
        """Executar análise completa"""
        print("🚀 Iniciando análise de bugs do sistema...")
        
        self.analyze_database_issues()
        self.analyze_code_issues()
        self.analyze_security_issues()
        self.analyze_performance_issues()
        
        print(f"\n📊 Análise concluída: {len(self.issues)} problemas encontrados")
        
        # Aplicar correções automáticas
        self.apply_fixes()
        
        # Gerar relatório
        report = self.generate_report()
        
        print(f"\n📋 Relatório salvo em:")
        print(f"  - reports/bug_analysis_report.json")
        print(f"  - reports/bug_analysis_report.html")
        
        return report


def main():
    """Função principal"""
    analyzer = BugAnalyzer()
    report = analyzer.run_analysis()
    
    # Mostrar resumo
    critical_issues = report['issues_by_severity']['critical']
    high_issues = report['issues_by_severity']['high']
    
    if critical_issues > 0:
        print(f"\n🚨 {critical_issues} problemas CRÍTICOS encontrados!")
        print("   Estes devem ser corrigidos antes do go-live.")
        return 1
    elif high_issues > 0:
        print(f"\n⚠️  {high_issues} problemas de ALTA prioridade encontrados.")
        print("   Recomenda-se correção antes do go-live.")
        return 1
    else:
        print(f"\n✅ Nenhum problema crítico encontrado!")
        return 0


if __name__ == '__main__':
    exit_code = main()
    sys.exit(exit_code)