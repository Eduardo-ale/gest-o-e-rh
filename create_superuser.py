#!/usr/bin/env python
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
django.setup()

from django.contrib.auth.models import User

# Criar superusuário simples
username = 'admin'
password = 'admin123'
email = 'admin@sistema-rh.com'

try:
    user = User.objects.get(username=username)
    print(f"Usuário {username} já existe")
    # Atualizar senha para garantir
    user.set_password(password)
    user.is_superuser = True
    user.is_staff = True
    user.save()
    print(f"Senha atualizada para {username}")
except User.DoesNotExist:
    user = User.objects.create_superuser(username, email, password)
    print(f"Superusuário {username} criado com sucesso")

print(f"Credenciais: {username} / {password}")
print(f"Usuário ativo: {user.is_active}")
print(f"É superusuário: {user.is_superuser}")
print(f"É staff: {user.is_staff}")