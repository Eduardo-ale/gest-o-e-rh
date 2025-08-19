#!/usr/bin/env python3
"""
Cria usuário admin para testes
"""

import os
import sys
import django

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
django.setup()

from django.contrib.auth.models import User

def create_admin_user():
    """Cria usuário admin se não existir"""
    
    try:
        # Verificar se já existe
        if User.objects.filter(username='admin').exists():
            print("✅ Usuário admin já existe")
            user = User.objects.get(username='admin')
        else:
            # Criar usuário admin
            user = User.objects.create_user(
                username='admin',
                password='admin123',
                email='admin@test.com',
                first_name='Administrador',
                last_name='Sistema',
                is_staff=True,
                is_superuser=True
            )
            print("✅ Usuário admin criado com sucesso")
        
        print(f"👤 Username: admin")
        print(f"🔑 Password: admin123")
        print(f"📧 Email: {user.email}")
        print(f"👨‍💼 Nome: {user.get_full_name()}")
        
        return True
        
    except Exception as e:
        print(f"❌ Erro ao criar usuário: {e}")
        return False

if __name__ == '__main__':
    print("👤 Criando usuário admin...\n")
    create_admin_user()