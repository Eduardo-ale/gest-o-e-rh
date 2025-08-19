#!/usr/bin/env python3
"""
Teste para verificar se o dashboard React está funcionando corretamente
"""

import os
import sys
import django
from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
django.setup()

def test_react_dashboard():
    """Testa se o dashboard React está carregando corretamente"""
    
    print("🧪 Testando Dashboard React...")
    
    # Criar cliente de teste
    client = Client()
    
    # Criar usuário de teste
    user = User.objects.create_user(
        username='admin',
        password='admin123',
        email='admin@test.com',
        first_name='Administrador'
    )
    
    # Fazer login
    login_success = client.login(username='admin', password='admin123')
    print(f"✅ Login realizado: {login_success}")
    
    # Testar acesso ao dashboard
    response = client.get('/')
    print(f"📊 Status do dashboard: {response.status_code}")
    
    if response.status_code == 200:
        content = response.content.decode('utf-8')
        
        # Verificar se está usando o template React
        react_checks = [
            'dashboard_react.html' in str(response.template_name) if hasattr(response, 'template_name') else False,
            'dashboard-react-components.js' in content,
            'dashboard-react.css' in content,
            'React.createElement' in content or 'DashboardApp' in content,
            'id="dashboard-root"' in content,
            'react@18' in content
        ]
        
        print("\n🔍 Verificações React:")
        checks = [
            "Template React usado",
            "JavaScript React carregado", 
            "CSS React carregado",
            "Componentes React presentes",
            "Container React presente",
            "React 18 carregado"
        ]
        
        for i, (check, result) in enumerate(zip(checks, react_checks)):
            status = "✅" if result else "❌"
            print(f"  {status} {check}")
        
        # Verificar dados do contexto
        if hasattr(response, 'context') and response.context:
            context = response.context
            print(f"\n📋 Dados do contexto:")
            print(f"  ✅ Stats: {context.get('stats', {})}")
            print(f"  ✅ User: {context.get('user')}")
            
        # Verificar se tem elementos React específicos
        react_elements = [
            'dashboard-root',
            'dashboard-data',
            'DashboardApp',
            'ErrorBoundary'
        ]
        
        print(f"\n🎯 Elementos React encontrados:")
        for element in react_elements:
            found = element in content
            status = "✅" if found else "❌"
            print(f"  {status} {element}")
        
        # Verificar se não está usando fallback
        using_fallback = 'dashboard-fallback' in content and 'style="display: none;"' not in content
        if using_fallback:
            print("⚠️  AVISO: Usando fallback HTML em vez de React")
        else:
            print("✅ React configurado corretamente")
            
        return all(react_checks[:4])  # Pelo menos os 4 primeiros devem passar
    
    else:
        print(f"❌ Erro ao acessar dashboard: {response.status_code}")
        return False

def test_api_endpoint():
    """Testa se a API do dashboard está funcionando"""
    
    print("\n🔌 Testando API do Dashboard...")
    
    client = Client()
    
    # Criar e fazer login do usuário
    user = User.objects.create_user(username='api_test', password='test123')
    client.login(username='api_test', password='test123')
    
    # Testar endpoint da API
    response = client.get('/api/dashboard/stats/')
    print(f"📡 Status da API: {response.status_code}")
    
    if response.status_code == 200:
        try:
            data = response.json()
            print(f"✅ Dados da API: {data}")
            
            # Verificar estrutura dos dados
            required_keys = ['stats', 'timestamp']
            has_required = all(key in data for key in required_keys)
            
            if has_required:
                print("✅ API retornando dados corretos")
                return True
            else:
                print("❌ API com estrutura incorreta")
                return False
                
        except Exception as e:
            print(f"❌ Erro ao processar JSON da API: {e}")
            return False
    else:
        print(f"❌ API não acessível: {response.status_code}")
        return False

def test_static_files():
    """Testa se os arquivos estáticos React estão acessíveis"""
    
    print("\n📁 Testando Arquivos Estáticos...")
    
    client = Client()
    
    static_files = [
        '/static/js/dashboard-react-components.js',
        '/static/css/dashboard-react.css'
    ]
    
    results = []
    for file_path in static_files:
        try:
            response = client.get(file_path)
            status = "✅" if response.status_code == 200 else "❌"
            print(f"  {status} {file_path} ({response.status_code})")
            results.append(response.status_code == 200)
        except Exception as e:
            print(f"  ❌ {file_path} (Erro: {e})")
            results.append(False)
    
    return all(results)

if __name__ == '__main__':
    print("🚀 Iniciando testes do Dashboard React...\n")
    
    try:
        # Executar testes
        dashboard_ok = test_react_dashboard()
        api_ok = test_api_endpoint() 
        static_ok = test_static_files()
        
        print(f"\n📊 RESUMO DOS TESTES:")
        print(f"  Dashboard React: {'✅ OK' if dashboard_ok else '❌ FALHOU'}")
        print(f"  API Dashboard: {'✅ OK' if api_ok else '❌ FALHOU'}")
        print(f"  Arquivos Estáticos: {'✅ OK' if static_ok else '❌ FALHOU'}")
        
        if all([dashboard_ok, api_ok, static_ok]):
            print(f"\n🎉 SUCESSO! Dashboard React está funcionando corretamente!")
            print(f"🌐 Acesse: http://127.0.0.1:8000/")
        else:
            print(f"\n⚠️  Alguns testes falharam. Verifique os logs acima.")
            
    except Exception as e:
        print(f"❌ Erro durante os testes: {e}")
        import traceback
        traceback.print_exc()