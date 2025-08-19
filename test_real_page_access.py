#!/usr/bin/env python3
"""
Teste para verificar o que realmente está sendo exibido na página de períodos
"""
import os
import sys
import django
import requests

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
django.setup()

def test_real_page():
    """Teste real da página"""
    print("🔍 Verificando o que está sendo exibido na página...")
    
    try:
        # Tentar acessar a página diretamente
        response = requests.get('http://127.0.0.1:8000/ferias/periodos/', timeout=5)
        
        if response.status_code == 200:
            content = response.text
            
            if "Funcionalidade em desenvolvimento" in content:
                print("❌ A página ainda mostra 'Funcionalidade em desenvolvimento'")
                print("🔧 Vou verificar onde está o problema...")
                
                # Verificar se é um problema de template ou view
                if "periods.html" in content:
                    print("📄 Template periods.html está sendo usado")
                else:
                    print("❌ Template periods.html NÃO está sendo usado")
                
                return False
            else:
                print("✅ A página não mostra mais 'Funcionalidade em desenvolvimento'")
                return True
        else:
            print(f"❌ Erro HTTP: {response.status_code}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("❌ Não foi possível conectar ao servidor")
        print("💡 Certifique-se de que o servidor está rodando com: python manage.py runserver")
        return False
    except Exception as e:
        print(f"❌ Erro: {str(e)}")
        return False

if __name__ == '__main__':
    test_real_page()