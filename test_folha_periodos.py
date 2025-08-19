#!/usr/bin/env python
"""
Script para testar a funcionalidade de Períodos de Folha de Pagamento
"""
import os
import sys
import django
from datetime import date, timedelta
from decimal import Decimal

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
django.setup()

from django.contrib.auth.models import User
from folha_pagamento.models import PayrollPeriod, PayrollCalculation
from authentication.models import Employee

def create_test_data():
    """Criar dados de teste para períodos de folha"""
    
    # Criar usuário de teste se não existir
    user, created = User.objects.get_or_create(
        username='admin_folha',
        defaults={
            'email': 'admin.folha@test.com',
            'first_name': 'Admin',
            'last_name': 'Folha',
            'is_staff': True,
            'is_superuser': True
        }
    )
    
    if created:
        user.set_password('admin123')
        user.save()
        print(f"✅ Usuário criado: {user.username}")
    
    # Criar funcionários de teste se não existirem
    employees_data = [
        {
            'username': 'joao.silva',
            'email': 'joao.silva@empresa.com',
            'first_name': 'João',
            'last_name': 'Silva',
            'employee_code': 'EMP001',
            'salary': Decimal('5000.00')
        },
        {
            'username': 'maria.santos',
            'email': 'maria.santos@empresa.com',
            'first_name': 'Maria',
            'last_name': 'Santos',
            'employee_code': 'EMP002',
            'salary': Decimal('6500.00')
        },
        {
            'username': 'carlos.oliveira',
            'email': 'carlos.oliveira@empresa.com',
            'first_name': 'Carlos',
            'last_name': 'Oliveira',
            'employee_code': 'EMP003',
            'salary': Decimal('4500.00')
        }
    ]
    
    employees = []
    for emp_data in employees_data:
        emp_user, created = User.objects.get_or_create(
            username=emp_data['username'],
            defaults={
                'email': emp_data['email'],
                'first_name': emp_data['first_name'],
                'last_name': emp_data['last_name']
            }
        )
        
        if created:
            emp_user.set_password('123456')
            emp_user.save()
        
        # Criar Employee se não existir
        employee, created = Employee.objects.get_or_create(
            employee_code=emp_data['employee_code'],
            defaults={
                'full_name': f"{emp_data['first_name']} {emp_data['last_name']}",
                'email': emp_data['email'],
                'department': 'Tecnologia',
                'position': 'Desenvolvedor',
                'hire_date': date.today() - timedelta(days=365),
                'base_salary': emp_data['salary'],
                'status': 'ativo',
                'cpf': f"123.456.789-{len(employees):02d}",
                'pis': f"123.45678.90-{len(employees)}",
                'birth_date': date(1990, 1, 1),
                'phone': f"(11) 99999-{1000 + len(employees)}",
                'address': {'rua': 'Rua Teste', 'cidade': 'São Paulo'}
            }
        )
        
        employees.append(employee)
        if created:
            print(f"✅ Funcionário criado: {employee.full_name}")
    
    # Criar períodos de folha de teste
    current_date = date.today()
    periods_data = []
    
    # Período atual (aberto)
    periods_data.append({
        'name': f'Folha {current_date.strftime("%B %Y")}',
        'reference_month': current_date.month,
        'reference_year': current_date.year,
        'start_date': current_date.replace(day=1),
        'end_date': current_date.replace(day=28),
        'payment_date': current_date.replace(day=5) + timedelta(days=32),
        'status': 'aberto',
        'description': 'Período atual de folha de pagamento'
    })
    
    # Período anterior (pago)
    prev_month = current_date.replace(day=1) - timedelta(days=1)
    periods_data.append({
        'name': f'Folha {prev_month.strftime("%B %Y")}',
        'reference_month': prev_month.month,
        'reference_year': prev_month.year,
        'start_date': prev_month.replace(day=1),
        'end_date': prev_month.replace(day=28),
        'payment_date': prev_month.replace(day=5) + timedelta(days=32),
        'status': 'pago',
        'description': 'Período anterior já processado e pago'
    })
    
    # Período em processamento
    next_month = current_date.replace(day=28) + timedelta(days=4)
    if next_month.month != current_date.month:
        periods_data.append({
            'name': f'Folha {next_month.strftime("%B %Y")}',
            'reference_month': next_month.month,
            'reference_year': next_month.year,
            'start_date': next_month.replace(day=1),
            'end_date': next_month.replace(day=28),
            'payment_date': next_month.replace(day=5) + timedelta(days=32),
            'status': 'processando',
            'description': 'Período em processamento'
        })
    
    # Período atrasado
    overdue_date = current_date - timedelta(days=45)
    periods_data.append({
        'name': f'Folha {overdue_date.strftime("%B %Y")} - Atrasada',
        'reference_month': overdue_date.month,
        'reference_year': overdue_date.year,
        'start_date': overdue_date.replace(day=1),
        'end_date': overdue_date.replace(day=28),
        'payment_date': current_date - timedelta(days=10),  # Data de pagamento no passado
        'status': 'fechado',
        'description': 'Período com pagamento em atraso'
    })
    
    for period_data in periods_data:
        period, created = PayrollPeriod.objects.get_or_create(
            reference_month=period_data['reference_month'],
            reference_year=period_data['reference_year'],
            defaults={
                **period_data,
                'created_by': user
            }
        )
        
        if created:
            print(f"✅ Período criado: {period.name}")
            
            # Criar cálculos para cada funcionário
            for employee in employees:
                gross_amount = employee.base_salary
                # Simular descontos (INSS, IR, etc.)
                deductions = gross_amount * Decimal('0.25')  # 25% de desconto
                net_amount = gross_amount - deductions
                
                calculation, calc_created = PayrollCalculation.objects.get_or_create(
                    period=period,
                    employee=employee,
                    defaults={
                        'base_salary': employee.base_salary,
                        'worked_hours': Decimal('160.00'),  # 8h x 20 dias
                        'overtime_hours': Decimal('0.00'),
                        'gross_amount': gross_amount,
                        'total_earnings': gross_amount,
                        'total_deductions': deductions,
                        'net_amount': net_amount,
                        'status': 'calculado' if period.status != 'aberto' else 'calculando'
                    }
                )
                
                if calc_created:
                    print(f"  💰 Cálculo criado para {employee.full_name}: R$ {net_amount}")
        else:
            print(f"⚠️  Período já existe: {period.name}")

