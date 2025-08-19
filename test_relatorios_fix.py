#!/usr/bin/env python
"""
Teste para verificar se a correção dos relatórios funcionou
"""
import os
import sys

# Configurar Django antes de importar
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')

import django
django.setup()

from django.test import Client
from django.contrib.auth.models import User

def test_relatorios_page():
    """Testa se a página de relatórios carrega sem erro"""
    print("🔍 Testando página de relatórios...")
    
    try:
        # Criar cliente de teste
        client = Client()
        
        # Criar usuário de teste se não existir
        user, created = User.objects.get_or_create(
            username='test_user',
            defaults={
                'email': 'test@example.com',
                'first_name': 'Test',
                'last_name': 'User'
            }
        )
        if created:
            user.set_password('testpass123')
            user.save()
            print("✅ Usuário de teste criado")
        
        # Fazer login
        login_success = client.login(username='test_user', password='testpass123')
        if not login_success:
            print("❌ Falha no login")
            return False
        
        print("✅ Login realizado com sucesso")
        
        # Testar acesso à página de relatórios
        response = client.get('/relatorios/')
        
        if response.status_code == 200:
            print("✅ Página de relatórios carregou com sucesso!")
            print(f"   Status Code: {response.status_code}")
            return True
        elif response.status_code == 302:
            print("⚠️  Redirecionamento detectado (pode ser normal)")
            print(f"   Status Code: {response.status_code}")
            print(f"   Redirect URL: {response.get('Location', 'N/A')}")
            return True
        else:
            print(f"❌ Erro na página de relatórios - Status: {response.status_code}")
            if hasattr(response, 'content'):
                content = response.content.decode('utf-8')
                if 'FieldError' in content:
                    print("❌ Ainda há erro de campo (FieldError)")
                    # Extrair parte do erro
                    lines = content.split('\n')
                    for i, line in enumerate(lines):
                        if 'FieldError' in line:
                            print(f"   Erro: {line.strip()}")
                            if i + 1 < len(lines):
                                print(f"   Detalhe: {lines[i+1].strip()}")
                            break
                else:
                    print("   Erro não relacionado a FieldError")
            return False
            
    except Exception as e:
        print(f"❌ Erro durante o teste: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_api_indicadores():
    """Testa se a API de indicadores funciona"""
    print("\n🔍 Testando API de indicadores...")
    
    try:
        client = Client()
        
        # Login
        client.login(username='test_user', password='testpass123')
        
        # Testar API
        response = client.get('/relatorios/api/indicadores/')
        
        if response.status_code == 200:
            print("✅ API de indicadores funcionando!")
            return True
        else:
            print(f"❌ Erro na API - Status: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Erro na API: {str(e)}")
        return False

if __name__ == '__main__':
    print("🚀 Iniciando testes de correção dos relatórios...\n")
    
    # Teste 1: Página principal
    test1_ok = test_relatorios_page()
    
    # Teste 2: API
    test2_ok = test_api_indicadores()
    
    print("\n" + "="*50)
    print("📊 RESUMO DOS TESTES:")
    print(f"   Página de relatórios: {'✅ OK' if test1_ok else '❌ FALHOU'}")
    print(f"   API de indicadores: {'✅ OK' if test2_ok else '❌ FALHOU'}")
    
    if test1_ok and test2_ok:
        print("\n🎉 SUCESSO! Correção dos relatórios funcionou!")
        sys.exit(0)
    else:
        print("\n⚠️  Ainda há problemas que precisam ser corrigidos.")
        sys.exit(1)