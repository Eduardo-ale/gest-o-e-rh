from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from authentication.models import Employee
from folha_pagamento.models import PayrollPeriod, PayrollCalculation, Payslip
from datetime import date, timedelta
import random

class Command(BaseCommand):
    help = 'Cria dados de exemplo para folha de pagamento'

    def handle(self, *args, **options):
        # Criar funcionários de exemplo se não existirem
        employees = []
        for i in range(5):
            employee_code = f'EMP{i+1:03d}'
            
            employee, emp_created = Employee.objects.get_or_create(
                employee_code=employee_code,
                defaults={
                    'full_name': f'Funcionário {i+1}',
                    'cpf': f'{100+i:03d}.000.000-{10+i:02d}',
                    'pis': f'{100+i:03d}.00000.{10+i:02d}-{i}',
                    'birth_date': date(1990, 1, 1) + timedelta(days=i*365),
                    'gender': 'M' if i % 2 == 0 else 'F',
                    'marital_status': 'solteiro',
                    'email': f'funcionario{i+1}@empresa.com',
                    'phone': f'(11) 9999-{1000+i:04d}',
                    'address': f'Rua Exemplo, {100+i}',
                    'department': 'Geral',
                    'position': 'Funcionário',
                    'base_salary': random.uniform(3000, 8000),
                    'hire_date': date.today() - timedelta(days=random.randint(30, 365)),
                    'status': 'ativo'
                }
            )
            employees.append(employee)
            if emp_created:
                self.stdout.write(f'Funcionário {employee.full_name} criado')

        # Criar períodos de exemplo
        today = date.today()
        periods = []
        
        # Criar um usuário admin se não existir
        admin_user, _ = User.objects.get_or_create(
            username='admin',
            defaults={
                'first_name': 'Admin',
                'last_name': 'Sistema',
                'email': 'admin@empresa.com',
                'is_staff': True,
                'is_superuser': True
            }
        )
        
        for i in range(3):
            start_date = today.replace(day=1) - timedelta(days=30*i)
            end_date = start_date.replace(day=28) if start_date.month == 2 else start_date.replace(day=30)
            payment_date = end_date + timedelta(days=5)
            
            period, created = PayrollPeriod.objects.get_or_create(
                reference_month=start_date.month,
                reference_year=start_date.year,
                defaults={
                    'name': f'Período {start_date.strftime("%m/%Y")}',
                    'start_date': start_date,
                    'end_date': end_date,
                    'payment_date': payment_date,
                    'status': 'aberto' if i == 0 else 'fechado',
                    'description': f'Folha de pagamento referente ao mês {start_date.strftime("%m/%Y")}',
                    'created_by': admin_user
                }
            )
            periods.append(period)
            if created:
                self.stdout.write(f'Período {period.name} criado')

        # Criar cálculos de exemplo
        for period in periods:
            for employee in employees:
                base_salary = float(employee.base_salary) if hasattr(employee, 'base_salary') else random.uniform(3000, 8000)
                gross_amount = base_salary
                net_amount = gross_amount * 0.8  # Simulando descontos
                
                calculation, created = PayrollCalculation.objects.get_or_create(
                    employee=employee,
                    period=period,
                    defaults={
                        'base_salary': base_salary,
                        'gross_amount': gross_amount,
                        'net_amount': net_amount,
                        'status': 'calculado',
                        'calculated_by': admin_user
                    }
                )
                
                if created:
                    # Criar holerite correspondente
                    Payslip.objects.get_or_create(
                        calculation=calculation,
                        defaults={
                            'pdf_file': f'holerites/{employee.employee_code}_{period.name.replace(" ", "_")}.pdf',
                            'generated_by': admin_user
                        }
                    )
                    self.stdout.write(f'Cálculo para {employee.full_name} no {period.name} criado')

        self.stdout.write(self.style.SUCCESS('Dados de exemplo criados com sucesso!'))