def test_view():
    """Testar se a view funciona corretamente"""
    from django.test import Client
    from django.contrib.auth import authenticate
    
    client = Client()
    
    # Fazer login
    user = User.objects.get(username='admin_folha')
    client.force_login(user)
    
    # Testar a view de períodos
    response = client.get('/folha/periodos/')
    
    if response.status_code == 200:
        print("✅ View de períodos funcionando corretamente")
        print(f"   Status: {response.status_code}")
        
        # Verificar se o template foi renderizado
        if 'periods' in response.context:
            periods = response.context['periods']
            print(f"   Períodos encontrados: {len(periods)}")
            
            for period in periods:
                print(f"   - {period['name']} ({period['status']})")
        
        if 'stats' in response.context:
            stats = response.context['stats']
            print(f"   Estatísticas: {stats}")
            
    else:
        print(f"❌ Erro na view: Status {response.status_code}")
        print(f"   Conteúdo: {response.content.decode()[:500]}...")

if __name__ == '__main__':
    print("🚀 Testando funcionalidade de Períodos de Folha...")
    print()
    
    try:
        print("1. Criando dados de teste...")
        create_test_data()
        print()
        
        print("2. Testando view...")
        test_view()
        print()
        
        print("✅ Teste concluído com sucesso!")
        print()
        print("🌐 Acesse: http://127.0.0.1:8000/folha/periodos/")
        print("👤 Login: admin_folha / admin123")
        
    except Exception as e:
        print(f"❌ Erro durante o teste: {str(e)}")
        import traceback
        traceback.print_exc()