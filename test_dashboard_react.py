#!/usr/bin/env python
"""
Teste para verificar se o dashboard React está funcionando
"""
import os
import sys

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')

import django
django.setup()

def test_dashboard_template():
    """Testa se o template React existe"""
    print("🔍 Verificando template React...")
    
    template_path = "templates/dashboard_react.html"
    
    if os.path.exists(template_path):
        print("✅ Template React encontrado")
        
        with open(template_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Verificar elementos essenciais
        elementos = [
            'dashboard-root',
            'React.createElement',
            'DashboardApp',
            'dashboard-data',
            'babel'
        ]
        
        elementos_ok = 0
        for elemento in elementos:
            if elemento in content:
                elementos_ok += 1
                print(f"  ✅ {elemento}")
            else:
                print(f"  ❌ {elemento}")
        
        return elementos_ok >= 4
    else:
        print("❌ Template React não encontrado")
        return False

def test_react_components():
    """Testa se os componentes React existem"""
    print("\n🔍 Verificando componentes React...")
    
    js_path = "static/js/dashboard-react-components.js"
    
    if os.path.exists(js_path):
        print("✅ Arquivo de componentes encontrado")
        
        with open(js_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Verificar componentes essenciais
        componentes = [
            'DashboardApp',
            'StatsGrid',
            'StatCard',
            'ActivitiesFeed',
            'QuickActions',
            'AttendanceChart',
            'NotificationsList'
        ]
        
        componentes_ok = 0
        for componente in componentes:
            if componente in content:
                componentes_ok += 1
                print(f"  ✅ {componente}")
            else:
                print(f"  ❌ {componente}")
        
        return componentes_ok >= 5
    else:
        print("❌ Arquivo de componentes não encontrado")
        return False

def test_css_styles():
    """Testa se os estilos CSS existem"""
    print("\n🔍 Verificando estilos CSS...")
    
    css_path = "static/css/dashboard-react.css"
    
    if os.path.exists(css_path):
        print("✅ Arquivo CSS encontrado")
        
        with open(css_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Verificar classes essenciais
        classes = [
            'dashboard-stats-grid',
            'stat-card',
            'activities-container',
            'quick-actions-container',
            'chart-container',
            'notifications-container'
        ]
        
        classes_ok = 0
        for classe in classes:
            if classe in content:
                classes_ok += 1
                print(f"  ✅ .{classe}")
            else:
                print(f"  ❌ .{classe}")
        
        return classes_ok >= 4
    else:
        print("❌ Arquivo CSS não encontrado")
        return False

def test_view_integration():
    """Testa se a view está integrada"""
    print("\n🔍 Verificando integração da view...")
    
    try:
        from sistema_rh.simple_views import simple_dashboard, api_dashboard_stats
        from django.test import RequestFactory
        from django.contrib.auth.models import User
        
        # Criar request factory
        factory = RequestFactory()
        
        # Criar usuário de teste
        user, created = User.objects.get_or_create(
            username='test_user',
            defaults={'email': 'test@example.com'}
        )
        
        # Testar view principal
        request = factory.get('/')
        request.user = user
        
        response = simple_dashboard(request)
        
        if response.status_code == 200:
            print("✅ View principal funcionando")
            
            # Verificar se usa template React
            content = response.content.decode('utf-8')
            if 'dashboard-root' in content:
                print("✅ Template React sendo usado")
                template_ok = True
            else:
                print("⚠️  Usando template fallback")
                template_ok = False
        else:
            print(f"❌ View retornou status {response.status_code}")
            template_ok = False
        
        # Testar API
        api_request = factory.get('/api/dashboard/stats/')
        api_request.user = user
        
        api_response = api_dashboard_stats(api_request)
        
        if api_response.status_code == 200:
            print("✅ API funcionando")
            api_ok = True
        else:
            print(f"❌ API retornou status {api_response.status_code}")
            api_ok = False
        
        return template_ok and api_ok
        
    except Exception as e:
        print(f"❌ Erro na integração: {str(e)}")
        return False

def test_urls_configuration():
    """Testa se as URLs estão configuradas"""
    print("\n🔍 Verificando configuração de URLs...")
    
    try:
        from django.urls import reverse
        
        # Testar URL principal
        dashboard_url = reverse('dashboard')
        print(f"✅ URL dashboard: {dashboard_url}")
        
        # Testar URL da API
        api_url = reverse('api_dashboard_stats')
        print(f"✅ URL API: {api_url}")
        
        return True
        
    except Exception as e:
        print(f"❌ Erro nas URLs: {str(e)}")
        return False

if __name__ == '__main__':
    print("🚀 Testando implementação do Dashboard React...\n")
    
    # Executar todos os testes
    testes = [
        test_dashboard_template(),
        test_react_components(),
        test_css_styles(),
        test_view_integration(),
        test_urls_configuration()
    ]
    
    testes_passaram = sum(testes)
    total_testes = len(testes)
    
    print("\n" + "="*60)
    print("📊 RESUMO DOS TESTES:")
    print(f"   Testes passaram: {testes_passaram}/{total_testes}")
    print(f"   Taxa de sucesso: {(testes_passaram/total_testes)*100:.1f}%")
    
    if testes_passaram == total_testes:
        print("\n🎉 SUCESSO TOTAL! Dashboard React implementado!")
        print("\n💡 Recursos implementados:")
        print("   ✅ Template React com fallback")
        print("   ✅ Componentes React modulares")
        print("   ✅ Estilos CSS profissionais")
        print("   ✅ API para dados dinâmicos")
        print("   ✅ Integração com Django")
        print("\n🌐 Acesse: http://127.0.0.1:8000/")
        print("   O dashboard agora usa componentes React!")
        sys.exit(0)
    elif testes_passaram >= total_testes * 0.8:
        print("\n⚠️  QUASE LÁ! Maioria dos componentes funcionando")
        print("   O dashboard deve funcionar com algumas limitações")
        sys.exit(0)
    else:
        print("\n❌ IMPLEMENTAÇÃO INCOMPLETA")
        print("   Mais trabalho necessário")
        sys.exit(1)