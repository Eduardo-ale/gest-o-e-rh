#!/usr/bin/env python3
"""
Teste para identificar e remover o bloco indesejado "Detalhes do Período Aquisitivo"
"""
import os
import sys
import django
import requests
from bs4 import BeautifulSoup

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
django.setup()

def test_find_unwanted_block():
    """Teste para encontrar o bloco indesejado"""
    print("🔍 Procurando pelo bloco 'Detalhes do Período Aquisitivo'...")
    
    try:
        # Tentar acessar a página
        response = requests.get('http://127.0.0.1:8000/ferias/periodos/', timeout=10)
        
        if response.status_code == 200:
            print("✅ Página carregada com sucesso")
            
            # Analisar o HTML
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Procurar por elementos que contenham "Detalhes do Período Aquisitivo"
            elements_with_text = soup.find_all(text=lambda text: text and "Detalhes do Período Aquisitivo" in text)
            
            print(f"\n📋 Encontrados {len(elements_with_text)} elementos com o texto")
            
            for i, element in enumerate(elements_with_text):
                parent = element.parent
                print(f"\n🔍 Elemento {i+1}:")
                print(f"   Tag pai: {parent.name}")
                print(f"   Classes: {parent.get('class', [])}")
                print(f"   ID: {parent.get('id', 'Sem ID')}")
                
                # Verificar se o elemento pai está visível (não é um modal oculto)
                style = parent.get('style', '')
                classes = ' '.join(parent.get('class', []))
                
                is_modal = 'modal' in classes
                is_hidden = 'display: none' in style or 'visibility: hidden' in style
                
                print(f"   É modal: {is_modal}")
                print(f"   Está oculto: {is_hidden}")
                
                if not is_modal or not is_hidden:
                    print(f"   ⚠️  ESTE ELEMENTO PODE ESTAR VISÍVEL!")
                    
                    # Mostrar o HTML do elemento
                    print(f"   HTML: {str(parent)[:200]}...")
            
            # Procurar por elementos com classes específicas que possam estar visíveis
            suspicious_elements = soup.find_all(['div', 'section'], class_=lambda x: x and any(
                keyword in ' '.join(x) for keyword in ['detail', 'period-detail', 'block', 'visible']
            ))
            
            print(f"\n🔍 Encontrados {len(suspicious_elements)} elementos suspeitos")
            
            for element in suspicious_elements:
                if "Detalhes" in element.get_text():
                    print(f"   ⚠️  Elemento suspeito: {element.name} com classes {element.get('class')}")
            
            return True
            
        else:
            print(f"❌ Erro HTTP: {response.status_code}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("❌ Servidor não está rodando")
        return False
    except Exception as e:
        print(f"❌ Erro: {str(e)}")
        return False

def check_templates():
    """Verificar se há elementos visíveis nos templates"""
    print("\n🔍 Verificando templates...")
    
    templates_to_check = [
        'templates/gestao_ferias/periods.html',
        'templates/gestao_ferias/periods_modern.html'
    ]
    
    for template_path in templates_to_check:
        if os.path.exists(template_path):
            print(f"\n📄 Verificando {template_path}...")
            
            with open(template_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Procurar por elementos que possam estar visíveis por padrão
            lines = content.split('\n')
            
            for i, line in enumerate(lines):
                if "Detalhes do Período Aquisitivo" in line:
                    print(f"   Linha {i+1}: {line.strip()}")
                    
                    # Verificar contexto (linhas anteriores e posteriores)
                    start = max(0, i-3)
                    end = min(len(lines), i+4)
                    
                    print("   Contexto:")
                    for j in range(start, end):
                        marker = " >>> " if j == i else "     "
                        print(f"{marker}{j+1}: {lines[j].strip()}")

if __name__ == '__main__':
    print("🧪 Investigando bloco indesejado 'Detalhes do Período Aquisitivo'")
    print("=" * 60)
    
    # Verificar templates primeiro
    check_templates()
    
    # Verificar página em execução
    test_find_unwanted_block()
    
    print("\n💡 Se encontrou elementos visíveis indevidamente, vou criar uma correção...")