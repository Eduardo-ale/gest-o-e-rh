#!/usr/bin/env python
"""
Validação Simples do Sistema - Sistema de Gestão de RH
Verificações básicas de funcionamento
"""

import os
import sys
from pathlib import Path
from datetime import datetime

# Adicionar o diretório raiz ao path
sys.path.append(str(Path(__file__).parent.parent))

import django
from django.conf import settings

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings_test')
django.setup()

from django.db import connection
from django.contrib.auth.models import User
from authentication.models import UserProfile
from admissao.models import HiringProcess


def test_database_connection():
    """Testar conexão com banco de dados"""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            return True, f"Conexão OK - Resultado: {result[0]}"
    except Exception as e:
        return False, f"Erro de conexão: {str(e)}"


def test_models_basic_operations():
    """Testar operações básicas dos modelos"""
    try:
        # Testar User
        user_count = User.objects.count()
        
        # Testar UserProfile
        profile_count = UserProfile.objects.count()
        
        # Testar HiringProcess
        hiring_count = HiringProcess.objects.count()
        
        return True, f"Modelos OK - Users: {user_count}, Profiles: {profile_count}, Hiring: {hiring_count}"
    except Exception as e:
        return False, f"Erro nos modelos: {str(e)}"


def test_urls_configuration():
    """Testar configuração de URLs"""
    try:
        from django.urls import reverse
        from django.test import Client
        
        client = Client()
        
        # Testar algumas URLs básicas
        urls_to_test = [
            ('admin:index', 'Admin'),
            ('sistema_rh:dashboard', 'Dashboard'),
        ]
        
        results = []
        for url_name, description in urls_to_test:
            try:
                url = reverse(url_name)
                response = client.get(url)
                results.append(f"{description}: {response.status_code}")
            except Exception as e:
                results.append(f"{description}: Erro - {str(e)}")
                
        return True, f"URLs testadas - {'; '.join(results)}"
    except Exception as e:
        return False, f"Erro nas URLs: {str(e)}"


def test_static_files():
    """Testar arquivos estáticos"""
    try:
        static_dirs = ['static/css', 'static/js', 'templates']
        results = []
        
        for static_dir in static_dirs:
            if os.path.exists(static_dir):
                file_count = len([f for f in os.listdir(static_dir) if os.path.isfile(os.path.join(static_dir, f))])
                results.append(f"{static_dir}: {file_count} arquivos")
            else:
                results.append(f"{static_dir}: Não encontrado")
                
        return True, f"Arquivos estáticos - {'; '.join(results)}"
    except Exception as e:
        return False, f"Erro nos arquivos estáticos: {str(e)}"


def test_apps_configuration():
    """Testar configuração das apps"""
    try:
        installed_apps = settings.INSTALLED_APPS
        
        # Apps do sistema
        system_apps = [
            'authentication',
            'admissao', 
            'controle_ponto',
            'folha_pagamento',
            'gestao_ferias',
            'relatorios_gerenciais'
        ]
        
        missing_apps = []
        for app in system_apps:
            if app not in installed_apps:
                missing_apps.append(app)
                
        if missing_apps:
            return False, f"Apps faltando: {', '.join(missing_apps)}"
        else:
            return True, f"Todas as {len(system_apps)} apps configuradas"
            
    except Exception as e:
        return False, f"Erro na configuração das apps: {str(e)}"


def test_migrations():
    """Testar se migrações foram aplicadas"""
    try:
        from django.db.migrations.executor import MigrationExecutor
        
        executor = MigrationExecutor(connection)
        plan = executor.migration_plan(executor.loader.graph.leaf_nodes())
        
        if plan:
            return False, f"{len(plan)} migrações pendentes"
        else:
            return True, "Todas as migrações aplicadas"
            
    except Exception as e:
        return False, f"Erro ao verificar migrações: {str(e)}"


def run_validation():
    """Executar todas as validações"""
    print("🚀 Iniciando Validação Simples do Sistema de Gestão de RH")
    print(f"Data/Hora: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    print("=" * 70)
    
    # Lista de testes
    tests = [
        ("Conexão com Banco de Dados", test_database_connection),
        ("Operações Básicas dos Modelos", test_models_basic_operations),
        ("Configuração de URLs", test_urls_configuration),
        ("Arquivos Estáticos", test_static_files),
        ("Configuração das Apps", test_apps_configuration),
        ("Status das Migrações", test_migrations),
    ]
    
    passed = 0
    failed = 0
    
    # Executar testes
    for test_name, test_function in tests:
        try:
            success, message = test_function()
            
            if success:
                icon = "✅"
                passed += 1
            else:
                icon = "❌"
                failed += 1
                
            print(f"{icon} {test_name:<35} {message}")
            
        except Exception as e:
            print(f"❌ {test_name:<35} Erro na execução: {str(e)}")
            failed += 1
    
    # Mostrar resumo
    print("\n" + "=" * 70)
    print("RESUMO DA VALIDAÇÃO")
    print("=" * 70)
    
    total_tests = len(tests)
    print(f"Total de testes: {total_tests}")
    print(f"✅ Passou: {passed}")
    print(f"❌ Falhou: {failed}")
    
    success_rate = (passed / total_tests) * 100 if total_tests > 0 else 0
    print(f"\n📊 Taxa de Sucesso: {success_rate:.1f}%")
    
    if failed == 0:
        print("\n🎉 SISTEMA FUNCIONANDO CORRETAMENTE!")
        print("   Todas as validações básicas passaram.")
        return 0
    else:
        print(f"\n⚠️  {failed} PROBLEMAS ENCONTRADOS")
        print("   Revisar problemas antes de prosseguir.")
        return 1


def main():
    """Função principal"""
    return run_validation()


if __name__ == '__main__':
    exit_code = main()
    sys.exit(exit_code)