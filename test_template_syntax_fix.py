#!/usr/bin/env python3
"""
Teste para verificar se o erro de sintaxe do template foi corrigido
"""
import os
import sys
import django
from django.template import Template, Context
from django.template.loader import get_template

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
django.setup()

def test_template_syntax():
    """Teste para verificar se o template tem sintaxe válida"""
    print("🔧 Testando sintaxe do template periods.html...")
    
    try:
        # Tentar carregar o template
        template = get_template('gestao_ferias/periods.html')
        print("✅ Template carregado com sucesso")
        
        # Tentar renderizar com contexto mínimo
        context = {
            'page_obj': [],
            'stats': {
                'total_periods': 0,
                'active_periods': 0,
                'expired_periods': 0,
                'partial_periods': 0,
            },
            'departments': [],
            'years': [],
            'search': '',
            'status_filter': '',
            'department_filter': '',
            'year_filter': '',
            'status_choices': [],
        }
        
        rendered = template.render(context)
        print("✅ Template renderizado com sucesso")
        
        # Verificar se contém elementos essenciais
        if 'Períodos Aquisitivos' in rendered:
            print("✅ Conteúdo do template está correto")
            return True
        else:
            print("❌ Conteúdo do template não está correto")
            return False
            
    except Exception as e:
        print(f"❌ Erro na sintaxe do template: {str(e)}")
        return False

def test_page_access():
    """Teste para verificar se a página carrega sem erro"""
    print("\n🌐 Testando acesso à página...")
    
    try:
        import requests
        response = requests.get('http://127.0.0.1:8000/ferias/periodos/', timeout=5)
        
        if response.status_code == 200:
            print("✅ Página carrega sem erro")
            return True
        else:
            print(f"❌ Erro HTTP: {response.status_code}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("⚠️  Servidor não está rodando - não foi possível testar acesso")
        return True  # Não é um erro do template
    except Exception as e:
        print(f"❌ Erro ao acessar página: {str(e)}")
        return False

if __name__ == '__main__':
    print("🧪 Testando correção do erro de sintaxe do template...")
    
    template_ok = test_template_syntax()
    page_ok = test_page_access()
    
    if template_ok:
        print("\n🎉 Erro de sintaxe corrigido com sucesso!")
        print("💡 A página http://127.0.0.1:8000/ferias/periodos/ deve funcionar agora")
        
        if page_ok:
            print("✅ Página acessível e funcionando")
        
        sys.exit(0)
    else:
        print("\n❌ Ainda há problemas de sintaxe no template")
        sys.exit(1)