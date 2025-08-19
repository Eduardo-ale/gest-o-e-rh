"""
Views web para o módulo de gestão de férias
"""
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from .models import VacationPeriod, VacationRequest, VacationApproval
from django.db.models import Count, Q
from datetime import date, datetime, timedelta


@login_required
def ferias_dashboard(request):
    """Dashboard de gestão de férias"""
    today = date.today()
    
    # Estatísticas básicas
    stats = {
        'pending_requests': VacationRequest.objects.filter(
            status='pendente'
        ).count(),
        'approved_requests': VacationRequest.objects.filter(
            status='aprovada',
            start_date__gte=today
        ).count(),
        'employees_on_vacation': VacationRequest.objects.filter(
            status='em_andamento',
            start_date__lte=today,
            end_date__gte=today
        ).count(),
        'expiring_periods': VacationPeriod.objects.filter(
            expiry_date__lte=today + timedelta(days=90),
            expiry_date__gte=today
        ).count()
    }
    
    # Solicitações recentes
    recent_requests = VacationRequest.objects.all().select_related(
        'employee'
    ).order_by('-created_at')[:10]
    
    # Períodos próximos do vencimento
    expiring_periods = VacationPeriod.objects.filter(
        expiry_date__lte=today + timedelta(days=90),
        expiry_date__gte=today
    ).select_related('employee').order_by('expiry_date')[:10]
    
    context = {
        'stats': stats,
        'recent_requests': recent_requests,
        'expiring_periods': expiring_periods
    }
    
    return render(request, 'gestao_ferias/dashboard.html', context)


@login_required
def vacation_requests(request):
    """Lista completa de solicitações de férias com funcionalidades avançadas"""
    from django.core.paginator import Paginator
    from django.db.models import Q, Count, Sum, Avg
    from django.utils import timezone
    from datetime import datetime, timedelta
    from authentication.models import Employee
    
    # Filtros
    status_filter = request.GET.get('status')
    employee_filter = request.GET.get('employee')
    department_filter = request.GET.get('department')
    year_filter = request.GET.get('year')
    month_filter = request.GET.get('month')
    search_filter = request.GET.get('search')
    
    # Query base
    requests_query = VacationRequest.objects.all().select_related('employee')
    
    # Aplicar filtros
    if status_filter:
        requests_query = requests_query.filter(status=status_filter)
    
    if employee_filter:
        requests_query = requests_query.filter(employee_id=employee_filter)
    
    if department_filter:
        requests_query = requests_query.filter(employee__department__icontains=department_filter)
    
    if year_filter:
        try:
            year = int(year_filter)
            requests_query = requests_query.filter(start_date__year=year)
        except ValueError:
            pass
    
    if month_filter:
        try:
            month = int(month_filter)
            requests_query = requests_query.filter(start_date__month=month)
        except ValueError:
            pass
    
    if search_filter:
        requests_query = requests_query.filter(
            Q(employee__full_name__icontains=search_filter) |
            Q(employee__employee_code__icontains=search_filter) |
            Q(reason__icontains=search_filter)
        )
    
    # Ordenação
    requests_query = requests_query.order_by('-created_at')
    
    # Paginação
    paginator = Paginator(requests_query, 20)  # 20 solicitações por página
    page_number = request.GET.get('page')
    requests_page = paginator.get_page(page_number)
    
    # Preparar dados das solicitações
    requests_data = []
    for req in requests_page:
        # Calcular duração em dias úteis
        duration_days = (req.end_date - req.start_date).days + 1 if req.end_date and req.start_date else req.days_requested
        
        # Status amigável e cores
        status_colors = {
            'pendente': 'warning',
            'aprovada': 'success',
            'rejeitada': 'danger',
            'cancelada': 'secondary',
            'em_andamento': 'info',
            'finalizada': 'primary'
        }
        
        status_names = {
            'pendente': 'Pendente',
            'aprovada': 'Aprovada',
            'rejeitada': 'Rejeitada',
            'cancelada': 'Cancelada',
            'em_andamento': 'Em Andamento',
            'finalizada': 'Finalizada'
        }
        
        # Verificar se está próxima do início
        days_until_start = None
        if req.start_date:
            days_until_start = (req.start_date - timezone.now().date()).days
        
        requests_data.append({
            'id': req.id,
            'employee_name': req.employee.full_name,
            'employee_code': req.employee.employee_code,
            'employee_department': req.employee.department,
            'employee_position': req.employee.position,
            'start_date': req.start_date,
            'end_date': req.end_date,
            'days_requested': req.days_requested,
            'duration_days': duration_days,
            'request_type': req.request_type,
            'reason': req.reason,
            'advance_payment': req.advance_payment,
            'status': status_names.get(req.status, req.status),
            'status_key': req.status,
            'status_color': status_colors.get(req.status, 'secondary'),
            'created_at': req.created_at,
            'days_until_start': days_until_start,
            'is_urgent': days_until_start is not None and days_until_start <= 7 and req.status == 'pendente',
            'can_approve': req.status == 'pendente',
            'can_cancel': req.status in ['pendente', 'aprovada']
        })
    
    # Estatísticas gerais
    all_requests = VacationRequest.objects.all()
    current_month = timezone.now().date().replace(day=1)
    
    stats = {
        'total_requests': all_requests.count(),
        'pending_requests': all_requests.filter(status='pendente').count(),
        'approved_requests': all_requests.filter(status='aprovada').count(),
        'rejected_requests': all_requests.filter(status='rejeitada').count(),
        'this_month_requests': all_requests.filter(
            created_at__gte=current_month
        ).count(),
        'employees_on_vacation': all_requests.filter(
            status='em_andamento',
            start_date__lte=timezone.now().date(),
            end_date__gte=timezone.now().date()
        ).count(),
        'urgent_requests': all_requests.filter(
            status='pendente',
            start_date__lte=timezone.now().date() + timedelta(days=7),
            start_date__gte=timezone.now().date()
        ).count()
    }
    
    # Funcionários para filtro
    employees = Employee.objects.filter(
        vacation_requests__isnull=False
    ).distinct().order_by('full_name')
    
    # Departamentos únicos
    departments = list(
        Employee.objects.filter(
            vacation_requests__isnull=False
        ).values_list('department', flat=True).distinct()
    )
    
    # Anos disponíveis
    years = list(
        VacationRequest.objects.dates('start_date', 'year', order='DESC').values_list('start_date__year', flat=True)
    )
    
    # Meses para filtro
    months = [
        (1, 'Janeiro'), (2, 'Fevereiro'), (3, 'Março'), (4, 'Abril'),
        (5, 'Maio'), (6, 'Junho'), (7, 'Julho'), (8, 'Agosto'),
        (9, 'Setembro'), (10, 'Outubro'), (11, 'Novembro'), (12, 'Dezembro')
    ]
    
    # Status para filtro
    status_choices = [
        ('pendente', 'Pendente'),
        ('aprovada', 'Aprovada'),
        ('rejeitada', 'Rejeitada'),
        ('cancelada', 'Cancelada'),
        ('em_andamento', 'Em Andamento'),
        ('finalizada', 'Finalizada')
    ]
    
    context = {
        'requests': requests_data,
        'requests_page': requests_page,
        'stats': stats,
        'employees': employees,
        'departments': departments,
        'years': years,
        'months': months,
        'status_choices': status_choices,
        'current_filters': {
            'status': status_filter,
            'employee': employee_filter,
            'department': department_filter,
            'year': year_filter,
            'month': month_filter,
            'search': search_filter
        }
    }
    
    return render(request, 'gestao_ferias/requests_simple.html', context)


