#!/usr/bin/env python
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
django.setup()

from django.contrib.auth import authenticate
from django.contrib.auth.models import User

print("Testando autenticação...")

# Testar cada usuário
usuarios_teste = [
    ('admin', 'admin123'),
    ('rh_user', 'rh123'),
    ('funcionario', 'func123')
]

for username, password in usuarios_teste:
    print(f"\nTestando {username}:")
    
    # Verificar se o usuário existe
    try:
        user_obj = User.objects.get(username=username)
        print(f"  ✓ Usuário existe: {user_obj.username}")
        print(f"  ✓ Ativo: {user_obj.is_active}")
        print(f"  ✓ Senha correta: {user_obj.check_password(password)}")
        
        # Testar autenticação
        user = authenticate(username=username, password=password)
        if user:
            print(f"  ✓ Autenticação bem-sucedida: {user.username}")
        else:
            print(f"  ✗ Falha na autenticação")
            
    except User.DoesNotExist:
        print(f"  ✗ Usuário não encontrado")

print("\nTeste concluído!")