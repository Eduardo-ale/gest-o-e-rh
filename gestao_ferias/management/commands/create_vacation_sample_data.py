from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from authentication.models import Employee
from gestao_ferias.models import VacationPeriod, VacationRequest
from datetime import date, timedelta
import random

class Command(BaseCommand):
    help = 'Cria dados de exemplo para gestão de férias'

    def handle(self, *args, **options):
        # Criar usuário admin se não existir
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
        
        # Buscar funcionários existentes ou criar alguns
        employees = list(Employee.objects.all()[:5])
        
        if not employees:
            # Criar funcionários se não existirem
            for i in range(5):
                employee_code = f'FERIAS{i+1:03d}'
                
                employee, emp_created = Employee.objects.get_or_create(
                    employee_code=employee_code,
                    defaults={
                        'full_name': f'Funcionário Férias {i+1}',
                        'cpf': f'{200+i:03d}.000.000-{20+i:02d}',
                        'pis': f'{200+i:03d}.00000.{20+i:02d}-{i}',
                        'birth_date': date(1985, 1, 1) + timedelta(days=i*365),
                        'gender': 'M' if i % 2 == 0 else 'F',
                        'marital_status': 'solteiro',
                        'email': f'funcionario.ferias{i+1}@empresa.com',
                        'phone': f'(11) 8888-{2000+i:04d}',
                        'address': f'Rua das Férias, {200+i}',
                        'department': 'Recursos Humanos',
                        'position': 'Analista',
                        'base_salary': random.uniform(4000, 9000),
                        'hire_date': date.today() - timedelta(days=random.randint(365, 1095)),
                        'status': 'ativo'
                    }
                )
                employees.append(employee)
                if emp_created:
                    self.stdout.write(f'Funcionário {employee.full_name} criado')
        
        # Criar períodos de férias
        today = date.today()
        for employee in employees:
            # Período atual
            period_start = date(today.year, 1, 1)
            period_end = date(today.year, 12, 31)
            expiry_date = period_end + timedelta(days=365)
            
            days_used = random.randint(0, 15)
            
            period, created = VacationPeriod.objects.get_or_create(
                employee=employee,
                reference_date=period_start,
                defaults={
                    'start_date': period_start,
                    'end_date': period_end,
                    'expiry_date': expiry_date,
                    'days_earned': 30,
                    'days_used': days_used,
                    'days_remaining': 30 - days_used,
                    'status': 'ativo'
                }
            )
            
            if created:
                self.stdout.write(f'Período de férias criado para {employee.full_name}')
        
        # Criar solicitações de férias
        status_choices = ['pendente', 'aprovada', 'em_andamento', 'rejeitada']
        
        for i in range(15):  # Criar 15 solicitações
            employee = random.choice(employees)
            start_date = today + timedelta(days=random.randint(1, 180))
            duration = random.randint(5, 30)
            end_date = start_date + timedelta(days=duration)
            
            # Buscar período de férias do funcionário
            try:
                vacation_period = VacationPeriod.objects.get(employee=employee)
            except VacationPeriod.DoesNotExist:
                continue
            
            # Determinar status baseado na data
            if start_date <= today:
                status = 'em_andamento'
            elif start_date <= today + timedelta(days=30):
                status = random.choice(['pendente', 'aprovada'])
            else:
                status = random.choice(['pendente', 'aprovada', 'rejeitada'])
            
            request, created = VacationRequest.objects.get_or_create(
                employee=employee,
                start_date=start_date,
                end_date=end_date,
                defaults={
                    'vacation_period': vacation_period,
                    'days_requested': duration,
                    'status': status,
                    'reason': f'Férias programadas - {duration} dias',
                    'created_by': admin_user
                }
            )
            
            if created:
                self.stdout.write(f'Solicitação de férias criada para {employee.full_name}: {start_date} - {end_date}')
        
        self.stdout.write(self.style.SUCCESS('Dados de exemplo para gestão de férias criados com sucesso!'))