@login_required
def vacation_calendar(request):
    """Calendário de férias com visualização mensal e anual"""
    from django.utils import timezone
    from datetime import datetime, timedelta
    import calendar
    from django.db.models import Q
    
    # Obter parâmetros da URL
    year = request.GET.get('year')
    month = request.GET.get('month')
    view_type = request.GET.get('view', 'month')  # month, year, list
    
    # Data atual
    today = timezone.now().date()
    
    # Definir ano e mês padrão
    if not year:
        year = today.year
    else:
        year = int(year)
    
    if not month:
        month = today.month
    else:
        month = int(month)
    
    # Calcular período baseado na visualização
    if view_type == 'month':
        # Visualização mensal
        start_date = date(year, month, 1)
        if month == 12:
            end_date = date(year + 1, 1, 1) - timedelta(days=1)
        else:
            end_date = date(year, month + 1, 1) - timedelta(days=1)
        
        # Gerar calendário do mês
        cal = calendar.monthcalendar(year, month)
        
        # Nomes dos meses em português
        month_names_pt = {
            1: 'Janeiro', 2: 'Fevereiro', 3: 'Março', 4: 'Abril',
            5: 'Maio', 6: 'Junho', 7: 'Julho', 8: 'Agosto',
            9: 'Setembro', 10: 'Outubro', 11: 'Novembro', 12: 'Dezembro'
        }
        month_name = month_names_pt[month]
        
    elif view_type == 'year':
        # Visualização anual
        start_date = date(year, 1, 1)
        end_date = date(year, 12, 31)
        cal = None
        month_name = None
        
    else:  # list view
        # Visualização em lista (próximos 6 meses)
        start_date = today
        end_date = today + timedelta(days=180)
        cal = None
        month_name = None
    
    # Buscar férias no período
    vacation_requests = VacationRequest.objects.filter(
        Q(start_date__lte=end_date) & Q(end_date__gte=start_date),
        status__in=['aprovada', 'em_andamento', 'finalizada']
    ).select_related('employee').order_by('start_date')
    
    # Função para converter número do mês para nome em português
    def get_month_name_pt(month_num):
        month_names_pt = {
            1: 'Janeiro', 2: 'Fevereiro', 3: 'Março', 4: 'Abril',
            5: 'Maio', 6: 'Junho', 7: 'Julho', 8: 'Agosto',
            9: 'Setembro', 10: 'Outubro', 11: 'Novembro', 12: 'Dezembro'
        }
        return month_names_pt.get(month_num, f'Mês {month_num}')
    
    # Organizar férias por data para o calendário
    vacation_by_date = {}
    vacation_list = []
    
    for vacation in vacation_requests:
        # Adicionar à lista
        duration = (vacation.end_date - vacation.start_date).days + 1
        vacation_data = {
            'id': vacation.id,
            'employee_name': vacation.employee.full_name,
            'employee_code': vacation.employee.employee_code,
            'employee_department': vacation.employee.department,
            'start_date': vacation.start_date,
            'end_date': vacation.end_date,
            'duration': duration,
            'status': vacation.get_status_display(),
            'status_key': vacation.status,
            'request_type': vacation.get_request_type_display(),
            'is_current': vacation.start_date <= today <= vacation.end_date,
            'is_upcoming': vacation.start_date > today,
            'days_until_start': (vacation.start_date - today).days if vacation.start_date > today else 0,
        }
        vacation_list.append(vacation_data)
        
        # Organizar por data para o calendário mensal
        if view_type == 'month':
            current_date = vacation.start_date
            while current_date <= vacation.end_date:
                if start_date <= current_date <= end_date:
                    if current_date not in vacation_by_date:
                        vacation_by_date[current_date] = []
                    vacation_by_date[current_date].append(vacation_data)
                current_date += timedelta(days=1)
    
    # Estatísticas
    stats = {
        'total_vacations': len(vacation_list),
        'current_vacations': len([v for v in vacation_list if v['is_current']]),
        'upcoming_vacations': len([v for v in vacation_list if v['is_upcoming']]),
        'employees_on_vacation': len(set([v['employee_name'] for v in vacation_list if v['is_current']])),
        'total_days': sum([v['duration'] for v in vacation_list]),
    }
    
    # Navegação de mês/ano
    prev_month = month - 1 if month > 1 else 12
    prev_year = year if month > 1 else year - 1
    next_month = month + 1 if month < 12 else 1
    next_year = year if month < 12 else year + 1
    
    # Departamentos específicos da empresa
    departments = [
        'Médicos',
        'Enfermeiros', 
        'TARMS',
        'TARMS Urgência',
        'T.I',
        'Gestores',
        'Administrativo'
    ]
    
    # Filtro por departamento
    department_filter = request.GET.get('department')
    if department_filter:
        vacation_list = [v for v in vacation_list if v['employee_department'] == department_filter]
        # Recalcular vacation_by_date se necessário
        if view_type == 'month':
            vacation_by_date = {}
            for vacation_data in vacation_list:
                current_date = vacation_data['start_date']
                while current_date <= vacation_data['end_date']:
                    if start_date <= current_date <= end_date:
                        if current_date not in vacation_by_date:
                            vacation_by_date[current_date] = []
                        vacation_by_date[current_date].append(vacation_data)
                    current_date += timedelta(days=1)
    
    context = {
        'vacation_requests': vacation_list,
        'vacation_by_date': vacation_by_date,
        'calendar': cal,
        'year': year,
        'month': month,
        'month_name': month_name,
        'today': today,
        'view_type': view_type,
        'stats': stats,
        'prev_month': prev_month,
        'prev_year': prev_year,
        'next_month': next_month,
        'next_year': next_year,
        'departments': departments,
        'current_department': department_filter,
        'start_date': start_date,
        'end_date': end_date,
        'get_month_name_pt': get_month_name_pt,
    }
    
    return render(request, 'gestao_ferias/calendar.html', context)


