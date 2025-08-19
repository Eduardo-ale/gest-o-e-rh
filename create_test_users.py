#!/usr/bin/env python
"""
Script para criar usuários de teste no sistema
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
django.setup()

from django.contrib.auth.models import User

def create_or_update_user(username, password, email, first_name, last_name, is_superuser=False, is_staff=False):
    """Cria ou atualiza um usuário"""
    try:
        user = User.objects.get(username=username)
        print(f"Usuário {username} já existe - atualizando...")
        user.set_password(password)
        user.email = email
        user.first_name = first_name
        user.last_name = last_name
        user.is_superuser = is_superuser
        user.is_staff = is_staff
        user.is_active = True
        user.save()
        print(f"✓ Usuário {username} atualizado")
    except User.DoesNotExist:
        user = User.objects.create_user(
            username=username,
            password=password,
            email=email,
            first_name=first_name,
            last_name=last_name
        )
        user.is_superuser = is_superuser
        user.is_staff = is_staff
        user.is_active = True
        user.save()
        print(f"✓ Usuário {username} criado")
    
    return user

def main():
    print("Criando usuários de teste...")
    print("=" * 50)
    
    # Usuários de teste
    users_data = [
        {
            'username': 'admin',
            'password': 'admin123',
            'email': 'admin@sistema-rh.com',
            'first_name': 'Administrador',
            'last_name': 'Sistema',
            'is_superuser': True,
            'is_staff': True
        },
        {
            'username': 'rh_user',
            'password': 'rh123',
            'email': 'rh@sistema-rh.com',
            'first_name': 'Usuário',
            'last_name': 'RH',
            'is_superuser': False,
            'is_staff': True
        },
        {
            'username': 'funcionario',
            'password': 'func123',
            'email': 'funcionario@sistema-rh.com',
            'first_name': 'João',
            'last_name': 'Silva',
            'is_superuser': False,
            'is_staff': False
        }
    ]
    
    for user_data in users_data:
        create_or_update_user(**user_data)
    
    print("=" * 50)
    print("Usuários criados com sucesso!")
    print("\nCredenciais de acesso:")
    print("- Admin: admin / admin123")
    print("- RH: rh_user / rh123") 
    print("- Funcionário: funcionario / func123")
    print("\nTodos os usuários estão ativos e prontos para uso.")

if __name__ == '__main__':
    main()