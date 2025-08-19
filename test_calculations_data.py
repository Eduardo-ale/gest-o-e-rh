#!/usr/bin/env python
"""
Script para criar dados de teste para cálculos de folha de pagamento
"""
import os
import sys
import django
from datetime import date, datetime, timedelta
from decimal import Decimal

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
django.setup()

from authentication.models import User, Employee, UserProfile
from folha_pagamento.models import PayrollPeriod, PayrollCalculation, SalaryComponent
from django.contrib.auth.models import Group

def create_test_data():
    print("🔄 Criando dados de teste para cálculos de folha...")
    
    # Criar usuários de teste se não existirem
    users_data = [
        {
            'username': 'joao.silva',
            'email': 'joao.silva@empresa.com',
            'first_name': 'João',
            'last_name': 'Silva',
            'employee_code': 'EMP001',
            'department': 'Tecnologia',
            'position': 'Desenvolvedor Senior',
            'salary': Decimal('8500.00'),
            'hire_date': date(2022, 1, 15)
        },
        {
            'username': 'maria.santos',
            'email': 'maria.santos@empresa.com',
            'first_name': 'Maria',
            'last_name': 'Santos',
            'employee_code': 'EMP002',
            'department': 'Recursos Humanos',
            'position': 'Analista de RH',
            'salary': Decimal('6500.00'),
            'hire_date': date(2021, 6, 10)
        },
        {
            'username': 'carlos.oliveira',
            'email': 'carlos.oliveira@empresa.com',
            'first_name': 'Carlos',
            'last_name': 'Oliveira',
            'employee_code': 'EMP003',
            'department': 'Financeiro',
            'position': 'Contador',
            'salary': Decimal('7200.00'),
            'hire_date': date(2020, 3, 20)
        },
        {
            'username': 'ana.costa',
            'email': 'ana.costa@empresa.com',
            'first_name': 'Ana',
            'last_name': 'Costa',
            'employee_code': 'EMP004',
            'department': 'Marketing',
            'position': 'Coordenadora de Marketing',
            'salary': Decimal('7800.00'),
            'hire_date': date(2021, 9, 5)
        },
        {
            'username': 'pedro.almeida',
            'email': 'pedro.almeida@empresa.com',
            'first_name': 'Pedro',
            'last_name': 'Almeida',
            'employee_code': 'EMP005',
            'department': 'Vendas',
            'position': 'Gerente de Vendas',
            'salary': Decimal('9200.00'),
            'hire_date': date(2019, 11, 12)
        }
    ]
    
    employees = []
    for i, user_data in enumerate(users_data):
        user, created = User.objects.get_or_create(
            username=user_data['username'],
            defaults={
                'email': user_data['email'],
                'first_name': user_data['first_name'],
                'last_name': user_data['last_name'],
                'is_active': True
            }
        )
        
        if created:
            user.set_password('123456')
            user.save()
            print(f"✅ Usuário criado: {user.username}")
        
        # Criar UserProfile se não existir
        user_profile, profile_created = UserProfile.objects.get_or_create(
            user=user,
            defaults={
                'phone': '(11) 99999-9999',
                'address': {'street': 'Rua Exemplo, 123', 'city': 'São Paulo', 'state': 'SP'},
                'birth_date': date(1990, 1, 1)
            }
        )
        
        # Criar ou atualizar Employee
        employee, emp_created = Employee.objects.get_or_create(
            employee_code=user_data['employee_code'],
            defaults={
                'user_profile': user_profile,
                'full_name': f"{user_data['first_name']} {user_data['last_name']}",
                'cpf': f"000.000.00{i+1}-0{i+1}",  # CPF fictício
                'pis': f"000.00000.0{i+1}-{i+1}",  # PIS fictício
                'birth_date': date(1990, 1, 1),
                'gender': 'M' if i % 2 == 0 else 'F',
                'marital_status': 'solteiro',
                'email': user_data['email'],
                'phone': '(11) 99999-9999',
                'address': {'street': 'Rua Exemplo, 123', 'city': 'São Paulo', 'state': 'SP'},
                'hire_date': user_data['hire_date'],
                'status': 'ativo',
                'base_salary': user_data['salary'],
                'department': user_data['department'],
                'position': user_data['position'],
                'bank_details': {'bank': 'Banco Exemplo', 'agency': '1234', 'account': '56789'},
                'emergency_contact': {'name': 'Contato Emergência', 'phone': '(11) 88888-8888'}
            }
        )
        
        if emp_created:
            print(f"✅ Funcionário criado: {employee.full_name}")
        
        employees.append(employee)
    
    # Criar períodos de folha de pagamento
    periods_data = [
        {
            'name': 'Janeiro 2024',
            'reference_month': 1,
            'reference_year': 2024,
            'start_date': date(2024, 1, 1),
            'end_date': date(2024, 1, 31),
            'payment_date': date(2024, 2, 5),
            'status': 'pago'
        },
        {
            'name': 'Fevereiro 2024',
            'reference_month': 2,
            'reference_year': 2024,
            'start_date': date(2024, 2, 1),
            'end_date': date(2024, 2, 29),
            'payment_date': date(2024, 3, 5),
            'status': 'pago'
        },
        {
            'name': 'Março 2024',
            'reference_month': 3,
            'reference_year': 2024,
            'start_date': date(2024, 3, 1),
            'end_date': date(2024, 3, 31),
            'payment_date': date(2024, 4, 5),
            'status': 'fechado'
        },
        {
            'name': 'Abril 2024',
            'reference_month': 4,
            'reference_year': 2024,
            'start_date': date(2024, 4, 1),
            'end_date': date(2024, 4, 30),
            'payment_date': date(2024, 5, 5),
            'status': 'calculado'
        },
        {
            'name': 'Maio 2024',
            'reference_month': 5,
            'reference_year': 2024,
            'start_date': date(2024, 5, 1),
            'end_date': date(2024, 5, 31),
            'payment_date': date(2024, 6, 5),
            'status': 'aberto'
        }
    ]
    
    periods = []
    admin_user = User.objects.filter(is_superuser=True).first()
    if not admin_user:
        admin_user = employees[0].user
    
    for period_data in periods_data:
        period, created = PayrollPeriod.objects.get_or_create(
            reference_month=period_data['reference_month'],
            reference_year=period_data['reference_year'],
            defaults={
                'name': period_data['name'],
                'start_date': period_data['start_date'],
                'end_date': period_data['end_date'],
                'payment_date': period_data['payment_date'],
                'status': period_data['status'],
                'created_by': admin_user
            }
        )
        
        if created:
            print(f"✅ Período criado: {period.name}")
        
        periods.append(period)
    
    # Criar cálculos de folha para cada funcionário e período
    calculation_statuses = ['calculado', 'aprovado', 'pago', 'calculando', 'erro']
    
    for period in periods:
        for i, employee in enumerate(employees):
            # Determinar status baseado no período
            if period.status == 'pago':
                calc_status = 'pago'
            elif period.status == 'fechado':
                calc_status = 'aprovado'
            elif period.status == 'calculado':
                calc_status = 'calculado'
            elif period.status == 'aberto':
                calc_status = calculation_statuses[i % len(calculation_statuses)]
            else:
                calc_status = 'calculado'
            
            # Calcular valores
            base_salary = employee.base_salary
            worked_hours = Decimal('176.0')  # Horas padrão do mês
            overtime_hours = Decimal(str(i * 5))  # Horas extras variáveis
            
            # Calcular valor bruto
            hourly_rate = base_salary / worked_hours
            overtime_rate = hourly_rate * Decimal('1.5')
            gross_amount = base_salary + (overtime_hours * overtime_rate)
            
            # Calcular descontos (aproximadamente 25-30%)
            inss = gross_amount * Decimal('0.11')
            irrf = gross_amount * Decimal('0.075') if gross_amount > Decimal('2000') else Decimal('0')
            other_deductions = gross_amount * Decimal('0.05')
            total_deductions = inss + irrf + other_deductions
            
            # Calcular valor líquido
            net_amount = gross_amount - total_deductions
            
            calculation, created = PayrollCalculation.objects.get_or_create(
                employee=employee,
                period=period,
                defaults={
                    'base_salary': base_salary,
                    'worked_hours': worked_hours,
                    'overtime_hours': overtime_hours,
                    'gross_amount': gross_amount,
                    'total_earnings': gross_amount,
                    'total_deductions': total_deductions,
                    'net_amount': net_amount,
                    'status': calc_status,
                    'calculated_at': datetime.now()
                }
            )
            
            if created:
                print(f"✅ Cálculo criado: {employee.full_name} - {period.name}")
    
    print("\n🎉 Dados de teste criados com sucesso!")
    print(f"📊 Funcionários: {Employee.objects.count()}")
    print(f"📅 Períodos: {PayrollPeriod.objects.count()}")
    print(f"🧮 Cálculos: {PayrollCalculation.objects.count()}")
    
    # Mostrar estatísticas
    print("\n📈 Estatísticas:")
    print(f"   • Cálculos calculando: {PayrollCalculation.objects.filter(status='calculando').count()}")
    print(f"   • Cálculos calculados: {PayrollCalculation.objects.filter(status='calculado').count()}")
    print(f"   • Cálculos aprovados: {PayrollCalculation.objects.filter(status='aprovado').count()}")
    print(f"   • Cálculos pagos: {PayrollCalculation.objects.filter(status='pago').count()}")
    print(f"   • Cálculos com erro: {PayrollCalculation.objects.filter(status='erro').count()}")

if __name__ == '__main__':
    create_test_data()