#!/usr/bin/env python3
"""
Script para criar dados de teste para a tabela de férias
"""

import os
import django

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
django.setup()

from django.contrib.auth.models import User
from authentication.models import UserProfile, Employee
from gestao_ferias.models import VacationRequest, VacationPeriod
from datetime import date, timedelta
from decimal import Decimal

def create_test_data():
    """Criar dados de teste"""
    
    print("Criando dados de teste...")
    
    # Criar usuários e funcionários de teste
    test_employees = [
        {
            'username': 'joao.silva',
            'first_name': 'João',
            'last_name': 'Silva',
            'email': 'joao.silva@empresa.com',
            'employee_code': 'EMP001',
            'full_name': 'João Silva',
            'department': 'TI',
            'position': 'Desenvolvedor',
            'cpf': '123.456.789-01',
            'pis': '123.45678.90-1'
        },
        {
            'username': 'maria.santos',
            'first_name': 'Maria',
            'last_name': 'Santos',
            'email': 'maria.santos@empresa.com',
            'employee_code': 'EMP002',
            'full_name': 'Maria Santos',
            'department': 'RH',
            'position': 'Analista',
            'cpf': '123.456.789-02',
            'pis': '123.45678.90-2'
        },
        {
            'username': 'pedro.oliveira',
            'first_name': 'Pedro',
            'last_name': 'Oliveira',
            'email': 'pedro.oliveira@empresa.com',
            'employee_code': 'EMP003',
            'full_name': 'Pedro Oliveira',
            'department': 'Vendas',
            'position': 'Vendedor',
            'cpf': '123.456.789-03',
            'pis': '123.45678.90-3'
        },
        {
            'username': 'ana.costa',
            'first_name': 'Ana',
            'last_name': 'Costa',
            'email': 'ana.costa@empresa.com',
            'employee_code': 'EMP004',
            'full_name': 'Ana Costa',
            'department': 'Financeiro',
            'position': 'Contadora',
            'cpf': '123.456.789-04',
            'pis': '123.45678.90-4'
        },
        {
            'username': 'carlos.ferreira',
            'first_name': 'Carlos',
            'last_name': 'Ferreira',
            'email': 'carlos.ferreira@empresa.com',
            'employee_code': 'EMP005',
            'full_name': 'Carlos Ferreira',
            'department': 'Operações',
            'position': 'Supervisor',
            'cpf': '123.456.789-05',
            'pis': '123.45678.90-5'
        }
    ]
    
    employees = []
    
    for emp_data in test_employees:
        # Criar usuário
        user, created = User.objects.get_or_create(
            username=emp_data['username'],
            defaults={
                'first_name': emp_data['first_name'],
                'last_name': emp_data['last_name'],
                'email': emp_data['email']
            }
        )
        
        if created:
            user.set_password('123456')
            user.save()
            print(f"✓ Usuário criado: {user.username}")
        
        # Criar perfil
        profile, created = UserProfile.objects.get_or_create(
            user=user,
            defaults={
                'employee_code': emp_data['employee_code'],
                'profile_type': 'colaborador',
                'phone': '11999999999'
            }
        )
        
        if created:
            print(f"✓ Perfil criado: {profile.employee_code}")
        
        # Criar funcionário
        employee, created = Employee.objects.get_or_create(
            employee_code=emp_data['employee_code'],
            defaults={
                'user_profile': profile,
                'full_name': emp_data['full_name'],
                'cpf': emp_data['cpf'],
                'pis': emp_data['pis'],
                'birth_date': date(1990, 1, 1),
                'gender': 'M',
                'marital_status': 'solteiro',
                'email': emp_data['email'],
                'phone': '11999999999',
                'address': {'rua': 'Rua Teste', 'numero': '123'},
                'hire_date': date(2023, 1, 1),
                'base_salary': Decimal('5000.00'),
                'department': emp_data['department'],
                'position': emp_data['position']
            }
        )
        
        if created:
            print(f"✓ Funcionário criado: {employee.full_name}")
        
        employees.append(employee)
    
    # Criar períodos de férias primeiro
    print("\nCriando períodos de férias...")
    
    for employee in employees:
        # Criar período aquisitivo atual
        reference_date = date(2024, 1, 1)
        start_date = reference_date
        end_date = date(2024, 12, 31)
        expiry_date = date(2025, 12, 31)
        
        period, created = VacationPeriod.objects.get_or_create(
            employee=employee,
            reference_date=reference_date,
            defaults={
                'start_date': start_date,
                'end_date': end_date,
                'expiry_date': expiry_date,
                'days_earned': 30,
                'days_used': 0,
                'days_remaining': 30,
                'status': 'ativo'
            }
        )
        
        if created:
            print(f"✓ Período criado: {employee.full_name} - {reference_date.year}")
    
    # Criar solicitações de férias
    print("\nCriando solicitações de férias...")
    
    statuses = ['pendente', 'aprovada', 'rejeitada', 'em_andamento']
    
    for i, employee in enumerate(employees):
        # Pegar o período de férias do funcionário
        period = VacationPeriod.objects.filter(employee=employee).first()
        
        if not period:
            continue
        
        # Criar 2-3 solicitações por funcionário
        for j in range(2 + (i % 2)):  # 2 ou 3 solicitações
            start_date = date.today() + timedelta(days=30 + (i*20) + (j*10))
            end_date = start_date + timedelta(days=15 + (j*5))
            days = (end_date - start_date).days + 1
            
            request, created = VacationRequest.objects.get_or_create(
                employee=employee,
                start_date=start_date,
                defaults={
                    'vacation_period': period,
                    'end_date': end_date,
                    'days_requested': days,
                    'request_type': 'individual',
                    'status': statuses[j % len(statuses)],
                    'reason': f'Férias programadas {j+1}',
                    'advance_payment': j % 2 == 0
                }
            )
            
            if created:
                print(f"✓ Solicitação criada: {employee.full_name} - {start_date} a {end_date}")
    
    # Estatísticas finais
    total_users = User.objects.count()
    total_employees = Employee.objects.count()
    total_requests = VacationRequest.objects.count()
    
    print(f"\n=== DADOS CRIADOS ===")
    print(f"Usuários: {total_users}")
    print(f"Funcionários: {total_employees}")
    print(f"Solicitações de férias: {total_requests}")
    
    # Mostrar algumas solicitações
    print(f"\n=== SOLICITAÇÕES RECENTES ===")
    recent_requests = VacationRequest.objects.select_related('employee').order_by('-created_at')[:5]
    
    for req in recent_requests:
        print(f"- {req.employee.full_name} ({req.employee.employee_code}): {req.start_date} a {req.end_date} - {req.status}")
    
    return True

if __name__ == '__main__':
    success = create_test_data()
    print(f"\nCriação de dados {'CONCLUÍDA' if success else 'FALHOU'}")