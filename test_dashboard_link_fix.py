#!/usr/bin/env python3
"""
Teste para verificar se o link do dashboard foi corrigido
"""
import os
import sys
import django

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
django.setup()

def test_dashboard_link():
    """Teste para verificar se o link foi corrigido"""
    print("🔧 Verificando correção do link no dashboard...")
    
    try:
        # Ler o template do dashboard
        with open('templates/gestao_ferias/dashboard.html', 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Verificar se ainda contém o alerta de desenvolvimento
        if "alert('Funcionalidade em desenvolvimento')" in content:
            print("❌ Dashboard ainda contém alerta de 'Funcionalidade em desenvolvimento'")
            return False
        
        # Verificar se contém o link correto
        if "{% url 'gestao_ferias:periods' %}" in content:
            print("✅ Dashboard agora contém o link correto para períodos")
            
            # Verificar se o texto do botão está correto
            if 'Ver Períodos' in content:
                print("✅ Texto do botão está correto")
                return True
            else:
                print("❌ Texto do botão não encontrado")
                return False
        else:
            print("❌ Link correto não encontrado no dashboard")
            return False
            
    except Exception as e:
        print(f"❌ Erro ao verificar dashboard: {str(e)}")
        return False

def test_periods_template():
    """Verificar se o template de períodos está correto"""
    print("\n🔧 Verificando template de períodos...")
    
    try:
        with open('templates/gestao_ferias/periods.html', 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Verificar se não contém mais "Funcionalidade em desenvolvimento"
        if "Funcionalidade em desenvolvimento" in content:
            print("❌ Template de períodos ainda contém 'Funcionalidade em desenvolvimento'")
            return False
        
        # Verificar se contém elementos essenciais
        essential_elements = [
            'Períodos Aquisitivos',
            'table',
            'Funcionário',
            'Status',
            'Dias'
        ]
        
        for element in essential_elements:
            if element in content:
                print(f"✅ Elemento '{element}' encontrado")
            else:
                print(f"❌ Elemento '{element}' não encontrado")
                return False
        
        return True
        
    except Exception as e:
        print(f"❌ Erro ao verificar template: {str(e)}")
        return False

if __name__ == '__main__':
    print("🧪 Testando correção da funcionalidade de Períodos Aquisitivos...")
    
    dashboard_ok = test_dashboard_link()
    template_ok = test_periods_template()
    
    if dashboard_ok and template_ok:
        print("\n🎉 Correção realizada com sucesso!")
        print("💡 Agora você pode:")
        print("   1. Acessar http://127.0.0.1:8000/ferias/")
        print("   2. Clicar em 'Ver Períodos' no card 'Períodos Aquisitivos'")
        print("   3. A funcionalidade estará disponível!")
        sys.exit(0)
    else:
        print("\n❌ Ainda há problemas a serem corrigidos")
        sys.exit(1)