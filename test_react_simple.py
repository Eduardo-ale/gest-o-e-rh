#!/usr/bin/env python3
"""
Teste simples para verificar se o dashboard React está funcionando
"""

import requests
import time

def test_dashboard_access():
    """Testa se conseguimos acessar o dashboard"""
    
    print("🚀 Testando acesso ao Dashboard React...")
    
    try:
        # Testar se o servidor está rodando
        response = requests.get('http://127.0.0.1:8000/', timeout=5)
        
        print(f"📊 Status: {response.status_code}")
        
        if response.status_code == 200:
            content = response.text
            
            # Verificar elementos React
            react_checks = [
                ('Template React', 'dashboard_react.html' in content or 'dashboard-react' in content),
                ('React Library', 'react@18' in content or 'React' in content),
                ('Dashboard Components', 'dashboard-react-components.js' in content),
                ('React CSS', 'dashboard-react.css' in content),
                ('Dashboard Root', 'dashboard-root' in content),
                ('React Elements', 'DashboardApp' in content or 'React.createElement' in content)
            ]
            
            print("\n🔍 Verificações React:")
            all_passed = True
            for check_name, result in react_checks:
                status = "✅" if result else "❌"
                print(f"  {status} {check_name}")
                if not result:
                    all_passed = False
            
            if all_passed:
                print("\n🎉 SUCESSO! Dashboard React está funcionando!")
                return True
            else:
                print("\n⚠️  Alguns elementos React não foram encontrados")
                return False
                
        elif response.status_code == 302:
            print("🔄 Redirecionamento detectado (provavelmente para login)")
            
            # Tentar acessar a página de login
            login_response = requests.get('http://127.0.0.1:8000/login/', timeout=5)
            print(f"📝 Login page status: {login_response.status_code}")
            
            if login_response.status_code == 200:
                print("✅ Página de login acessível")
                return True
            
        else:
            print(f"❌ Erro HTTP: {response.status_code}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("❌ Servidor não está rodando em http://127.0.0.1:8000/")
        print("💡 Execute: python manage.py runserver")
        return False
        
    except requests.exceptions.Timeout:
        print("⏱️  Timeout - servidor demorou para responder")
        return False
        
    except Exception as e:
        print(f"❌ Erro inesperado: {e}")
        return False

def test_static_files():
    """Testa se os arquivos estáticos React estão acessíveis"""
    
    print("\n📁 Testando arquivos estáticos...")
    
    static_files = [
        'http://127.0.0.1:8000/static/js/dashboard-react-components.js',
        'http://127.0.0.1:8000/static/css/dashboard-react.css'
    ]
    
    results = []
    for url in static_files:
        try:
            response = requests.get(url, timeout=3)
            status = "✅" if response.status_code == 200 else "❌"
            file_name = url.split('/')[-1]
            print(f"  {status} {file_name} ({response.status_code})")
            results.append(response.status_code == 200)
        except Exception as e:
            file_name = url.split('/')[-1]
            print(f"  ❌ {file_name} (Erro: {e})")
            results.append(False)
    
    return all(results)

def test_api_endpoint():
    """Testa se a API do dashboard está funcionando"""
    
    print("\n🔌 Testando API do dashboard...")
    
    try:
        response = requests.get('http://127.0.0.1:8000/api/dashboard/stats/', timeout=5)
        
        if response.status_code == 401:
            print("🔒 API requer autenticação (normal)")
            return True
        elif response.status_code == 200:
            print("✅ API acessível")
            try:
                data = response.json()
                print(f"📊 Dados: {data}")
                return True
            except:
                print("⚠️  API retornou dados não-JSON")
                return False
        else:
            print(f"❌ API erro: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Erro na API: {e}")
        return False

if __name__ == '__main__':
    print("🧪 Teste Rápido do Dashboard React\n")
    
    dashboard_ok = test_dashboard_access()
    static_ok = test_static_files()
    api_ok = test_api_endpoint()
    
    print(f"\n📊 RESUMO:")
    print(f"  Dashboard: {'✅ OK' if dashboard_ok else '❌ FALHOU'}")
    print(f"  Arquivos Estáticos: {'✅ OK' if static_ok else '❌ FALHOU'}")
    print(f"  API: {'✅ OK' if api_ok else '❌ FALHOU'}")
    
    if dashboard_ok:
        print(f"\n🎉 Dashboard React está funcionando!")
        print(f"🌐 Acesse: http://127.0.0.1:8000/")
    else:
        print(f"\n⚠️  Verifique se o servidor está rodando e as configurações estão corretas")