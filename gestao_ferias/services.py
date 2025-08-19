from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.contrib.auth.models import User
from datetime import date, timedelta
from decimal import Decimal
from authentication.models import Employee
from .models import (
    VacationPeriod, VacationRequest, VacationApproval, 
    CollectiveVacation, VacationNotification
)
from .calculators import VacationCalculator


class VacationService:
    """Serviço principal para gestão de férias"""

    @staticmethod
    def create_vacation_request(
        employee: Employee = None,
        employee_id: str = None,
        start_date: date = None,
        days_requested: int = None,
        request_type: str = 'individual',
        reason: str = '',
        advance_payment: bool = False,
        created_by: User = None
    ) -> VacationRequest:
        """
        Cria uma nova solicitação de férias
        
        Args:
            employee: Funcionário (ou employee_id)
            employee_id: ID do funcionário
            start_date: Data de início
            days_requested: Dias solicitados
            request_type: Tipo de solicitação
            reason: Motivo
            advance_payment: Solicitar adiantamento 13º
            created_by: Usuário que criou
            
        Returns:
            VacationRequest: Solicitação criada
        """
        with transaction.atomic():
            # Resolver funcionário se foi passado ID
            if employee is None and employee_id:
                employee = Employee.objects.get(id=employee_id)
            # Verificar disponibilidade
            availability = VacationCalculator.check_vacation_availability(
                employee, start_date, days_requested
            )
            
            if not availability['available']:
                raise ValidationError(availability['reason'])
            
            # Calcular data final
            end_date = VacationCalculator._calculate_end_date(start_date, days_requested)
            
            # Encontrar período adequado
            vacation_period = availability['period']
            
            # Calcular adiantamento se solicitado
            advance_amount = Decimal('0.00')
            if advance_payment:
                advance_amount = VacationCalculator.calculate_advance_thirteenth(
                    employee, days_requested
                )
            
            # Criar solicitação
            vacation_request = VacationRequest.objects.create(
                employee=employee,
                vacation_period=vacation_period,
                start_date=start_date,
                end_date=end_date,
                days_requested=days_requested,
                request_type=request_type,
                reason=reason,
                advance_payment=advance_payment,
                advance_amount=advance_amount,
                created_by=created_by
            )
            
            # Criar notificações
            VacationService._create_request_notifications(vacation_request)
            
            return vacation_request

    @staticmethod
    def approve_vacation_request(
        vacation_request: VacationRequest,
        approved_by: User,
        comments: str = '',
        approved_start_date: date = None,
        approved_end_date: date = None,
        approved_days: int = None
    ) -> VacationApproval:
        """
        Aprova uma solicitação de férias
        
        Args:
            vacation_request: Solicitação a ser aprovada
            approved_by: Usuário que aprovou
            comments: Comentários
            approved_start_date: Data início aprovada (opcional)
            approved_end_date: Data fim aprovada (opcional)
            approved_days: Dias aprovados (opcional)
            
        Returns:
            VacationApproval: Aprovação criada
        """
        with transaction.atomic():
            # Verificar se pode ser aprovada
            if not vacation_request.can_be_approved:
                raise ValidationError('Solicitação não pode ser aprovada no estado atual')
            
            # Usar datas originais se não especificadas
            if approved_start_date is None:
                approved_start_date = vacation_request.start_date
            if approved_end_date is None:
                approved_end_date = vacation_request.end_date
            if approved_days is None:
                approved_days = vacation_request.days_requested
            
            # Calcular valores das férias
            vacation_calc = VacationCalculator.calculate_vacation_pay(
                vacation_request.employee, approved_days
            )
            
            # Criar aprovação
            approval = VacationApproval.objects.create(
                vacation_request=vacation_request,
                approved_by=approved_by,
                action='aprovada',
                comments=comments,
                approved_start_date=approved_start_date,
                approved_end_date=approved_end_date,
                approved_days=approved_days,
                vacation_pay=vacation_calc['vacation_pay'],
                one_third_bonus=vacation_calc['one_third_bonus'],
                total_amount=vacation_calc['gross_amount']
            )
            
            # Atualizar período de férias
            vacation_period = vacation_request.vacation_period
            vacation_period.days_used += approved_days
            vacation_period.save()
            
            # Criar notificações
            VacationService._create_approval_notifications(approval)
            
            return approval

    @staticmethod
    def reject_vacation_request(
        vacation_request: VacationRequest,
        rejected_by: User,
        comments: str = ''
    ) -> VacationApproval:
        """
        Rejeita uma solicitação de férias
        
        Args:
            vacation_request: Solicitação a ser rejeitada
            rejected_by: Usuário que rejeitou
            comments: Comentários
            
        Returns:
            VacationApproval: Rejeição criada
        """
        with transaction.atomic():
            # Criar rejeição
            rejection = VacationApproval.objects.create(
                vacation_request=vacation_request,
                approved_by=rejected_by,
                action='rejeitada',
                comments=comments
            )
            
            # Criar notificações
            VacationService._create_rejection_notifications(rejection)
            
            return rejection

    @staticmethod
    def cancel_vacation_request(
        vacation_request: VacationRequest,
        cancelled_by: User,
        comments: str = ''
    ) -> VacationApproval:
        """
        Cancela uma solicitação de férias
        
        Args:
            vacation_request: Solicitação a ser cancelada
            cancelled_by: Usuário que cancelou
            comments: Comentários
            
        Returns:
            VacationApproval: Cancelamento criado
        """
        with transaction.atomic():
            # Se já foi aprovada, devolver dias ao período
            if vacation_request.status == 'aprovada' and hasattr(vacation_request, 'approval'):
                vacation_period = vacation_request.vacation_period
                vacation_period.days_used -= vacation_request.approval.approved_days or vacation_request.days_requested
                vacation_period.save()
                
                # Atualizar aprovação existente
                approval = vacation_request.approval
                approval.action = 'cancelada'
                approval.comments = comments
                approval.save()
                
                cancellation = approval
            else:
                # Criar novo cancelamento se não havia aprovação
                cancellation = VacationApproval.objects.create(
                    vacation_request=vacation_request,
                    approved_by=cancelled_by,
                    action='cancelada',
                    comments=comments
                )
            
            # Criar notificações
            VacationService._create_cancellation_notifications(cancellation)
            
            return cancellation

    @staticmethod
    def create_collective_vacation(
        name: str,
        start_date: date,
        end_date: date,
        department: str = '',
        description: str = '',
        created_by: User = None
    ) -> CollectiveVacation:
        """
        Cria férias coletivas
        
        Args:
            name: Nome das férias coletivas
            start_date: Data de início
            end_date: Data de fim
            department: Departamento (opcional, se vazio aplica a todos)
            description: Descrição
            created_by: Usuário que criou
            
        Returns:
            CollectiveVacation: Férias coletivas criadas
        """
        with transaction.atomic():
            # Calcular dias úteis
            days_count = VacationCalculator._calculate_business_days_between_dates(
                start_date, end_date
            )
            
            # Criar férias coletivas
            collective_vacation = CollectiveVacation.objects.create(
                name=name,
                description=description,
                start_date=start_date,
                end_date=end_date,
                days_count=days_count,
                department=department,
                created_by=created_by
            )
            
            # Criar solicitações automáticas para funcionários afetados
            VacationService._create_collective_requests(collective_vacation)
            
            return collective_vacation

    @staticmethod
    def process_expired_vacations():
        """
        Processa férias vencidas e cria notificações
        """
        today = timezone.now().date()
        
        # Encontrar períodos vencidos
        expired_periods = VacationPeriod.objects.filter(
            expiry_date__lt=today,
            status__in=['ativo', 'parcial']
        )
        
        for period in expired_periods:
            period.status = 'vencido'
            period.save()
            
            # Criar notificação de vencimento
            VacationService._create_expiry_notification(period)

    @staticmethod
    def send_vacation_reminders():
        """
        Envia lembretes de férias próximas do vencimento
        """
        today = timezone.now().date()
        reminder_date = today + timedelta(days=60)  # 60 dias antes do vencimento
        
        periods_near_expiry = VacationPeriod.objects.filter(
            expiry_date__lte=reminder_date,
            expiry_date__gt=today,
            status__in=['ativo', 'parcial'],
            days_remaining__gt=0
        )
        
        for period in periods_near_expiry:
            VacationService._create_reminder_notification(period)

    @staticmethod
    def get_employee_vacation_summary(employee: Employee) -> dict:
        """
        Retorna resumo das férias do funcionário
        
        Args:
            employee: Funcionário
            
        Returns:
            dict: Resumo das férias
        """
        periods = VacationPeriod.objects.filter(employee=employee).order_by('-reference_date')
        requests = VacationRequest.objects.filter(employee=employee).order_by('-created_at')
        
        # Calcular totais
        total_days_earned = sum(p.days_earned for p in periods)
        total_days_used = sum(p.days_used for p in periods)
        total_days_remaining = sum(p.days_remaining for p in periods if p.status in ['ativo', 'parcial'])
        
        # Próximas férias
        next_vacation = requests.filter(
            status__in=['aprovada', 'em_andamento'],
            start_date__gte=timezone.now().date()
        ).first()
        
        # Períodos próximos do vencimento
        expiring_soon = periods.filter(
            expiry_date__lte=timezone.now().date() + timedelta(days=90),
            status__in=['ativo', 'parcial'],
            days_remaining__gt=0
        )
        
        return {
            'employee': employee,
            'periods': periods,
            'requests': requests,
            'total_days_earned': total_days_earned,
            'total_days_used': total_days_used,
            'total_days_remaining': total_days_remaining,
            'next_vacation': next_vacation,
            'expiring_soon': expiring_soon,
            'can_request_vacation': total_days_remaining > 0
        }

    @staticmethod
    def _create_request_notifications(vacation_request: VacationRequest):
        """Cria notificações para nova solicitação"""
        # Notificar gestores de RH
        rh_users = User.objects.filter(
            profile__profile_type__in=['rh', 'admin'],
            is_active=True
        )
        
        for user in rh_users:
            VacationNotification.objects.create(
                vacation_request=vacation_request,
                recipient=user,
                notification_type='solicitacao',
                title=f'Nova solicitação de férias - {vacation_request.employee.full_name}',
                message=f'O funcionário {vacation_request.employee.full_name} solicitou férias de {vacation_request.start_date} a {vacation_request.end_date} ({vacation_request.days_requested} dias).'
            )

    @staticmethod
    def _create_approval_notifications(approval: VacationApproval):
        """Cria notificações para aprovação"""
        # Notificar funcionário
        if approval.vacation_request.employee.user_profile:
            VacationNotification.objects.create(
                vacation_request=approval.vacation_request,
                recipient=approval.vacation_request.employee.user_profile.user,
                notification_type='aprovacao',
                title='Férias aprovadas',
                message=f'Suas férias de {approval.approved_start_date} a {approval.approved_end_date} foram aprovadas.'
            )

    @staticmethod
    def _create_rejection_notifications(rejection: VacationApproval):
        """Cria notificações para rejeição"""
        # Notificar funcionário
        if rejection.vacation_request.employee.user_profile:
            VacationNotification.objects.create(
                vacation_request=rejection.vacation_request,
                recipient=rejection.vacation_request.employee.user_profile.user,
                notification_type='rejeicao',
                title='Férias rejeitadas',
                message=f'Sua solicitação de férias foi rejeitada. Motivo: {rejection.comments}'
            )

    @staticmethod
    def _create_cancellation_notifications(cancellation: VacationApproval):
        """Cria notificações para cancelamento"""
        # Notificar funcionário
        if cancellation.vacation_request.employee.user_profile:
            VacationNotification.objects.create(
                vacation_request=cancellation.vacation_request,
                recipient=cancellation.vacation_request.employee.user_profile.user,
                notification_type='cancelamento',
                title='Férias canceladas',
                message=f'Suas férias foram canceladas. Motivo: {cancellation.comments}'
            )

    @staticmethod
    def _create_expiry_notification(period: VacationPeriod):
        """Cria notificação de vencimento"""
        if period.employee.user_profile and period.employee.user_profile.user:
            VacationNotification.objects.create(
                recipient=period.employee.user_profile.user,
                notification_type='vencimento',
                title='Férias vencidas',
                message=f'Seu período de férias de {period.reference_date.year} venceu em {period.expiry_date}. Você perdeu {period.days_remaining} dias de férias.'
            )

    @staticmethod
    def _create_reminder_notification(period: VacationPeriod):
        """Cria notificação de lembrete"""
        if period.employee.user_profile and period.employee.user_profile.user:
            days_until_expiry = (period.expiry_date - timezone.now().date()).days
            VacationNotification.objects.create(
                recipient=period.employee.user_profile.user,
                notification_type='lembrete',
                title='Férias próximas do vencimento',
                message=f'Suas férias de {period.reference_date.year} vencem em {days_until_expiry} dias ({period.expiry_date}). Você tem {period.days_remaining} dias disponíveis.'
            )

    @staticmethod
    def _create_collective_requests(collective_vacation: CollectiveVacation):
        """Cria solicitações automáticas para férias coletivas"""
        # Filtrar funcionários afetados
        if collective_vacation.department:
            employees = Employee.objects.filter(
                department=collective_vacation.department,
                status='ativo'
            )
        else:
            employees = Employee.objects.filter(status='ativo')
        
        for employee in employees:
            try:
                VacationService.create_vacation_request(
                    employee=employee,
                    start_date=collective_vacation.start_date,
                    days_requested=collective_vacation.days_count,
                    request_type='coletiva',
                    reason=f'Férias coletivas: {collective_vacation.name}',
                    created_by=collective_vacation.created_by
                )
            except ValidationError:
                # Log erro mas continua com outros funcionários
                continue


# Adicionar método auxiliar ao VacationCalculator
def _calculate_business_days_between_dates(start_date: date, end_date: date) -> int:
    """Calcula dias úteis entre duas datas"""
    current_date = start_date
    business_days = 0
    
    while current_date <= end_date:
        if current_date.weekday() < 5:  # Segunda a sexta
            business_days += 1
        current_date += timedelta(days=1)
    
    return business_days

# Adicionar método ao VacationCalculator
VacationCalculator._calculate_business_days_between_dates = _calculate_business_days_between_dates