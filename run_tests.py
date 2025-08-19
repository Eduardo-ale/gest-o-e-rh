#!/usr/bin/env python
"""
Script para executar suite completa de testes
"""
import os
import sys
import subprocess
import argparse
from datetime import datetime


def run_command(command, description):
    """Executa comando e exibe resultado"""
    print(f"\n{'='*60}")
    print(f"🔄 {description}")
    print(f"{'='*60}")
    
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} - SUCESSO")
        if result.stdout:
            print(result.stdout)
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} - FALHOU")
        if e.stdout:
            print("STDOUT:", e.stdout)
        if e.stderr:
            print("STDERR:", e.stderr)
        return False


def create_reports_directory():
    """Cria diretório para relatórios"""
    reports_dir = "reports"
    if not os.path.exists(reports_dir):
        os.makedirs(reports_dir)
    return reports_dir


def run_unit_tests():
    """Executa testes unitários"""
    return run_command(
        "pytest tests/unit/ -v --tb=short --cov=. --cov-report=html:reports/coverage_unit",
        "Executando Testes Unitários"
    )


def run_integration_tests():
    """Executa testes de integração"""
    return run_command(
        "pytest tests/integration/ -v --tb=short",
        "Executando Testes de Integração"
    )


def run_e2e_tests():
    """Executa testes end-to-end"""
    return run_command(
        "pytest tests/e2e/ -v --tb=short -s",
        "Executando Testes End-to-End"
    )


def run_performance_tests():
    """Executa testes de performance"""
    return run_command(
        "pytest tests/performance/ -v --tb=short --benchmark-only --benchmark-html=reports/benchmark_report.html",
        "Executando Testes de Performance"
    )


def run_all_tests():
    """Executa todos os testes"""
    return run_command(
        "pytest -v --tb=short --cov=. --cov-report=html:reports/coverage_complete --cov-report=xml:reports/coverage.xml --html=reports/complete_test_report.html --self-contained-html",
        "Executando Suite Completa de Testes"
    )


def run_specific_module_tests(module):
    """Executa testes de um módulo específico"""
    return run_command(
        f"pytest {module}/ -v --tb=short --cov={module} --cov-report=html:reports/coverage_{module.replace('/', '_')}",
        f"Executando Testes do Módulo {module}"
    )


def run_tests_with_markers(markers):
    """Executa testes com markers específicos"""
    marker_str = " or ".join(markers)
    return run_command(
        f"pytest -m \"{marker_str}\" -v --tb=short",
        f"Executando Testes com Markers: {', '.join(markers)}"
    )


def check_coverage_threshold():
    """Verifica se cobertura atende ao mínimo"""
    return run_command(
        "pytest --cov=. --cov-fail-under=85 --cov-report=term-missing",
        "Verificando Cobertura Mínima (85%)"
    )


def run_linting():
    """Executa verificações de qualidade de código"""
    commands = [
        ("flake8 . --max-line-length=100 --exclude=migrations,venv", "Verificação Flake8"),
        ("black --check .", "Verificação Black (formatação)"),
        ("isort --check-only .", "Verificação isort (imports)"),
    ]
    
    results = []
    for command, description in commands:
        try:
            subprocess.run(command, shell=True, check=True, capture_output=True)
            print(f"✅ {description} - PASSOU")
            results.append(True)
        except subprocess.CalledProcessError:
            print(f"❌ {description} - FALHOU")
            results.append(False)
    
    return all(results)


def generate_test_summary():
    """Gera resumo dos testes"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    summary = f"""
# Relatório de Execução de Testes
**Data/Hora:** {timestamp}

## Estrutura de Testes

### Testes Unitários
- **Localização:** `tests/unit/`
- **Objetivo:** Testar componentes isoladamente
- **Cobertura:** Serviços, calculadores, validadores

### Testes de Integração  
- **Localização:** `tests/integration/`
- **Objetivo:** Testar interação entre componentes
- **Cobertura:** APIs, operações de banco, fluxos de dados