@login_required
def vacation_request_detail(request, request_id):
    """Visualizar detalhes de uma solicitação de férias"""
    from django.shortcuts import get_object_or_404
    from django.http import JsonResponse
    
    try:
        vacation_request = get_object_or_404(
            VacationRequest.objects.select_related('employee', 'vacation_period'),
            id=request_id
        )
        
        # Preparar dados para resposta
        data = {
            'id': str(vacation_request.id),
            'employee': {
                'name': vacation_request.employee.full_name,
                'code': vacation_request.employee.employee_code,
                'department': vacation_request.employee.department,
                'position': vacation_request.employee.position,
                'email': vacation_request.employee.email,
                'phone': vacation_request.employee.phone,
            },
            'period': {
                'start_date': vacation_request.start_date.strftime('%d/%m/%Y'),
                'end_date': vacation_request.end_date.strftime('%d/%m/%Y'),
                'days_requested': vacation_request.days_requested,
            },
            'vacation_period': {
                'reference_year': vacation_request.vacation_period.reference_date.year,
                'days_earned': vacation_request.vacation_period.days_earned,
                'days_used': vacation_request.vacation_period.days_used,
                'days_remaining': vacation_request.vacation_period.days_remaining,
                'expiry_date': vacation_request.vacation_period.expiry_date.strftime('%d/%m/%Y'),
            },
            'request_details': {
                'type': vacation_request.get_request_type_display(),
                'reason': vacation_request.reason,
                'advance_payment': vacation_request.advance_payment,
                'advance_amount': float(vacation_request.advance_amount),
                'status': vacation_request.get_status_display(),
                'status_key': vacation_request.status,
                'created_at': vacation_request.created_at.strftime('%d/%m/%Y %H:%M'),
                'created_by': vacation_request.created_by.get_full_name() if vacation_request.created_by else 'Sistema',
            },
            'can_approve': vacation_request.can_be_approved,
            'can_cancel': vacation_request.status in ['pendente', 'aprovada'],
        }
        
        # Adicionar informações de aprovação se existir
        if hasattr(vacation_request, 'approval'):
            approval = vacation_request.approval
            data['approval'] = {
                'action': approval.get_action_display(),
                'approved_by': approval.approved_by.get_full_name() if approval.approved_by else 'N/A',
                'comments': approval.comments,
                'approved_at': approval.approved_at.strftime('%d/%m/%Y %H:%M'),
                'vacation_pay': float(approval.vacation_pay),
                'one_third_bonus': float(approval.one_third_bonus),
                'total_amount': float(approval.total_amount),
            }
        
        return JsonResponse({
            'success': True,
            'data': data
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Erro ao carregar detalhes: {str(e)}'
        }, status=500)


