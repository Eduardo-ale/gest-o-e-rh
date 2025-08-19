from decimal import Decimal
from datetime import date, timedelta
from django.utils import timezone
from django.db.models import Sum
from authentication.models import Employee
from .models import VacationPeriod, VacationRequest


class VacationCalculator:
    """Classe para cálculos relacionados a férias"""

    @staticmethod
    def calculate_vacation_entitlement(employee: Employee, reference_date: date = None) -> dict:
        """
        Calcula o direito a férias do funcionário
        
        Args:
            employee: Funcionário
            reference_date: Data de referência (padrão: data atual)
            
        Returns:
            dict: Informações sobre direito a férias
        """
        if reference_date is None:
            reference_date = timezone.now().date()
        
        # Calcular tempo de serviço em meses
        months_worked = VacationCalculator._calculate_months_worked(
            employee.hire_date, 
            reference_date
        )
        
        # Calcular períodos aquisitivos completos
        complete_periods = months_worked // 12
        
        # Calcular dias de férias baseado no tempo trabalhado
        if months_worked < 12:
            # Férias proporcionais para o primeiro ano
            days_earned = (months_worked * 30) // 12
        else:
            # 30 dias para cada período completo
            days_earned = 30
        
        # Verificar faltas não justificadas (simplificado)
        # Em uma implementação real, isso viria de um módulo de frequência
        unjustified_absences = 0  # Placeholder
        
        # Reduzir dias baseado em faltas
        if unjustified_absences > 32:
            days_earned = 0
        elif unjustified_absences > 23:
            days_earned = 18
        elif unjustified_absences > 14:
            days_earned = 24
        elif unjustified_absences > 5:
            days_earned = 27
        
        return {
            'months_worked': months_worked,
            'complete_periods': complete_periods,
            'days_earned': days_earned,
            'unjustified_absences': unjustified_absences,
            'reference_date': reference_date
        }

    @staticmethod
    def calculate_vacation_pay(employee: Employee, days: int, reference_salary: Decimal = None) -> dict:
        """
        Calcula o valor das férias
        
        Args:
            employee: Funcionário
            days: Número de dias de férias
            reference_salary: Salário de referência (padrão: salário base atual)
            
        Returns:
            dict: Valores calculados das férias
        """
        if reference_salary is None:
            reference_salary = employee.base_salary
        
        # Calcular valor proporcional das férias
        daily_salary = reference_salary / 30
        vacation_pay = daily_salary * days
        
        # Calcular 1/3 constitucional
        one_third_bonus = vacation_pay / 3
        
        # Valor total
        total_amount = vacation_pay + one_third_bonus
        
        # Calcular descontos (INSS, IR) - simplificado
        inss_discount = VacationCalculator._calculate_inss(total_amount)
        ir_discount = VacationCalculator._calculate_ir(total_amount - inss_discount)
        
        net_amount = total_amount - inss_discount - ir_discount
        
        return {
            'reference_salary': reference_salary,
            'daily_salary': daily_salary,
            'days': days,
            'vacation_pay': vacation_pay,
            'one_third_bonus': one_third_bonus,
            'gross_amount': total_amount,
            'inss_discount': inss_discount,
            'ir_discount': ir_discount,
            'net_amount': net_amount
        }

    @staticmethod
    def calculate_advance_thirteenth(employee: Employee, vacation_days: int) -> Decimal:
        """
        Calcula o adiantamento do 13º salário nas férias
        
        Args:
            employee: Funcionário
            vacation_days: Dias de férias
            
        Returns:
            Decimal: Valor do adiantamento
        """
        # Adiantamento é 50% do 13º salário
        thirteenth_salary = employee.base_salary
        advance_amount = thirteenth_salary / 2
        
        return advance_amount

    @staticmethod
    def check_vacation_availability(employee: Employee, start_date: date, days: int) -> dict:
        """
        Verifica disponibilidade de férias para o período solicitado
        
        Args:
            employee: Funcionário
            start_date: Data de início das férias
            days: Número de dias solicitados
            
        Returns:
            dict: Informações sobre disponibilidade
        """
        # Encontrar período aquisitivo adequado
        available_periods = VacationPeriod.objects.filter(
            employee=employee,
            status__in=['ativo', 'parcial'],
            days_remaining__gte=days
        ).order_by('reference_date')
        
        if not available_periods.exists():
            return {
                'available': False,
                'reason': 'Não há dias de férias suficientes disponíveis',
                'available_days': VacationPeriod.objects.filter(
                    employee=employee,
                    status__in=['ativo', 'parcial']
                ).aggregate(total=Sum('days_remaining'))['total'] or 0
            }
        
        # Verificar conflitos com outras solicitações
        end_date = VacationCalculator._calculate_end_date(start_date, days)
        
        conflicting_requests = VacationRequest.objects.filter(
            employee=employee,
            status__in=['aprovada', 'em_andamento'],
            start_date__lte=end_date,
            end_date__gte=start_date
        )
        
        if conflicting_requests.exists():
            return {
                'available': False,
                'reason': 'Há conflito com férias já aprovadas',
                'conflicting_requests': list(conflicting_requests.values(
                    'start_date', 'end_date', 'status'
                ))
            }
        
        # Verificar se não está muito próximo da data de vencimento
        selected_period = available_periods.first()
        days_until_expiry = (selected_period.expiry_date - start_date).days
        
        if days_until_expiry < 30:
            return {
                'available': True,
                'warning': f'Férias próximas do vencimento ({selected_period.expiry_date})',
                'period': selected_period,
                'days_until_expiry': days_until_expiry
            }
        
        return {
            'available': True,
            'period': selected_period,
            'days_until_expiry': days_until_expiry
        }

    @staticmethod
    def create_vacation_periods_for_employee(employee: Employee) -> list:
        """
        Cria períodos aquisitivos de férias para um funcionário
        
        Args:
            employee: Funcionário
            
        Returns:
            list: Lista de períodos criados
        """
        periods = []
        current_date = employee.hire_date
        today = timezone.now().date()
        
        while current_date <= today:
            # Calcular período aquisitivo (12 meses)
            period_start = current_date
            period_end = current_date + timedelta(days=365)
            
            # Data de vencimento (23 meses após início do período)
            expiry_date = period_start + timedelta(days=23*30)  # Aproximadamente 23 meses
            
            # Verificar se o período já existe
            existing_period = VacationPeriod.objects.filter(
                employee=employee,
                reference_date=period_start
            ).first()
            
            if not existing_period:
                # Calcular dias adquiridos baseado no tempo trabalhado
                entitlement = VacationCalculator.calculate_vacation_entitlement(
                    employee, period_end
                )
                
                period = VacationPeriod.objects.create(
                    employee=employee,
                    reference_date=period_start,
                    start_date=period_start,
                    end_date=period_end,
                    days_earned=entitlement['days_earned'],
                    expiry_date=expiry_date
                )
                periods.append(period)
            
            # Próximo período (1 ano depois)
            current_date = period_end + timedelta(days=1)
        
        return periods

    @staticmethod
    def _calculate_months_worked(start_date: date, end_date: date) -> int:
        """Calcula meses trabalhados entre duas datas"""
        months = (end_date.year - start_date.year) * 12
        months += end_date.month - start_date.month
        
        # Ajustar se o dia final é menor que o inicial
        if end_date.day < start_date.day:
            months -= 1
        
        return max(0, months)

    @staticmethod
    def _calculate_end_date(start_date: date, days: int) -> date:
        """Calcula data final considerando apenas dias úteis"""
        current_date = start_date
        days_counted = 0
        
        while days_counted < days:
            if current_date.weekday() < 5:  # Segunda a sexta
                days_counted += 1
            if days_counted < days:
                current_date += timedelta(days=1)
        
        return current_date

    @staticmethod
    def _calculate_inss(amount: Decimal) -> Decimal:
        """Calcula desconto do INSS (simplificado)"""
        # Tabela INSS 2024 (simplificada)
        if amount <= Decimal('1412.00'):
            return amount * Decimal('0.075')
        elif amount <= Decimal('2666.68'):
            return amount * Decimal('0.09')
        elif amount <= Decimal('4000.03'):
            return amount * Decimal('0.12')
        else:
            return amount * Decimal('0.14')

    @staticmethod
    def _calculate_ir(amount: Decimal) -> Decimal:
        """Calcula desconto do Imposto de Renda (simplificado)"""
        # Tabela IR 2024 (simplificada)
        if amount <= Decimal('2112.00'):
            return Decimal('0.00')
        elif amount <= Decimal('2826.65'):
            return (amount * Decimal('0.075')) - Decimal('158.40')
        elif amount <= Decimal('3751.05'):
            return (amount * Decimal('0.15')) - Decimal('370.40')
        elif amount <= Decimal('4664.68'):
            return (amount * Decimal('0.225')) - Decimal('651.73')
        else:
            return (amount * Decimal('0.275')) - Decimal('884.96')