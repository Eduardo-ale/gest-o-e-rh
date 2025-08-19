#!/usr/bin/env python
"""
Script para inicializar o Sistema de Gestão de RH
Prepara o ambiente e inicia o servidor de desenvolvimento
"""

import os
import sys
import subprocess
from pathlib import Path
from datetime import datetime

def run_command(command, description, check=True):
    """Executar comando e mostrar resultado"""
    print(f"🔄 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=check, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ {description} - Concluído")
            if result.stdout.strip():
                print(f"   {result.stdout.strip()}")
        else:
            print(f"❌ {description} - Erro")
            if result.stderr.strip():
                print(f"   Erro: {result.stderr.strip()}")
        return result.returncode == 0
    except Exception as e:
        print(f"❌ {description} - Exceção: {str(e)}")
        return False

def check_requirements():
    """Verificar se os requisitos estão instalados"""
    print("🔍 Verificando requisitos...")
    
    # Verificar Python
    try:
        import django
        print(f"✅ Django {django.get_version()} instalado")
    except ImportError:
        print("❌ Django não encontrado")
        return False
    
    # Verificar arquivo de banco
    if os.path.exists('db.sqlite3'):
        print("✅ Banco de dados encontrado")
    else:
        print("⚠️  Banco de dados será criado")
    
    return True

def setup_database():
    """Configurar banco de dados"""
    print("\n📊 Configurando banco de dados...")
    
    # Aplicar migrações
    if not run_command("python manage.py migrate", "Aplicando migrações"):
        return False
    
    # Verificar se existe superusuário
    result = subprocess.run(
        "python manage.py shell -c \"from django.contrib.auth.models import User; print(User.objects.filter(is_superuser=True).exists())\"",
        shell=True, capture_output=True, text=True
    )
    
    if "True" not in result.stdout:
        print("👤 Criando usuário administrador...")
        print("   Usuário: admin")
        print("   Senha: admin123")
        print("   Email: admin@sistema-rh.com")
        
        create_user_command = """
from django.contrib.auth.models import User
from authentication.models import UserProfile

# Criar superusuário
if not User.objects.filter(username='admin').exists():
    user = User.objects.create_superuser('admin', 'admin@sistema-rh.com', 'admin123')
    user.first_name = 'Administrador'
    user.last_name = 'Sistema'
    user.save()
    
    # Criar perfil
    profile, created = UserProfile.objects.get_or_create(
        user=user,
        defaults={
            'role': 'admin',
            'department': 'TI',
            'phone': '(11) 99999-9999'
        }
    )
    print(f'Usuário admin criado com sucesso!')
else:
    print('Usuário admin já existe')
"""
        
        if not run_command(f"python manage.py shell -c \"{create_user_command}\"", "Criando usuário admin"):
            return False
    else:
        print("✅ Usuário administrador já existe")
    
    return True

def setup_sample_data():
    """Configurar dados de exemplo"""
    print("\n📝 Configurando dados de exemplo...")
    
    sample_data_command = """
from django.contrib.auth.models import User
from authentication.models import UserProfile
from admissao.models import HiringProcess
from datetime import date, timedelta

# Criar usuário RH
if not User.objects.filter(username='rh_user').exists():
    rh_user = User.objects.create_user('rh_user', 'rh@sistema-rh.com', 'rh123')
    rh_user.first_name = 'Maria'
    rh_user.last_name = 'Silva'
    rh_user.save()
    
    UserProfile.objects.get_or_create(
        user=rh_user,
        defaults={
            'role': 'rh',
            'department': 'Recursos Humanos',
            'phone': '(11) 98888-8888'
        }
    )
    print('Usuário RH criado: rh_user / rh123')

# Criar usuário funcionário
if not User.objects.filter(username='funcionario').exists():
    emp_user = User.objects.create_user('funcionario', 'funcionario@sistema-rh.com', 'func123')
    emp_user.first_name = 'João'
    emp_user.last_name = 'Santos'
    emp_user.save()
    
    UserProfile.objects.get_or_create(
        user=emp_user,
        defaults={
            'role': 'funcionario',
            'department': 'Vendas',
            'phone': '(11) 97777-7777'
        }
    )
    print('Usuário funcionário criado: funcionario / func123')

# Criar processo de contratação de exemplo
if not HiringProcess.objects.exists():
    admin_user = User.objects.get(username='admin')
    
    hiring = HiringProcess.objects.create(
        employee_code='EMP001',
        full_name='Ana Costa Silva',
        cpf='123.456.789-01',
        pis='123.45678.90-1',
        birth_date=date(1990, 5, 15),
        email='ana.costa@exemplo.com',
        phone='(11) 96666-6666',
        address={
            'street': 'Rua das Flores, 123',
            'city': 'São Paulo',
            'state': 'SP',
            'zip_code': '01234-567'
        },
        hire_date=date.today() + timedelta(days=30),
        base_salary=4500.00,
        department='Marketing',
        position='Analista de Marketing',
        work_schedule='40h semanais',
        bank_details={
            'bank': '001 - Banco do Brasil',
            'agency': '1234-5',
            'account': '12345-6',
            'account_type': 'Corrente'
        },
        status='iniciado',
        created_by=admin_user,
        notes='Processo de contratação para vaga de Analista de Marketing'
    )
    print(f'Processo de contratação criado: {hiring.full_name}')

print('Dados de exemplo configurados com sucesso!')
"""
    
    return run_command(f"python manage.py shell -c \"{sample_data_command}\"", "Criando dados de exemplo")