@login_required
def approve_vacation_request(request, request_id):
    """Aprovar uma solicitação de férias"""
    from django.shortcuts import get_object_or_404
    from django.http import JsonResponse
    from django.db import transaction
    from decimal import Decimal
    import json
    
    if request.method != 'POST':
        return JsonResponse({
            'success': False,
            'message': 'Método não permitido'
        }, status=405)
    
    try:
        with transaction.atomic():
            vacation_request = get_object_or_404(
                VacationRequest.objects.select_related('employee', 'vacation_period'),
                id=request_id
            )
            
            # Verificar se pode ser aprovada
            if not vacation_request.can_be_approved:
                return JsonResponse({
                    'success': False,
                    'message': 'Esta solicitação não pode ser aprovada no momento.'
                })
            
            # Obter dados do POST (se houver)
            data = {}
            if request.content_type == 'application/json':
                data = json.loads(request.body)
            
            comments = data.get('comments', '')
            
            # Calcular valores (simplificado - em produção seria mais complexo)
            monthly_salary = getattr(vacation_request.employee, 'salary', Decimal('3000.00'))
            daily_salary = monthly_salary / 30
            vacation_pay = daily_salary * vacation_request.days_requested
            one_third_bonus = vacation_pay / 3
            total_amount = vacation_pay + one_third_bonus
            
            # Criar aprovação
            approval, created = VacationApproval.objects.get_or_create(
                vacation_request=vacation_request,
                defaults={
                    'approved_by': request.user,
                    'action': 'aprovada',
                    'comments': comments,
                    'approved_start_date': vacation_request.start_date,
                    'approved_end_date': vacation_request.end_date,
                    'approved_days': vacation_request.days_requested,
                    'vacation_pay': vacation_pay,
                    'one_third_bonus': one_third_bonus,
                    'total_amount': total_amount,
                }
            )
            
            if not created:
                # Atualizar aprovação existente
                approval.approved_by = request.user
                approval.action = 'aprovada'
                approval.comments = comments
                approval.vacation_pay = vacation_pay
                approval.one_third_bonus = one_third_bonus
                approval.total_amount = total_amount
                approval.save()
            
            # Atualizar período de férias
            vacation_period = vacation_request.vacation_period
            vacation_period.days_used += vacation_request.days_requested
            vacation_period.save()
            
            return JsonResponse({
                'success': True,
                'message': f'Solicitação de {vacation_request.employee.full_name} aprovada com sucesso!',
                'data': {
                    'new_status': 'Aprovada',
                    'approved_by': request.user.get_full_name(),
                    'total_amount': float(total_amount),
                }
            })
            
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Erro ao aprovar solicitação: {str(e)}'
        }, status=500)


