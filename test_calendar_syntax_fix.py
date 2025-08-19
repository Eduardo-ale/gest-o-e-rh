#!/usr/bin/env python3
"""
Teste para verificar se o erro de sintaxe do template foi corrigido
"""

import os
import sys
import django
from django.test import TestCase, Client
from django.contrib.auth.models import User

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')

try:
    django.setup()
except Exception as e:
    print(f"Erro ao configurar Django: {e}")
    sys.exit(1)

def test_calendar_page_syntax():
    """Testar se a página do calendário carrega sem erros de sintaxe"""
    print("🔧 Testando correção do erro de sintaxe do template...")
    print("=" * 60)
    
    try:
        # Criar cliente de teste
        client = Client()
        
        # Tentar acessar a página
        print("📡 Fazendo requisição para /ferias/calendario/...")
        response = client.get('/ferias/calendario/')
        
        print(f"📊 Status da resposta: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ Página carregou com sucesso!")
            print("✅ Erro de sintaxe do template foi corrigido!")
            
            # Verificar se o conteúdo básico está presente
            content = response.content.decode('utf-8')
            
            if 'Calendário de Férias' in content:
                print("✅ Título da página encontrado")
            
            if 'calendar-hero' in content:
                print("✅ Seção hero encontrada")
            
            if 'controls-panel' in content:
                print("✅ Painel de controles encontrado")
                
            return True
            
        elif response.status_code == 500:
            print("❌ Erro 500 - Ainda há problemas no template")
            return False
            
        else:
            print(f"⚠️  Status inesperado: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Erro durante o teste: {str(e)}")
        return False

def test_template_syntax_directly():
    """Testar a sintaxe do template diretamente"""
    print("\n🔍 Verificando sintaxe do template diretamente...")
    
    try:
        from django.template import Template, Context
        from django.template.loader import get_template
        
        # Tentar carregar o template
        template = get_template('gestao_ferias/calendar.html')
        print("✅ Template carregado sem erros de sintaxe")
        
        # Tentar renderizar com contexto mínimo
        context = Context({
            'departments': ['TI', 'RH', 'Financeiro'],
            'current_department': 'TI',
            'view_type': 'month',
            'year': 2024,
            'month': 12,
            'month_name': 'Dezembro',
            'calendar': [],
            'vacation_requests': [],
            'stats': {
                'total_vacations': 0,
                'current_vacations': 0,
                'upcoming_vacations': 0,
                'employees_on_vacation': 0
            }
        })
        
        rendered = template.render(context)
        print("✅ Template renderizado com sucesso")
        
        return True
        
    except Exception as e:
        print(f"❌ Erro na sintaxe do template: {str(e)}")
        return False

def main():
    """Executar todos os testes"""
    print("🧪 Teste de Correção do Erro de Sintaxe")
    print("=" * 60)
    
    # Teste de sintaxe direta
    syntax_ok = test_template_syntax_directly()
    
    # Teste de carregamento da página
    page_ok = test_calendar_page_syntax()
    
    # Resultado final
    print("\n" + "=" * 60)
    if syntax_ok and page_ok:
        print("🎉 SUCESSO! Erro de sintaxe corrigido!")
        print("✅ Template compila sem erros")
        print("✅ Página carrega corretamente")
        print("🚀 A página está funcionando!")
        return True
    else:
        print("❌ Ainda há problemas a serem corrigidos")
        if not syntax_ok:
            print("  - Problema na sintaxe do template")
        if not page_ok:
            print("  - Problema no carregamento da página")
        return False

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)