def collect_static_files():
    """Coletar arquivos estáticos"""
    print("\n📁 Coletando arquivos estáticos...")
    return run_command("python manage.py collectstatic --noinput", "Coletando arquivos estáticos", check=False)

def show_access_info():
    """Mostrar informações de acesso"""
    print("\n" + "="*60)
    print("🎉 SISTEMA PRONTO PARA USO!")
    print("="*60)
    print()
    print("📍 URL de Acesso:")
    print("   http://localhost:8000")
    print()
    print("👥 Usuários Criados:")
    print("   📋 Administrador:")
    print("      Usuário: admin")
    print("      Senha: admin123")
    print("      Acesso: Todas as funcionalidades")
    print()
    print("   👔 RH:")
    print("      Usuário: rh_user")
    print("      Senha: rh123")
    print("      Acesso: Gestão de RH")
    print()
    print("   👤 Funcionário:")
    print("      Usuário: funcionario")
    print("      Senha: func123")
    print("      Acesso: Autoatendimento")
    print()
    print("🔗 Links Importantes:")
    print("   🛠️  Admin: http://localhost:8000/admin/")
    print("   📊 Dashboard: http://localhost:8000/dashboard/")
    print("   👥 Admissão: http://localhost:8000/admissao/")
    print("   ⏰ Ponto: http://localhost:8000/ponto/")
    print("   💰 Folha: http://localhost:8000/folha/")
    print("   🏖️  Férias: http://localhost:8000/ferias/")
    print("   📈 Relatórios: http://localhost:8000/relatorios/")
    print()
    print("📚 Documentação:")
    print("   📖 Manual: docs/user-guide/README.md")
    print("   🔧 API: docs/api/README.md")
    print("   ❓ FAQ: docs/faq/README.md")
    print()
    print("🚀 Para iniciar o servidor:")
    print("   python manage.py runserver")
    print()
    print("⏹️  Para parar o servidor:")
    print("   Ctrl+C")
    print()

def main():
    """Função principal"""
    print("🚀 Inicializando Sistema de Gestão de RH")
    print(f"📅 {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    print("="*60)
    
    # Verificar requisitos
    if not check_requirements():
        print("❌ Requisitos não atendidos. Execute: pip install -r requirements.txt")
        return 1
    
    # Configurar banco de dados
    if not setup_database():
        print("❌ Erro ao configurar banco de dados")
        return 1
    
    # Configurar dados de exemplo
    if not setup_sample_data():
        print("⚠️  Erro ao criar dados de exemplo (não crítico)")
    
    # Coletar arquivos estáticos
    collect_static_files()
    
    # Mostrar informações de acesso
    show_access_info()
    
    # Perguntar se deve iniciar o servidor
    try:
        start_server = input("🤔 Deseja iniciar o servidor agora? (s/N): ").lower().strip()
        if start_server in ['s', 'sim', 'y', 'yes']:
            print("\n🌐 Iniciando servidor de desenvolvimento...")
            print("   Pressione Ctrl+C para parar")
            print("   Acesse: http://localhost:8000")
            print("-" * 40)
            
            # Iniciar servidor
            os.system("python manage.py runserver")
    except KeyboardInterrupt:
        print("\n\n👋 Até logo!")
    
    return 0

if __name__ == '__main__':
    exit_code = main()
    sys.exit(exit_code)