@login_required
def reject_vacation_request(request, request_id):
    """Rejeitar uma solicitação de férias"""
    from django.shortcuts import get_object_or_404
    from django.http import JsonResponse
    from django.db import transaction
    import json
    
    if request.method != 'POST':
        return JsonResponse({
            'success': False,
            'message': 'Método não permitido'
        }, status=405)
    
    try:
        with transaction.atomic():
            vacation_request = get_object_or_404(
                VacationRequest.objects.select_related('employee'),
                id=request_id
            )
            
            # Verificar se pode ser rejeitada
            if vacation_request.status != 'pendente':
                return JsonResponse({
                    'success': False,
                    'message': 'Apenas solicitações pendentes podem ser rejeitadas.'
                })
            
            # Obter dados do POST
            data = {}
            if request.content_type == 'application/json':
                data = json.loads(request.body)
            
            comments = data.get('comments', '')
            if not comments:
                return JsonResponse({
                    'success': False,
                    'message': 'É obrigatório informar o motivo da rejeição.'
                })
            
            # Criar aprovação com rejeição
            approval, created = VacationApproval.objects.get_or_create(
                vacation_request=vacation_request,
                defaults={
                    'approved_by': request.user,
                    'action': 'rejeitada',
                    'comments': comments,
                }
            )
            
            if not created:
                # Atualizar aprovação existente
                approval.approved_by = request.user
                approval.action = 'rejeitada'
                approval.comments = comments
                approval.save()
            
            return JsonResponse({
                'success': True,
                'message': f'Solicitação de {vacation_request.employee.full_name} rejeitada.',
                'data': {
                    'new_status': 'Rejeitada',
                    'rejected_by': request.user.get_full_name(),
                    'comments': comments,
                }
            })
            
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Erro ao rejeitar solicitação: {str(e)}'
        }, status=500)

# ===== VIEWS PARA PERÍODOS AQUISITIVOS =====

