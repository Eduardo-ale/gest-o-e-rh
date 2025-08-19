#!/usr/bin/env python
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
django.setup()

from django.contrib.auth.models import User

print("Usuários no sistema:")
users = User.objects.all()
for user in users:
    print(f"- {user.username} (ativo: {user.is_active})")
    
    # Testar senhas
    if user.username == 'admin':
        senha_correta = user.check_password('admin123')
        print(f"  Senha 'admin123' está correta: {senha_correta}")
    elif user.username == 'rh_user':
        senha_correta = user.check_password('rh123')
        print(f"  Senha 'rh123' está correta: {senha_correta}")
    elif user.username == 'funcionario':
        senha_correta = user.check_password('func123')
        print(f"  Senha 'func123' está correta: {senha_correta}")

print(f"\nTotal de usuários: {users.count()}")