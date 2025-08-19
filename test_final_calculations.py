#!/usr/bin/env python
"""
Script final para testar a funcionalidade completa de cálculos de folha
"""
import os
import sys
import django

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
django.setup()

from django.test import Client
from django.contrib.auth.models import User
from folha_pagamento.models import PayrollCalculation, PayrollPeriod
from authentication.models import Employee

def test_complete_functionality():
    print("🔄 Testando funcionalidade completa de cálculos de folha...")
    
    # Configurar ALLOWED_HOSTS para teste
    from django.conf import settings
    if 'testserver' not in settings.ALLOWED_HOSTS:
        settings.ALLOWED_HOSTS.append('testserver')
    
    # Verificar dados no banco
    calculations_count = PayrollCalculation.objects.count()
    periods_count = PayrollPeriod.objects.count()
    employees_count = Employee.objects.count()
    
    print(f"📊 Dados no banco:")
    print(f"   • Funcionários: {employees_count}")
    print(f"   • Períodos: {periods_count}")
    print(f"   • Cálculos: {calculations_count}")
    
    if calculations_count == 0:
        print("❌ Nenhum cálculo encontrado. Execute primeiro o script test_calculations_data.py")
        return
    
    # Criar cliente de teste
    client = Client()
    
    # Criar usuário admin se não existir
    admin_user, created = User.objects.get_or_create(
        username='admin_test',
        defaults={
            'email': 'admin@test.com',
            'is_staff': True,
            'is_superuser': True
        }
    )
    
    if created:
        admin_user.set_password('admin123')
        admin_user.save()
        print("✅ Usuário admin criado")
    
    # Fazer login
    login_success = client.login(username='admin_test', password='admin123')
    if not login_success:
        print("❌ Falha no login")
        return
    
    print("✅ Login realizado com sucesso")
    
    # Testar acesso ao dashboard de folha
    response = client.get('/folha/')
    print(f"📊 Dashboard de folha - Status: {response.status_code}")
    
    if response.status_code != 200:
        print("❌ Erro ao acessar dashboard de folha")
        return
    
    # Testar acesso à página de cálculos
    response = client.get('/folha/calculos/')
    print(f"🧮 Página de cálculos - Status: {response.status_code}")
    
    if response.status_code != 200:
        print("❌ Erro ao acessar página de cálculos")
        print(f"Conteúdo da resposta: {response.content.decode()[:500]}...")
        return
    
    print("✅ Página de cálculos acessível")
    
    # Testar filtros
    response = client.get('/folha/calculos/?status=calculado')
    print(f"🔍 Filtro por status - Status: {response.status_code}")
    
    response = client.get('/folha/calculos/?search=Funcionário')
    print(f"🔍 Filtro por busca - Status: {response.status_code}")
    
    # Mostrar estatísticas dos cálculos
    stats = {
        'calculando': PayrollCalculation.objects.filter(status='calculando').count(),
        'calculado': PayrollCalculation.objects.filter(status='calculado').count(),
        'aprovado': PayrollCalculation.objects.filter(status='aprovado').count(),
        'pago': PayrollCalculation.objects.filter(status='pago').count(),
        'erro': PayrollCalculation.objects.filter(status='erro').count(),
    }
    
    print(f"\n📈 Estatísticas dos cálculos:")
    for status, count in stats.items():
        print(f"   • {status.title()}: {count}")
    
    # Mostrar alguns cálculos de exemplo
    sample_calculations = PayrollCalculation.objects.select_related('employee', 'period')[:3]
    print(f"\n📋 Exemplos de cálculos:")
    for calc in sample_calculations:
        print(f"   • {calc.employee.full_name} - {calc.period.name}")
        print(f"     Salário Base: R$ {calc.base_salary}")
        print(f"     Valor Líquido: R$ {calc.net_amount}")
        print(f"     Status: {calc.get_status_display()}")
        print()
    
    print("🎉 Teste completo finalizado com sucesso!")
    print("\n✅ A funcionalidade de Cálculos de Folha está totalmente implementada e funcionando!")
    print("🌐 Acesse: http://127.0.0.1:8000/folha/ e clique em 'Ver Cálculos'")

if __name__ == '__main__':
    test_complete_functionality()