@login_required
def vacation_periods(request):
    """Listagem de períodos aquisitivos"""
    from django.db.models import Q
    from django.core.paginator import Paginator
    from authentication.models import Employee
    
    # Filtros
    search = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')
    department_filter = request.GET.get('department', '')
    year_filter = request.GET.get('year', '')
    
    # Query base
    periods = VacationPeriod.objects.select_related('employee').all()
    
    # Aplicar filtros
    if search:
        periods = periods.filter(
            Q(employee__full_name__icontains=search) |
            Q(employee__employee_code__icontains=search)
        )
    
    if status_filter:
        periods = periods.filter(status=status_filter)
    
    if department_filter:
        periods = periods.filter(employee__department=department_filter)
    
    if year_filter:
        try:
            year = int(year_filter)
            periods = periods.filter(reference_date__year=year)
        except ValueError:
            pass
    
    # Ordenação
    periods = periods.order_by('-reference_date', 'employee__full_name')
    
    # Paginação
    paginator = Paginator(periods, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Estatísticas
    stats = {
        'total_periods': VacationPeriod.objects.count(),
        'active_periods': VacationPeriod.objects.filter(status='ativo').count(),
        'expired_periods': VacationPeriod.objects.filter(status='vencido').count(),
        'used_periods': VacationPeriod.objects.filter(status='utilizado').count(),
        'partial_periods': VacationPeriod.objects.filter(status='parcial').count(),
    }
    
    # Departamentos para filtro
    departments = Employee.objects.values_list('department', flat=True).distinct().order_by('department')
    
    # Anos disponíveis
    years = VacationPeriod.objects.dates('reference_date', 'year', order='DESC')
    
    context = {
        'page_obj': page_obj,
        'stats': stats,
        'departments': departments,
        'years': [d.year for d in years],
        'search': search,
        'status_filter': status_filter,
        'department_filter': department_filter,
        'year_filter': year_filter,
        'status_choices': VacationPeriod.STATUS_CHOICES,
    }
    
    return render(request, 'gestao_ferias/periods_fixed.html', context)


@login_required
def vacation_period_detail(request, period_id):
    """Detalhes de um período aquisitivo"""
    from django.shortcuts import get_object_or_404
    from django.http import JsonResponse
    
    try:
        period = get_object_or_404(
            VacationPeriod.objects.select_related('employee'),
            id=period_id
        )
        
        # Buscar solicitações relacionadas a este período
        related_requests = VacationRequest.objects.filter(
            vacation_period=period
        ).select_related('employee').order_by('-created_at')
        
        # Preparar dados para resposta
        data = {
            'id': str(period.id),
            'employee': {
                'name': period.employee.full_name,
                'code': period.employee.employee_code,
                'department': period.employee.department,
                'position': period.employee.position,
                'email': period.employee.email,
                'phone': period.employee.phone,
            },
            'period': {
                'reference_date': period.reference_date.strftime('%d/%m/%Y'),
                'start_date': period.start_date.strftime('%d/%m/%Y'),
                'end_date': period.end_date.strftime('%d/%m/%Y'),
                'expiry_date': period.expiry_date.strftime('%d/%m/%Y'),
                'days_earned': period.days_earned,
                'days_used': period.days_used,
                'days_remaining': period.days_remaining,
                'status': period.get_status_display(),
                'status_key': period.status,
                'is_expired': period.is_expired,
                'can_request_vacation': period.can_request_vacation,
            },
            'related_requests': [
                {
                    'id': str(req.id),
                    'start_date': req.start_date.strftime('%d/%m/%Y'),
                    'end_date': req.end_date.strftime('%d/%m/%Y'),
                    'days_requested': req.days_requested,
                    'status': req.get_status_display(),
                    'status_key': req.status,
                    'created_at': req.created_at.strftime('%d/%m/%Y'),
                }
                for req in related_requests
            ],
            'created_at': period.created_at.strftime('%d/%m/%Y %H:%M'),
            'updated_at': period.updated_at.strftime('%d/%m/%Y %H:%M'),
        }
        
        return JsonResponse({
            'success': True,
            'data': data
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Erro ao carregar detalhes: {str(e)}'
        }, status=500)


@login_required
def create_vacation_period(request):
    """Criar novo período aquisitivo"""
    from django.shortcuts import get_object_or_404, redirect
    from django.contrib import messages
    from django.http import JsonResponse
    from authentication.models import Employee
    from datetime import datetime
    import json
    
    if request.method == 'GET':
        # Retornar formulário ou dados para criação
        employees = Employee.objects.filter(is_active=True).order_by('full_name')
        
        return JsonResponse({
            'success': True,
            'employees': [
                {
                    'id': str(emp.id),
                    'name': emp.full_name,
                    'code': emp.employee_code,
                    'department': emp.department,
                }
                for emp in employees
            ]
        })
    
    elif request.method == 'POST':
        try:
            # Obter dados do POST
            if request.content_type == 'application/json':
                data = json.loads(request.body)
            else:
                data = request.POST
            
            employee_id = data.get('employee_id')
            reference_date = data.get('reference_date')
            days_earned = int(data.get('days_earned', 30))
            
            # Validações
            if not employee_id or not reference_date:
                return JsonResponse({
                    'success': False,
                    'message': 'Funcionário e data de referência são obrigatórios.'
                })
            
            employee = get_object_or_404(Employee, id=employee_id)
            ref_date = datetime.strptime(reference_date, '%Y-%m-%d').date()
            
            # Verificar se já existe período para este funcionário e data
            existing = VacationPeriod.objects.filter(
                employee=employee,
                reference_date=ref_date
            ).exists()
            
            if existing:
                return JsonResponse({
                    'success': False,
                    'message': 'Já existe um período aquisitivo para este funcionário nesta data.'
                })
            
            # Calcular datas
            start_date = ref_date
            end_date = date(ref_date.year + 1, ref_date.month, ref_date.day) - timedelta(days=1)
            expiry_date = date(ref_date.year + 2, ref_date.month, ref_date.day) - timedelta(days=1)
            
            # Criar período
            period = VacationPeriod.objects.create(
                employee=employee,
                reference_date=ref_date,
                start_date=start_date,
                end_date=end_date,
                expiry_date=expiry_date,
                days_earned=days_earned,
                days_used=0,
                days_remaining=days_earned,
                status='ativo'
            )
            
            return JsonResponse({
                'success': True,
                'message': f'Período aquisitivo criado para {employee.full_name}!',
                'data': {
                    'id': str(period.id),
                    'employee_name': employee.full_name,
                    'reference_date': ref_date.strftime('%d/%m/%Y'),
                    'days_earned': days_earned,
                }
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Erro ao criar período: {str(e)}'
            }, status=500)
    
    return JsonResponse({
        'success': False,
        'message': 'Método não permitido'
    }, status=405)


@login_required
def edit_vacation_period(request, period_id):
    """Editar período aquisitivo"""
    from django.shortcuts import get_object_or_404
    from django.http import JsonResponse
    import json
    
    period = get_object_or_404(VacationPeriod, id=period_id)
    
    if request.method == 'GET':
        # Retornar dados do período para edição
        data = {
            'id': str(period.id),
            'employee': {
                'id': str(period.employee.id),
                'name': period.employee.full_name,
                'code': period.employee.employee_code,
            },
            'reference_date': period.reference_date.strftime('%Y-%m-%d'),
            'start_date': period.start_date.strftime('%Y-%m-%d'),
            'end_date': period.end_date.strftime('%Y-%m-%d'),
            'expiry_date': period.expiry_date.strftime('%Y-%m-%d'),
            'days_earned': period.days_earned,
            'days_used': period.days_used,
            'status': period.status,
        }
        
        return JsonResponse({
            'success': True,
            'data': data
        })
    
    elif request.method == 'POST':
        try:
            # Obter dados do POST
            if request.content_type == 'application/json':
                data = json.loads(request.body)
            else:
                data = request.POST
            
            # Atualizar campos editáveis
            if 'days_earned' in data:
                period.days_earned = int(data['days_earned'])
            
            if 'expiry_date' in data:
                from datetime import datetime
                period.expiry_date = datetime.strptime(data['expiry_date'], '%Y-%m-%d').date()
            
            if 'status' in data and data['status'] in dict(VacationPeriod.STATUS_CHOICES):
                period.status = data['status']
            
            period.save()
            
            return JsonResponse({
                'success': True,
                'message': f'Período de {period.employee.full_name} atualizado com sucesso!',
                'data': {
                    'days_earned': period.days_earned,
                    'days_remaining': period.days_remaining,
                    'status': period.get_status_display(),
                }
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Erro ao atualizar período: {str(e)}'
            }, status=500)
    
    return JsonResponse({
        'success': False,
        'message': 'Método não permitido'
    }, status=405)


# ===== VIEWS PARA RELATÓRIOS DE FÉRIAS =====

@login_required
def vacation_reports(request):
    """Dashboard de relatórios de férias"""
    from django.db.models import Count, Sum, Avg, Q
    from django.utils import timezone
    from datetime import datetime, timedelta
    from authentication.models import Employee
    import calendar
    
    # Obter parâmetros de filtro
    year_filter = request.GET.get('year', timezone.now().year)
    department_filter = request.GET.get('department', '')
    report_type = request.GET.get('type', 'overview')
    
    try:
        year_filter = int(year_filter)
    except (ValueError, TypeError):
        year_filter = timezone.now().year
    
    # Data atual
    today = timezone.now().date()
    
    # Período do ano selecionado
    start_date = date(year_filter, 1, 1)
    end_date = date(year_filter, 12, 31)
    
    # Query base para funcionários
    employees_query = Employee.objects.filter(status='ativo')
    if department_filter:
        employees_query = employees_query.filter(department=department_filter)
    
    # Query base para solicitações de férias
    requests_query = VacationRequest.objects.filter(
        start_date__year=year_filter
    )
    if department_filter:
        requests_query = requests_query.filter(employee__department=department_filter)
    
    # Estatísticas gerais
    stats = {
        'total_employees': employees_query.count(),
        'total_requests': requests_query.count(),
        'approved_requests': requests_query.filter(status='aprovada').count(),
        'pending_requests': requests_query.filter(status='pendente').count(),
        'rejected_requests': requests_query.filter(status='rejeitada').count(),
        'total_days_requested': requests_query.aggregate(
            total=Sum('days_requested')
        )['total'] or 0,
        'average_days_per_request': requests_query.aggregate(
            avg=Avg('days_requested')
        )['avg'] or 0,
    }
    
    # Estatísticas por mês
    monthly_stats = []
    for month in range(1, 13):
        month_requests = requests_query.filter(start_date__month=month)
        monthly_stats.append({
            'month': month,
            'month_name': calendar.month_name[month],
            'month_abbr': calendar.month_abbr[month],
            'total_requests': month_requests.count(),
            'approved_requests': month_requests.filter(status='aprovada').count(),
            'total_days': month_requests.aggregate(Sum('days_requested'))['days_requested__sum'] or 0,
        })
    
    # Estatísticas por departamento
    departments = Employee.objects.values_list('department', flat=True).distinct().order_by('department')
    department_stats = []
    
    for dept in departments:
        dept_employees = employees_query.filter(department=dept)
        dept_requests = requests_query.filter(employee__department=dept)
        
        department_stats.append({
            'name': dept,
            'total_employees': dept_employees.count(),
            'total_requests': dept_requests.count(),
            'approved_requests': dept_requests.filter(status='aprovada').count(),
            'total_days': dept_requests.aggregate(Sum('days_requested'))['days_requested__sum'] or 0,
            'avg_days_per_employee': (dept_requests.aggregate(Sum('days_requested'))['days_requested__sum'] or 0) / max(dept_employees.count(), 1),
        })
    
    # Estatísticas por status
    status_stats = []
    for status_key, status_name in VacationRequest.STATUS_CHOICES:
        count = requests_query.filter(status=status_key).count()
        if count > 0:
            status_stats.append({
                'status': status_key,
                'status_name': status_name,
                'count': count,
                'percentage': (count / max(stats['total_requests'], 1)) * 100,
            })
    
    # Funcionários com mais férias
    top_employees = requests_query.values(
        'employee__full_name', 
        'employee__department',
        'employee__employee_code'
    ).annotate(
        total_requests=Count('id'),
        total_days=Sum('days_requested')
    ).order_by('-total_days')[:10]
    
    # Períodos próximos do vencimento
    expiring_periods = VacationPeriod.objects.filter(
        expiry_date__lte=today + timedelta(days=90),
        expiry_date__gte=today,
        days_remaining__gt=0
    ).select_related('employee').order_by('expiry_date')[:10]
    
    # Solicitações recentes
    recent_requests = requests_query.select_related('employee').order_by('-created_at')[:10]
    
    # Anos disponíveis
    available_years = list(range(2020, timezone.now().year + 2))
    
    context = {
        'stats': stats,
        'monthly_stats': monthly_stats,
        'department_stats': department_stats,
        'status_stats': status_stats,
        'top_employees': top_employees,
        'expiring_periods': expiring_periods,
        'recent_requests': recent_requests,
        'departments': departments,
        'available_years': available_years,
        'current_year': year_filter,
        'current_department': department_filter,
        'report_type': report_type,
    }
    
    return render(request, 'gestao_ferias/reports.html', context)


@login_required
def vacation_reports_export(request):
    """Exportar relatórios de férias"""
    from django.http import HttpResponse
    from django.db.models import Count, Sum, Q
    from django.utils import timezone
    import csv
    import json
    import calendar
    
    export_type = request.GET.get('type', 'csv')
    report_format = request.GET.get('format', 'summary')
    year_filter = request.GET.get('year', timezone.now().year)
    department_filter = request.GET.get('department', '')
    
    try:
        year_filter = int(year_filter)
    except (ValueError, TypeError):
        year_filter = timezone.now().year
    
    # Query base
    requests_query = VacationRequest.objects.filter(
        start_date__year=year_filter
    ).select_related('employee')
    
    if department_filter:
        requests_query = requests_query.filter(employee__department=department_filter)
    
    if export_type == 'csv':
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = f'attachment; filename="relatorio_ferias_{year_filter}.csv"'
        
        writer = csv.writer(response)
        
        if report_format == 'detailed':
            # Relatório detalhado
            writer.writerow([
                'Funcionário', 'Código', 'Departamento', 'Data Início', 
                'Data Fim', 'Dias Solicitados', 'Status', 'Tipo', 'Data Solicitação'
            ])
            
            for request in requests_query:
                writer.writerow([
                    request.employee.full_name,
                    request.employee.employee_code,
                    request.employee.department,
                    request.start_date.strftime('%d/%m/%Y'),
                    request.end_date.strftime('%d/%m/%Y'),
                    request.days_requested,
                    request.get_status_display(),
                    request.get_request_type_display(),
                    request.created_at.strftime('%d/%m/%Y %H:%M'),
                ])
        else:
            # Relatório resumido por departamento
            writer.writerow([
                'Departamento', 'Total Funcionários', 'Total Solicitações', 
                'Solicitações Aprovadas', 'Total Dias', 'Média Dias/Funcionário'
            ])
            
            from authentication.models import Employee
            departments = Employee.objects.values_list('department', flat=True).distinct()
            
            for dept in departments:
                dept_employees = Employee.objects.filter(department=dept, status='ativo').count()
                dept_requests = requests_query.filter(employee__department=dept)
                total_days = dept_requests.aggregate(Sum('days_requested'))['days_requested__sum'] or 0
                
                writer.writerow([
                    dept,
                    dept_employees,
                    dept_requests.count(),
                    dept_requests.filter(status='aprovada').count(),
                    total_days,
                    round(total_days / max(dept_employees, 1), 2),
                ])
        
        return response
    
    elif export_type == 'json':
        # Exportar como JSON para gráficos
        data = {
            'monthly_data': [],
            'department_data': [],
            'status_data': [],
        }
        
        # Dados mensais
        for month in range(1, 13):
            month_requests = requests_query.filter(start_date__month=month)
            data['monthly_data'].append({
                'month': calendar.month_abbr[month],
                'requests': month_requests.count(),
                'approved': month_requests.filter(status='aprovada').count(),
                'days': month_requests.aggregate(Sum('days_requested'))['days_requested__sum'] or 0,
            })
        
        # Dados por departamento
        from authentication.models import Employee
        departments = Employee.objects.values_list('department', flat=True).distinct()
        for dept in departments:
            dept_requests = requests_query.filter(employee__department=dept)
            data['department_data'].append({
                'department': dept,
                'requests': dept_requests.count(),
                'days': dept_requests.aggregate(Sum('days_requested'))['days_requested__sum'] or 0,
            })
        
        # Dados por status
        for status_key, status_name in VacationRequest.STATUS_CHOICES:
            count = requests_query.filter(status=status_key).count()
            if count > 0:
                data['status_data'].append({
                    'status': status_name,
                    'count': count,
                })
        
        return JsonResponse(data)
    
    return JsonResponse({'error': 'Tipo de exportação não suportado'}, status=400)