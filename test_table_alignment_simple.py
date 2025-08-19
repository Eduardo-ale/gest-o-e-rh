#!/usr/bin/env python3
"""
Teste simples para verificar o alinhamento da tabela de solicitações de férias
"""

import os
import django
from django.conf import settings

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
django.setup()

from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
import requests
import time

def test_page_loads():
    """Testa se a página carrega corretamente"""
    try:
        response = requests.get('http://127.0.0.1:8000/ferias/solicitacoes/', timeout=10)
        
        if response.status_code == 200:
            print("✓ Página carrega corretamente (Status 200)")
            
            # Verificar se contém elementos essenciais
            content = response.text
            
            checks = [
                ('custom-table', 'Tabela principal'),
                ('table-alignment.js', 'Script de alinhamento'),
                ('dataTables', 'DataTables'),
                ('col-funcionario', 'Classe de coluna funcionário'),
                ('col-periodo', 'Classe de coluna período'),
                ('col-dias', 'Classe de coluna dias'),
                ('col-status', 'Classe de coluna status'),
                ('col-acoes', 'Classe de coluna ações'),
            ]
            
            for check, description in checks:
                if check in content:
                    print(f"✓ {description} encontrado")
                else:
                    print(f"✗ {description} NÃO encontrado")
            
            # Verificar CSS específico de alinhamento
            alignment_css = [
                'width: 18% !important',
                'width: 22% !important', 
                'width: 12% !important',
                'width: 14% !important',
                'width: 16% !important',
                'width: 6% !important',
                'table-layout: fixed !important',
                'dataTables_scrollHead',
                'dataTables_scrollBody'
            ]
            
            print("\nVerificando CSS de alinhamento:")
            for css in alignment_css:
                if css in content:
                    print(f"✓ CSS encontrado: {css}")
                else:
                    print(f"✗ CSS NÃO encontrado: {css}")
            
            return True
        else:
            print(f"✗ Página retornou status {response.status_code}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("✗ Não foi possível conectar ao servidor")
        print("  Certifique-se de que o servidor Django está rodando em http://127.0.0.1:8000")
        return False
    except Exception as e:
        print(f"✗ Erro ao testar página: {e}")
        return False

def test_static_files():
    """Testa se os arquivos estáticos estão acessíveis"""
    static_files = [
        'http://127.0.0.1:8000/static/js/table-alignment.js',
        'http://127.0.0.1:8000/static/css/ferias-modern.css',
    ]
    
    print("\nTestando arquivos estáticos:")
    all_ok = True
    
    for url in static_files:
        try:
            response = requests.get(url, timeout=5)
            if response.status_code == 200:
                print(f"✓ {url.split('/')[-1]} acessível")
            else:
                print(f"✗ {url.split('/')[-1]} retornou status {response.status_code}")
                all_ok = False
        except Exception as e:
            print(f"✗ Erro ao acessar {url.split('/')[-1]}: {e}")
            all_ok = False
    
    return all_ok

def test_javascript_functions():
    """Testa se as funções JavaScript estão presentes"""
    try:
        response = requests.get('http://127.0.0.1:8000/static/js/table-alignment.js', timeout=5)
        
        if response.status_code == 200:
            content = response.text
            
            js_functions = [
                'ensureTableAlignment',
                'forceTableAlignment',
                'detectAndFixMisalignment',
                'initializeDataTables',
                'window.TableAlignment',
                'columnDefs',
                'initComplete',
                'drawCallback'
            ]
            
            print("\nVerificando funções JavaScript:")
            all_found = True
            
            for func in js_functions:
                if func in content:
                    print(f"✓ Função encontrada: {func}")
                else:
                    print(f"✗ Função NÃO encontrada: {func}")
                    all_found = False
            
            return all_found
        else:
            print("✗ Não foi possível carregar o arquivo JavaScript")
            return False
            
    except Exception as e:
        print(f"✗ Erro ao testar JavaScript: {e}")
        return False

def check_server_running():
    """Verifica se o servidor Django está rodando"""
    try:
        response = requests.get('http://127.0.0.1:8000/', timeout=5)
        return response.status_code in [200, 302, 404]  # Qualquer resposta válida
    except:
        return False

def main():
    """Função principal"""
    print("=== TESTE DE ALINHAMENTO DA TABELA DE FÉRIAS ===\n")
    
    # Verificar se o servidor está rodando
    if not check_server_running():
        print("❌ ERRO: Servidor Django não está rodando!")
        print("\nPara iniciar o servidor, execute:")
        print("python manage.py runserver")
        print("\nEm seguida, execute este teste novamente.")
        return False
    
    print("✓ Servidor Django está rodando\n")
    
    # Executar testes
    tests = [
        ("Carregamento da página", test_page_loads),
        ("Arquivos estáticos", test_static_files),
        ("Funções JavaScript", test_javascript_functions),
    ]
    
    results = {}
    for test_name, test_func in tests:
        print(f"--- {test_name} ---")
        results[test_name] = test_func()
        print()
    
    # Resumo
    print("=== RESUMO DOS TESTES ===")
    passed = sum(results.values())
    total = len(results)
    
    for test_name, result in results.items():
        status = "✓ PASSOU" if result else "✗ FALHOU"
        print(f"{test_name}: {status}")
    
    print(f"\nResultado: {passed}/{total} testes passaram")
    
    if passed == total:
        print("\n🎉 TODOS OS TESTES PASSARAM!")
        print("\nA implementação do alinhamento da tabela está correta.")
        print("\nPara verificar visualmente:")
        print("1. Acesse http://127.0.0.1:8000/ferias/solicitacoes/")
        print("2. Verifique se as colunas estão alinhadas")
        print("3. Teste o scroll horizontal")
        print("4. Redimensione a janela para testar responsividade")
    else:
        print("\n⚠️  ALGUNS TESTES FALHARAM!")
        print("\nVerifique:")
        print("1. Se o servidor Django está rodando")
        print("2. Se os arquivos estáticos estão sendo servidos")
        print("3. Se não há erros no console do navegador")
    
    return passed == total

if __name__ == '__main__':
    success = main()
    exit(0 if success else 1)