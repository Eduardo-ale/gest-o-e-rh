#!/usr/bin/env python3
"""
Teste simples para verificar acesso à página
"""

import os
import django

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
django.setup()

from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse

def test_simple_access():
    """Teste simples de acesso"""
    from django.conf import settings
    
    # Temporariamente adicionar testserver aos ALLOWED_HOSTS
    original_allowed_hosts = settings.ALLOWED_HOSTS
    if 'testserver' not in settings.ALLOWED_HOSTS:
        settings.ALLOWED_HOSTS = settings.ALLOWED_HOSTS + ['testserver']
    
    client = Client()
    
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
    
    try:
        # Tentar acessar a página com SERVER_NAME
        response = client.get('/ferias/solicitacoes/', SERVER_NAME='testserver')
        print(f"Response status: {response.status_code}")
        
        if response.status_code == 200:
            content = response.content.decode('utf-8')
            
            # Verificar elementos básicos
            checks = [
                'Solicitações de Férias',
                'table',
                'custom-table',
                'col-funcionario'
            ]
            
            found = 0
            for check in checks:
                if check in content:
                    print(f"✓ Encontrado: {check}")
                    found += 1
                else:
                    print(f"✗ Não encontrado: {check}")
            
            print(f"Elementos encontrados: {found}/{len(checks)}")
            
            # Salvar conteúdo para debug
            with open('simple_test_content.html', 'w', encoding='utf-8') as f:
                f.write(content)
            
            return found > 0
        else:
            print(f"Erro HTTP: {response.status_code}")
            if hasattr(response, 'content'):
                print(f"Conteúdo do erro: {response.content.decode('utf-8')[:500]}")
            return False
            
    except Exception as e:
        print(f"Erro na requisição: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        # Restaurar configurações originais
        settings.ALLOWED_HOSTS = original_allowed_hosts

if __name__ == '__main__':
    success = test_simple_access()
    print(f"\nTeste {'PASSOU' if success else 'FALHOU'}")