### Testes End-to-End
- **Localização:** `tests/e2e/`
- **Objetivo:** Testar fluxos completos do usuário
- **Cobertura:** Jornadas de usuário, interface web

### Testes de Performance
- **Localização:** `tests/performance/`
- **Objetivo:** Verificar performance e escalabilidade
- **Cobertura:** APIs, cálculos, operações em massa

## Factories de Teste
- **UserFactory:** Usuários e perfis
- **EmployeeFactory:** Funcionários
- **PayrollFactory:** Folha de pagamento
- **TimeFactory:** Controle de ponto
- **VacationFactory:** Gestão de férias
- **HiringFactory:** Processo de admissão

## Comandos Úteis

### Executar por tipo
```bash
pytest tests/unit/          # Apenas testes unitários
pytest tests/integration/   # Apenas testes de integração
pytest tests/e2e/          # Apenas testes E2E
pytest tests/performance/  # Apenas testes de performance
```

### Executar por marker
```bash
pytest -m unit              # Testes unitários
pytest -m integration      # Testes de integração
pytest -m e2e              # Testes end-to-end
pytest -m performance      # Testes de performance
pytest -m slow             # Testes lentos
```

### Executar com cobertura
```bash
pytest --cov=. --cov-report=html
```

### Executar testes específicos
```bash
pytest tests/unit/test_payroll_service.py::TestPayrollService::test_calculate_payroll
```

## Relatórios Gerados
- **Cobertura HTML:** `reports/coverage_complete/index.html`
- **Relatório de Testes:** `reports/complete_test_report.html`
- **Benchmark Performance:** `reports/benchmark_report.html`
- **Cobertura XML:** `reports/coverage.xml` (para CI/CD)
"""
    
    with open("reports/test_summary.md", "w", encoding="utf-8") as f:
        f.write(summary)
    
    print("📊 Resumo dos testes gerado em: reports/test_summary.md")


def main():
    """Função principal"""
    parser = argparse.ArgumentParser(description="Executar suite de testes do Sistema RH")
    parser.add_argument("--type", choices=["unit", "integration", "e2e", "performance", "all"], 
                       default="all", help="Tipo de teste a executar")
    parser.add_argument("--module", help="Módulo específico para testar")
    parser.add_argument("--markers", nargs="+", help="Markers específicos para executar")
    parser.add_argument("--coverage", action="store_true", help="Verificar cobertura mínima")
    parser.add_argument("--lint", action="store_true", help="Executar verificações de qualidade")
    parser.add_argument("--summary", action="store_true", help="Gerar apenas resumo")
    
    args = parser.parse_args()
    
    # Cria diretório de relatórios
    create_reports_directory()
    
    print("🚀 Iniciando Execução da Suite de Testes")
    print(f"⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    success = True
    
    if args.summary:
        generate_test_summary()
        return
    
    if args.lint:
        print("\n🔍 Executando Verificações de Qualidade...")
        if not run_linting():
            success = False
    
    if args.module:
        success = run_specific_module_tests(args.module)
    elif args.markers:
        success = run_tests_with_markers(args.markers)
    elif args.type == "unit":
        success = run_unit_tests()
    elif args.type == "integration":
        success = run_integration_tests()
    elif args.type == "e2e":
        success = run_e2e_tests()
    elif args.type == "performance":
        success = run_performance_tests()
    elif args.type == "all":
        success = run_all_tests()
    
    if args.coverage:
        print("\n📊 Verificando Cobertura...")
        if not check_coverage_threshold():
            success = False
    
    # Gera resumo
    generate_test_summary()
    
    # Resultado final
    print(f"\n{'='*60}")
    if success:
        print("🎉 TODOS OS TESTES PASSARAM!")
        print("📊 Relatórios disponíveis em: ./reports/")
    else:
        print("❌ ALGUNS TESTES FALHARAM!")
        print("🔍 Verifique os logs acima para detalhes")
        sys.exit(1)
    print(f"{'='*60}")


if __name__ == "__main__":
    main()