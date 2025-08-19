#!/usr/bin/env python3
"""
Teste da correção da tabela com login
"""

import os
import django

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
django.setup()

from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.conf import settings

def test_table_fix_with_login():
    """Teste com login"""
    
    # Temporariamente adicionar testserver aos ALLOWED_HOSTS
    original_allowed_hosts = settings.ALLOWED_HOSTS
    if 'testserver' not in settings.ALLOWED_HOSTS:
        settings.ALLOWED_HOSTS = settings.ALLOWED_HOSTS + ['testserver']
    
    client = Client()
    
    try:
        # Criar usuário admin se não existir
        try:
            user = User.objects.get(username='admin')
        except User.DoesNotExist:
            user = User.objects.create_superuser('admin', 'admin@test.com', 'admin123')
        
        # Fazer login
        login_success = client.login(username='admin', password='admin123')
        print(f"Login success: {login_success}")
        
        if not login_success:
            print("Falha no login")
            return False
        
        # Tentar acessar a página
        response = client.get('/ferias/solicitacoes/', SERVER_NAME='testserver')
        print(f"Response status: {response.status_code}")
        
        if response.status_code == 200:
            content = response.content.decode('utf-8')
            
            # Verificar se nossos arquivos estão sendo incluídos
            checks = [
                ('table-fix-final.css', 'CSS de correção incluído'),
                ('table-fix-final.js', 'JavaScript de correção incluído'),
                ('table-fix-aggressive.js', 'JavaScript agressivo incluído'),
                ('fixTableManually', 'Função de correção manual'),
                ('fixTableAggressively', 'Função de correção agressiva'),
                ('Corrigir', 'Botão de correção'),
                ('Forçar', 'Botão de correção agressiva'),
            ]
            
            print("\nVerificando elementos na página:")
            found = 0
            for check, description in checks:
                if check in content:
                    print(f"✓ {description}")
                    found += 1
                else:
                    print(f"✗ {description} NÃO encontrado")
            
            print(f"\nElementos encontrados: {found}/{len(checks)}")
            
            # Salvar conteúdo para debug
            with open('table_fix_test_content.html', 'w', encoding='utf-8') as f:
                f.write(content)
            print("Conteúdo salvo em: table_fix_test_content.html")
            
            if found >= 4:
                print("\n🎉 CORREÇÃO IMPLEMENTADA COM SUCESSO!")
                return True
            else:
                print("\n⚠️  CORREÇÃO PARCIALMENTE IMPLEMENTADA")
                return False
                
        else:
            print(f"Erro HTTP: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"Erro: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        # Restaurar configurações originais
        settings.ALLOWED_HOSTS = original_allowed_hosts

if __name__ == '__main__':
    success = test_table_fix_with_login()
    print(f"\nTeste {'PASSOU' if success else 'FALHOU'}")
    exit(0 if success else 1)