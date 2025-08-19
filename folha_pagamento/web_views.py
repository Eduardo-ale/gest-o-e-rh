"""
Views web para o módulo de folha de pagamento
"""
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from .models import PayrollPeriod, PayrollCalculation, Payslip
from django.db.models import Sum, Count
from datetime import date, datetime
from decimal import Decimal


@login_required
def folha_dashboard(request):
    """Dashboard da folha de pagamento"""
    current_month = date.today().replace(day=1)
    
    # Estatísticas básicas
    stats = {
        'active_periods': PayrollPeriod.objects.filter(status='aberto').count(),
        'calculations_this_month': PayrollCalculation.objects.filter(
            created_at__gte=current_month
        ).count(),
        'total_payslips': Payslip.objects.filter(
            calculation__period__start_date__gte=current_month
        ).count(),
        'pending_calculations': PayrollCalculation.objects.filter(
            status='calculando'
        ).count()
    }
    
    # Períodos recentes
    recent_periods = PayrollPeriod.objects.all().order_by('-start_date')[:5]
    
    # Cálculos recentes
    recent_calculations = PayrollCalculation.objects.all().select_related(
        'employee', 'period'
    ).order_by('-created_at')[:10]
    
    context = {
        'stats': stats,
        'recent_periods': recent_periods,
        'recent_calculations': recent_calculations
    }
    
    return render(request, 'folha_pagamento/dashboard.html', context)


@login_required
def payroll_periods(request):
    """Lista detalhada de períodos de folha de pagamento"""
    from django.core.paginator import Paginator
    from django.db.models import Q, Count, Sum
    from django.utils import timezone
    from datetime import datetime, timedelta
    
    # Filtros
    status_filter = request.GET.get('status')
    year_filter = request.GET.get('year')
    search_filter = request.GET.get('search')
    
    # Query base
    periods_query = PayrollPeriod.objects.all().select_related('created_by', 'closed_by')
    
    # Aplicar filtros
    if status_filter:
        periods_query = periods_query.filter(status=status_filter)
    
    if year_filter:
        try:
            year = int(year_filter)
            periods_query = periods_query.filter(reference_year=year)
        except ValueError:
            pass
    
    if search_filter:
        periods_query = periods_query.filter(
            Q(name__icontains=search_filter) |
            Q(description__icontains=search_filter)
        )
    
    # Ordenação
    periods_query = periods_query.order_by('-reference_year', '-reference_month')
    
    # Paginação
    paginator = Paginator(periods_query, 12)  # 12 períodos por página
    page_number = request.GET.get('page')
    periods_page = paginator.get_page(page_number)
    
    # Preparar dados dos períodos
    periods_data = []
    for period in periods_page:
        # Calcular estatísticas do período
        calculations_count = period.calculations.count()
        total_gross = period.total_gross_amount
        total_net = period.total_net_amount
        
        # Status amigável e cores
        status_colors = {
            'aberto': 'primary',
            'processando': 'warning',
            'fechado': 'info',
            'pago': 'success',
            'cancelado': 'danger'
        }
        
        status_names = {
            'aberto': 'Aberto',
            'processando': 'Processando',
            'fechado': 'Fechado',
            'pago': 'Pago',
            'cancelado': 'Cancelado'
        }
        
        # Calcular dias restantes para pagamento
        days_to_payment = None
        days_to_payment_abs = None
        if period.payment_date:
            days_to_payment = (period.payment_date - timezone.now().date()).days
            days_to_payment_abs = abs(days_to_payment)
        
        # Determinar se está atrasado
        is_overdue = False
        if period.payment_date and period.payment_date < timezone.now().date() and period.status != 'pago':
            is_overdue = True
        
        # Progresso baseado no status
        progress_map = {
            'aberto': 25,
            'processando': 50,
            'fechado': 75,
            'pago': 100,
            'cancelado': 0
        }
        
        progress = progress_map.get(period.status, 0)
        
        periods_data.append({
            'id': period.id,
            'name': period.name,
            'reference_month': period.reference_month,
            'reference_year': period.reference_year,
            'month_name': datetime(period.reference_year, period.reference_month, 1).strftime('%B'),
            'start_date': period.start_date,
            'end_date': period.end_date,
            'payment_date': period.payment_date,
            'status': status_names.get(period.status, period.status),
            'status_key': period.status,
            'status_color': status_colors.get(period.status, 'secondary'),
            'description': period.description,
            'calculations_count': calculations_count,
            'total_gross': total_gross,
            'total_net': total_net,
            'created_by': period.created_by,
            'created_at': period.created_at,
            'closed_by': period.closed_by,
            'closed_at': period.closed_at,
            'days_to_payment': days_to_payment,
            'days_to_payment_abs': days_to_payment_abs,
            'is_overdue': is_overdue,
            'progress': progress
        })
    
    # Estatísticas gerais
    all_periods = PayrollPeriod.objects.all()
    stats = {
        'total_periods': all_periods.count(),
        'open_periods': all_periods.filter(status='aberto').count(),
        'processing_periods': all_periods.filter(status='processando').count(),
        'closed_periods': all_periods.filter(status='fechado').count(),
        'paid_periods': all_periods.filter(status='pago').count(),
        'cancelled_periods': all_periods.filter(status='cancelado').count(),
        'overdue_periods': all_periods.filter(
            payment_date__lt=timezone.now().date(),
            status__in=['aberto', 'processando', 'fechado']
        ).count()
    }
    
    # Anos disponíveis para filtro
    years = list(all_periods.values_list('reference_year', flat=True).distinct().order_by('-reference_year'))
    
    # Resumo financeiro do ano atual
    current_year = timezone.now().year
    current_year_periods = all_periods.filter(reference_year=current_year)
    financial_summary = {
        'total_gross_year': current_year_periods.aggregate(
            total=Sum('calculations__gross_amount')
        )['total'] or Decimal('0.00'),
        'total_net_year': current_year_periods.aggregate(
            total=Sum('calculations__net_amount')
        )['total'] or Decimal('0.00'),
        'avg_per_period': Decimal('0.00')
    }
    
    if current_year_periods.count() > 0:
        financial_summary['avg_per_period'] = financial_summary['total_gross_year'] / current_year_periods.count()
    
    context = {
        'periods': periods_data,
        'periods_page': periods_page,
        'stats': stats,
        'financial_summary': financial_summary,
        'years': years,
        'current_year': current_year,
        'current_filters': {
            'status': status_filter,
            'year': year_filter,
            'search': search_filter
        },
        'status_choices': PayrollPeriod.STATUS_CHOICES
    }
    
    return render(request, 'folha_pagamento/periods.html', context)


@login_required
def payslips_list(request):
    """Lista completa de holerites com filtros e funcionalidades avançadas"""
    from django.core.paginator import Paginator
    from django.db.models import Q, Count, Sum, Avg
    from django.utils import timezone
    from datetime import datetime, timedelta
    from authentication.models import Employee
    
    # Filtros
    period_filter = request.GET.get('period')
    employee_filter = request.GET.get('employee')
    department_filter = request.GET.get('department')
    year_filter = request.GET.get('year')
    month_filter = request.GET.get('month')
    search_filter = request.GET.get('search')
    
    # Query base - usar PayrollCalculation em vez de Payslip para ter mais dados
    payslips_query = PayrollCalculation.objects.filter(
        status__in=['aprovado', 'pago']  # Só mostrar holerites de cálculos aprovados/pagos
    ).select_related('period', 'employee')
    
    # Aplicar filtros
    if period_filter:
        payslips_query = payslips_query.filter(period_id=period_filter)
    
    if employee_filter:
        payslips_query = payslips_query.filter(employee_id=employee_filter)
    
    if department_filter:
        payslips_query = payslips_query.filter(employee__department__icontains=department_filter)
    
    if year_filter:
        try:
            year = int(year_filter)
            payslips_query = payslips_query.filter(period__reference_year=year)
        except ValueError:
            pass
    
    if month_filter:
        try:
            month = int(month_filter)
            payslips_query = payslips_query.filter(period__reference_month=month)
        except ValueError:
            pass
    
    if search_filter:
        payslips_query = payslips_query.filter(
            Q(employee__full_name__icontains=search_filter) |
            Q(employee__employee_code__icontains=search_filter) |
            Q(period__name__icontains=search_filter)
        )
    
    # Ordenação
    payslips_query = payslips_query.order_by('-period__reference_year', '-period__reference_month', 'employee__full_name')
    
    # Paginação
    paginator = Paginator(payslips_query, 20)  # 20 holerites por página
    page_number = request.GET.get('page')
    payslips_page = paginator.get_page(page_number)
    
    # Preparar dados dos holerites
    payslips_data = []
    for calculation in payslips_page:
        # Calcular informações adicionais
        discount_percentage = 0
        if calculation.gross_amount > 0:
            discount_percentage = ((calculation.gross_amount - calculation.net_amount) / calculation.gross_amount * 100)
        
        payslips_data.append({
            'id': calculation.id,
            'employee_name': calculation.employee.full_name,
            'employee_code': calculation.employee.employee_code,
            'employee_department': calculation.employee.department,
            'employee_position': calculation.employee.position,
            'period_name': calculation.period.name,
            'period_month': calculation.period.reference_month,
            'period_year': calculation.period.reference_year,
            'payment_date': calculation.period.payment_date,
            'base_salary': calculation.base_salary,
            'gross_amount': calculation.gross_amount,
            'net_amount': calculation.net_amount,
            'total_deductions': calculation.total_deductions,
            'discount_percentage': round(discount_percentage, 1),
            'status': calculation.get_status_display(),
            'status_key': calculation.status,
            'created_at': calculation.created_at,
            'can_download': calculation.status in ['aprovado', 'pago']
        })
    
    # Estatísticas gerais
    all_payslips = PayrollCalculation.objects.filter(status__in=['aprovado', 'pago'])
    current_month = timezone.now().date().replace(day=1)
    
    stats = {
        'total_payslips': all_payslips.count(),
        'this_month': all_payslips.filter(
            period__start_date__gte=current_month
        ).count(),
        'approved': all_payslips.filter(status='aprovado').count(),
        'paid': all_payslips.filter(status='pago').count(),
        'total_gross': all_payslips.aggregate(total=Sum('gross_amount'))['total'] or 0,
        'total_net': all_payslips.aggregate(total=Sum('net_amount'))['total'] or 0,
        'avg_salary': all_payslips.aggregate(avg=Avg('net_amount'))['avg'] or 0
    }
    
    # Períodos disponíveis para filtro
    periods = PayrollPeriod.objects.filter(
        calculations__status__in=['aprovado', 'pago']
    ).distinct().order_by('-reference_year', '-reference_month')
    
    # Funcionários com holerites
    employees = Employee.objects.filter(
        payroll_calculations__status__in=['aprovado', 'pago']
    ).distinct().order_by('full_name')
    
    # Departamentos únicos
    departments = list(
        Employee.objects.filter(
            payroll_calculations__status__in=['aprovado', 'pago']
        ).values_list('department', flat=True).distinct()
    )
    
    # Anos disponíveis
    years = list(
        PayrollPeriod.objects.filter(
            calculations__status__in=['aprovado', 'pago']
        ).values_list('reference_year', flat=True).distinct().order_by('-reference_year')
    )
    
    # Meses para filtro
    months = [
        (1, 'Janeiro'), (2, 'Fevereiro'), (3, 'Março'), (4, 'Abril'),
        (5, 'Maio'), (6, 'Junho'), (7, 'Julho'), (8, 'Agosto'),
        (9, 'Setembro'), (10, 'Outubro'), (11, 'Novembro'), (12, 'Dezembro')
    ]
    
    context = {
        'payslips': payslips_data,
        'payslips_page': payslips_page,
        'stats': stats,
        'periods': periods,
        'employees': employees,
        'departments': departments,
        'years': years,
        'months': months,
        'current_filters': {
            'period': period_filter,
            'employee': employee_filter,
            'department': department_filter,
            'year': year_filter,
            'month': month_filter,
            'search': search_filter
        }
    }
    
    return render(request, 'folha_pagamento/payslips.html', context)


@login_required
def payroll_calculations(request):
    """Lista detalhada de cálculos de folha de pagamento"""
    from django.core.paginator import Paginator
    from django.db.models import Q, Count, Sum, Avg
    from django.utils import timezone
    from datetime import datetime, timedelta
    from authentication.models import Employee
    
    # Filtros
    period_filter = request.GET.get('period')
    employee_filter = request.GET.get('employee')
    status_filter = request.GET.get('status')
    department_filter = request.GET.get('department')
    search_filter = request.GET.get('search')
    
    # Query base
    calculations_query = PayrollCalculation.objects.all().select_related(
        'period', 'employee'
    )
    
    # Aplicar filtros
    if period_filter:
        calculations_query = calculations_query.filter(period_id=period_filter)
    
    if employee_filter:
        calculations_query = calculations_query.filter(employee_id=employee_filter)
    
    if status_filter:
        calculations_query = calculations_query.filter(status=status_filter)
    
    if department_filter:
        calculations_query = calculations_query.filter(employee__department__icontains=department_filter)
    
    if search_filter:
        calculations_query = calculations_query.filter(
            Q(employee__full_name__icontains=search_filter) |
            Q(employee__employee_code__icontains=search_filter) |
            Q(period__name__icontains=search_filter)
        )
    
    # Ordenação
    calculations_query = calculations_query.order_by('-period__reference_year', '-period__reference_month', 'employee__full_name')
    
    # Paginação
    paginator = Paginator(calculations_query, 15)  # 15 cálculos por página
    page_number = request.GET.get('page')
    calculations_page = paginator.get_page(page_number)
    
    # Preparar dados dos cálculos
    calculations_data = []
    for calc in calculations_page:
        # Status amigável e cores
        status_colors = {
            'calculando': 'warning',
            'calculado': 'info',
            'aprovado': 'success',
            'pago': 'success',
            'erro': 'danger'
        }
        
        status_names = {
            'calculando': 'Calculando',
            'calculado': 'Calculado',
            'aprovado': 'Aprovado',
            'pago': 'Pago',
            'erro': 'Erro'
        }
        
        # Calcular descontos e benefícios
        discount_percentage = 0
        if calc.gross_amount > 0:
            discount_percentage = ((calc.gross_amount - calc.net_amount) / calc.gross_amount * 100)
        
        # Determinar se há inconsistências
        has_issues = calc.status == 'erro' or calc.worked_hours == 0
        
        # Calcular valor por hora
        hourly_rate = Decimal('0.00')
        if calc.worked_hours > 0:
            hourly_rate = calc.base_salary / calc.worked_hours
        
        calculations_data.append({
            'id': calc.id,
            'employee_name': calc.employee.full_name,
            'employee_code': calc.employee.employee_code,
            'employee_department': calc.employee.department,
            'employee_position': calc.employee.position,
            'period_name': calc.period.name,
            'period_month': calc.period.reference_month,
            'period_year': calc.period.reference_year,
            'base_salary': calc.base_salary,
            'worked_hours': calc.worked_hours,
            'overtime_hours': calc.overtime_hours,
            'gross_amount': calc.gross_amount,
            'total_earnings': calc.total_earnings,
            'total_deductions': calc.total_deductions,
            'net_amount': calc.net_amount,
            'status': status_names.get(calc.status, calc.status),
            'status_key': calc.status,
            'status_color': status_colors.get(calc.status, 'secondary'),
            'discount_percentage': round(discount_percentage, 1),
            'hourly_rate': hourly_rate,
            'has_issues': has_issues,
            'created_at': calc.created_at,
            'updated_at': calc.updated_at
        })
    
    # Estatísticas gerais
    all_calculations = PayrollCalculation.objects.all()
    current_month = timezone.now().date().replace(day=1)
    
    stats = {
        'total_calculations': all_calculations.count(),
        'this_month': all_calculations.filter(created_at__gte=current_month).count(),
        'calculating': all_calculations.filter(status='calculando').count(),
        'calculated': all_calculations.filter(status='calculado').count(),
        'approved': all_calculations.filter(status='aprovado').count(),
        'paid': all_calculations.filter(status='pago').count(),
        'errors': all_calculations.filter(status='erro').count(),
        'total_gross': all_calculations.aggregate(total=Sum('gross_amount'))['total'] or Decimal('0.00'),
        'total_net': all_calculations.aggregate(total=Sum('net_amount'))['total'] or Decimal('0.00'),
        'avg_salary': all_calculations.aggregate(avg=Avg('base_salary'))['avg'] or Decimal('0.00')
    }
    
    # Períodos disponíveis para filtro
    periods = PayrollPeriod.objects.all().order_by('-reference_year', '-reference_month')
    
    # Funcionários únicos para filtro
    employees = Employee.objects.filter(
        payroll_calculations__isnull=False
    ).distinct().order_by('full_name')
    
    # Departamentos únicos para filtro
    departments = list(
        Employee.objects.filter(
            payroll_calculations__isnull=False
        ).values_list('department', flat=True).distinct()
    )
    
    context = {
        'calculations': calculations_data,
        'calculations_page': calculations_page,
        'stats': stats,
        'periods': periods,
        'employees': employees,
        'departments': departments,
        'current_filters': {
            'period': period_filter,
            'employee': employee_filter,
            'status': status_filter,
            'department': department_filter,
            'search': search_filter
        },
        'status_choices': PayrollCalculation.STATUS_CHOICES
    }
    
    return render(request, 'folha_pagamento/calculations.html', context)


@login_required
def calculation_detail(request, calculation_id):
    """Detalhes de um cálculo específico de folha de pagamento"""
    from django.shortcuts import get_object_or_404
    from django.http import JsonResponse
    from decimal import Decimal
    
    calculation = get_object_or_404(PayrollCalculation, id=calculation_id)
    
    # Se for uma requisição AJAX, retornar JSON
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        # Calcular detalhes adicionais
        discount_percentage = 0
        if calculation.gross_amount > 0:
            discount_percentage = ((calculation.gross_amount - calculation.net_amount) / calculation.gross_amount * 100)
        
        hourly_rate = Decimal('0.00')
        if calculation.worked_hours > 0:
            hourly_rate = calculation.base_salary / calculation.worked_hours
        
        overtime_rate = hourly_rate * Decimal('1.5')
        overtime_value = calculation.overtime_hours * overtime_rate
        
        # Dados do cálculo
        data = {
            'id': str(calculation.id),
            'employee': {
                'name': calculation.employee.full_name,
                'code': calculation.employee.employee_code,
                'department': calculation.employee.department,
                'position': calculation.employee.position,
                'email': calculation.employee.email,
                'hire_date': calculation.employee.hire_date.strftime('%d/%m/%Y'),
            },
            'period': {
                'name': calculation.period.name,
                'month': calculation.period.reference_month,
                'year': calculation.period.reference_year,
                'start_date': calculation.period.start_date.strftime('%d/%m/%Y'),
                'end_date': calculation.period.end_date.strftime('%d/%m/%Y'),
                'payment_date': calculation.period.payment_date.strftime('%d/%m/%Y') if calculation.period.payment_date else None,
            },
            'values': {
                'base_salary': float(calculation.base_salary),
                'worked_hours': float(calculation.worked_hours),
                'overtime_hours': float(calculation.overtime_hours),
                'hourly_rate': float(hourly_rate),
                'overtime_rate': float(overtime_rate),
                'overtime_value': float(overtime_value),
                'gross_amount': float(calculation.gross_amount),
                'total_earnings': float(calculation.total_earnings),
                'total_deductions': float(calculation.total_deductions),
                'net_amount': float(calculation.net_amount),
                'discount_percentage': round(discount_percentage, 2),
                'inss_amount': float(calculation.inss_amount),
                'irrf_amount': float(calculation.irrf_amount),
                'fgts_amount': float(calculation.fgts_amount),
            },
            'status': {
                'key': calculation.status,
                'name': calculation.get_status_display(),
            },
            'dates': {
                'created_at': calculation.created_at.strftime('%d/%m/%Y %H:%M'),
                'updated_at': calculation.updated_at.strftime('%d/%m/%Y %H:%M'),
                'calculated_at': calculation.calculated_at.strftime('%d/%m/%Y %H:%M') if calculation.calculated_at else None,
            },
            'details': calculation.calculation_details,
            'error_message': calculation.error_message,
        }
        
        return JsonResponse(data)
    
    # Se não for AJAX, redirecionar para a lista de cálculos
    from django.shortcuts import redirect
    return redirect('folha_pagamento:calculations')


@login_required
def approve_calculation(request, calculation_id):
    """Aprovar um cálculo de folha de pagamento"""
    from django.shortcuts import get_object_or_404
    from django.http import JsonResponse
    from django.utils import timezone
    from django.contrib import messages
    
    if request.method != 'POST':
        return JsonResponse({'error': 'Método não permitido'}, status=405)
    
    calculation = get_object_or_404(PayrollCalculation, id=calculation_id)
    
    # Verificar se o cálculo pode ser aprovado
    if calculation.status != 'calculado':
        return JsonResponse({
            'error': f'Cálculo não pode ser aprovado. Status atual: {calculation.get_status_display()}'
        }, status=400)
    
    try:
        # Atualizar status para aprovado
        calculation.status = 'aprovado'
        calculation.calculated_by = request.user
        calculation.calculated_at = timezone.now()
        calculation.save()
        
        # Se for requisição AJAX, retornar JSON
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'message': f'Cálculo de {calculation.employee.full_name} aprovado com sucesso!',
                'new_status': {
                    'key': calculation.status,
                    'name': calculation.get_status_display()
                },
                'approved_by': request.user.get_full_name() or request.user.username,
                'approved_at': calculation.calculated_at.strftime('%d/%m/%Y %H:%M')
            })
        
        # Se não for AJAX, adicionar mensagem e redirecionar
        messages.success(
            request, 
            f'Cálculo de {calculation.employee.full_name} aprovado com sucesso!'
        )
        return redirect('folha_pagamento:calculations')
        
    except Exception as e:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'error': f'Erro ao aprovar cálculo: {str(e)}'
            }, status=500)
        
        messages.error(request, f'Erro ao aprovar cálculo: {str(e)}')
        return redirect('folha_pagamento:calculations')


@login_required
def period_detail(request, period_id):
    """Detalhes de um período específico de folha de pagamento"""
    from django.shortcuts import get_object_or_404
    from django.http import JsonResponse
    from django.db.models import Count, Sum, Avg
    from decimal import Decimal
    
    period = get_object_or_404(PayrollPeriod, id=period_id)
    
    # Se for uma requisição AJAX, retornar JSON
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        # Calcular estatísticas do período
        calculations = period.calculations.all()
        
        # Estatísticas gerais
        stats = {
            'total_calculations': calculations.count(),
            'by_status': {
                'calculando': calculations.filter(status='calculando').count(),
                'calculado': calculations.filter(status='calculado').count(),
                'aprovado': calculations.filter(status='aprovado').count(),
                'pago': calculations.filter(status='pago').count(),
                'erro': calculations.filter(status='erro').count(),
            }
        }
        
        # Valores financeiros
        financial_data = calculations.aggregate(
            total_gross=Sum('gross_amount'),
            total_net=Sum('net_amount'),
            total_deductions=Sum('total_deductions'),
            avg_salary=Avg('base_salary'),
            total_worked_hours=Sum('worked_hours'),
            total_overtime_hours=Sum('overtime_hours')
        )
        
        # Departamentos
        departments_data = []
        departments = calculations.values('employee__department').annotate(
            count=Count('id'),
            total_gross=Sum('gross_amount'),
            total_net=Sum('net_amount'),
            avg_salary=Avg('base_salary')
        ).order_by('employee__department')
        
        for dept in departments:
            departments_data.append({
                'name': dept['employee__department'],
                'employees_count': dept['count'],
                'total_gross': float(dept['total_gross'] or 0),
                'total_net': float(dept['total_net'] or 0),
                'avg_salary': float(dept['avg_salary'] or 0)
            })
        
        # Top funcionários por salário
        top_employees = []
        top_calcs = calculations.select_related('employee').order_by('-net_amount')[:5]
        for calc in top_calcs:
            top_employees.append({
                'name': calc.employee.full_name,
                'department': calc.employee.department,
                'position': calc.employee.position,
                'net_amount': float(calc.net_amount),
                'status': calc.get_status_display()
            })
        
        # Calcular dias até pagamento
        days_to_payment = None
        is_overdue = False
        if period.payment_date:
            from django.utils import timezone
            today = timezone.now().date()
            days_to_payment = (period.payment_date - today).days
            is_overdue = days_to_payment < 0 and period.status != 'pago'
        
        # Progresso do período
        progress_map = {
            'aberto': 25,
            'processando': 50,
            'fechado': 75,
            'pago': 100,
            'cancelado': 0
        }
        
        data = {
            'id': str(period.id),
            'period': {
                'name': period.name,
                'reference_month': period.reference_month,
                'reference_year': period.reference_year,
                'start_date': period.start_date.strftime('%d/%m/%Y'),
                'end_date': period.end_date.strftime('%d/%m/%Y'),
                'payment_date': period.payment_date.strftime('%d/%m/%Y') if period.payment_date else None,
                'status': period.get_status_display(),
                'status_key': period.status,
                'description': period.description or 'Sem descrição',
                'days_to_payment': days_to_payment,
                'is_overdue': is_overdue,
                'progress': progress_map.get(period.status, 0)
            },
            'statistics': stats,
            'financial': {
                'total_gross': float(financial_data['total_gross'] or 0),
                'total_net': float(financial_data['total_net'] or 0),
                'total_deductions': float(financial_data['total_deductions'] or 0),
                'avg_salary': float(financial_data['avg_salary'] or 0),
                'total_worked_hours': float(financial_data['total_worked_hours'] or 0),
                'total_overtime_hours': float(financial_data['total_overtime_hours'] or 0),
                'discount_percentage': round(
                    ((financial_data['total_gross'] or 0) - (financial_data['total_net'] or 0)) / 
                    (financial_data['total_gross'] or 1) * 100, 2
                ) if financial_data['total_gross'] else 0
            },
            'departments': departments_data,
            'top_employees': top_employees,
            'created_info': {
                'created_by': period.created_by.get_full_name() if period.created_by else 'Sistema',
                'created_at': period.created_at.strftime('%d/%m/%Y %H:%M'),
                'closed_by': period.closed_by.get_full_name() if period.closed_by else None,
                'closed_at': period.closed_at.strftime('%d/%m/%Y %H:%M') if period.closed_at else None
            }
        }
        
        return JsonResponse(data)
    
    # Se não for AJAX, redirecionar para a lista de períodos
    from django.shortcuts import redirect
    return redirect('folha_pagamento:periods')


@login_required
def payslip_view(request, calculation_id):
    """Visualizar holerite individual"""
    from django.shortcuts import get_object_or_404, redirect
    from django.http import JsonResponse
    
    calculation = get_object_or_404(PayrollCalculation, id=calculation_id)
    
    # Verificar se o cálculo pode gerar holerite
    if calculation.status not in ['aprovado', 'pago']:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'error': f'Holerite não disponível. Status: {calculation.get_status_display()}'
            }, status=400)
        
        from django.contrib import messages
        messages.error(request, 'Holerite não disponível para este cálculo.')
        return redirect('folha_pagamento:payslips')
    
    # Se for requisição AJAX, retornar dados do holerite
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        # Calcular informações adicionais
        discount_percentage = 0
        if calculation.gross_amount > 0:
            discount_percentage = ((calculation.gross_amount - calculation.net_amount) / calculation.gross_amount * 100)
        
        from decimal import Decimal
        hourly_rate = calculation.base_salary / calculation.worked_hours if calculation.worked_hours > 0 else Decimal('0')
        overtime_rate = hourly_rate * Decimal('1.5')
        overtime_value = calculation.overtime_hours * overtime_rate
        
        data = {
            'id': str(calculation.id),
            'employee': {
                'name': calculation.employee.full_name,
                'code': calculation.employee.employee_code,
                'department': calculation.employee.department,
                'position': calculation.employee.position,
                'email': calculation.employee.email,
                'hire_date': calculation.employee.hire_date.strftime('%d/%m/%Y'),
            },
            'period': {
                'name': calculation.period.name,
                'month': calculation.period.reference_month,
                'year': calculation.period.reference_year,
                'start_date': calculation.period.start_date.strftime('%d/%m/%Y'),
                'end_date': calculation.period.end_date.strftime('%d/%m/%Y'),
                'payment_date': calculation.period.payment_date.strftime('%d/%m/%Y') if calculation.period.payment_date else None,
            },
            'values': {
                'base_salary': float(calculation.base_salary),
                'worked_hours': float(calculation.worked_hours),
                'overtime_hours': float(calculation.overtime_hours),
                'hourly_rate': float(hourly_rate),
                'overtime_rate': float(overtime_rate),
                'overtime_value': float(overtime_value),
                'gross_amount': float(calculation.gross_amount),
                'total_earnings': float(calculation.total_earnings),
                'total_deductions': float(calculation.total_deductions),
                'net_amount': float(calculation.net_amount),
                'discount_percentage': round(discount_percentage, 2),
                'inss_amount': float(calculation.inss_amount),
                'irrf_amount': float(calculation.irrf_amount),
                'fgts_amount': float(calculation.fgts_amount),
            },
            'status': {
                'key': calculation.status,
                'name': calculation.get_status_display(),
            },
            'dates': {
                'created_at': calculation.created_at.strftime('%d/%m/%Y %H:%M'),
                'updated_at': calculation.updated_at.strftime('%d/%m/%Y %H:%M'),
                'calculated_at': calculation.calculated_at.strftime('%d/%m/%Y %H:%M') if calculation.calculated_at else None,
            }
        }
        
        return JsonResponse(data)
    
    # Se não for AJAX, redirecionar para a lista de holerites
    return redirect('folha_pagamento:payslips')


@login_required
def payslip_download(request, calculation_id):
    """Download do holerite em PDF"""
    from django.shortcuts import get_object_or_404, redirect
    from django.http import HttpResponse, JsonResponse
    from django.contrib import messages
    from .pdf_generator import generate_payslip_response
    
    calculation = get_object_or_404(PayrollCalculation, id=calculation_id)
    
    # Verificar se o cálculo pode gerar holerite
    if calculation.status not in ['aprovado', 'pago']:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'error': f'Download não disponível. Status: {calculation.get_status_display()}'
            }, status=400)
        
        messages.error(request, 'Download não disponível para este cálculo.')
        return redirect('folha_pagamento:payslips')
    
    try:
        # Gerar PDF usando o gerador profissional
        return generate_payslip_response(calculation)
        
    except ImportError:
        # Se ReportLab não estiver disponível, gerar um PDF simples alternativo
        return generate_simple_payslip_pdf(calculation)
    except Exception as e:
        # Em caso de erro, retornar mensagem de erro
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'error': f'Erro ao gerar PDF: {str(e)}'
            }, status=500)
        
        messages.error(request, f'Erro ao gerar PDF: {str(e)}')
        return redirect('folha_pagamento:payslips')


def generate_simple_payslip_pdf(calculation):
    """Gera um PDF simples usando HTML/CSS quando ReportLab não está disponível"""
    from django.http import HttpResponse
    from django.template.loader import render_to_string
    
    try:
        # Tentar usar WeasyPrint como alternativa
        import weasyprint
        
        # Preparar dados para o template
        context = {
            'calculation': calculation,
            'employee': calculation.employee,
            'period': calculation.period,
            'company_name': 'Sistema de RH',
            'generated_at': timezone.now()
        }
        
        # Renderizar template HTML
        html_string = render_to_string('folha_pagamento/payslip_pdf.html', context)
        
        # Gerar PDF com WeasyPrint
        pdf_file = weasyprint.HTML(string=html_string).write_pdf()
        
        response = HttpResponse(pdf_file, content_type='application/pdf')
        filename = f"contracheque_{calculation.employee.employee_code}_{calculation.period.reference_year}_{calculation.period.reference_month:02d}.pdf"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        
        return response
        
    except ImportError:
        # Se nem WeasyPrint estiver disponível, gerar um arquivo de texto formatado
        from decimal import Decimal
        
        # Calcular valores adicionais
        hourly_rate = calculation.base_salary / calculation.worked_hours if calculation.worked_hours > 0 else Decimal('0')
        overtime_value = calculation.overtime_hours * hourly_rate * Decimal('1.5')
        
        pdf_content = f"""
═══════════════════════════════════════════════════════════════════════════════
                                CONTRACHEQUE
                              {calculation.period.name}
═══════════════════════════════════════════════════════════════════════════════

EMPRESA: Sistema de RH
PERÍODO: {calculation.period.start_date.strftime('%d/%m/%Y')} a {calculation.period.end_date.strftime('%d/%m/%Y')}
DATA DE PAGAMENTO: {calculation.period.payment_date.strftime('%d/%m/%Y') if calculation.period.payment_date else 'Não definida'}

───────────────────────────────────────────────────────────────────────────────
                            DADOS DO FUNCIONÁRIO
───────────────────────────────────────────────────────────────────────────────

Nome: {calculation.employee.full_name}
Código: {calculation.employee.employee_code}
CPF: {getattr(calculation.employee, 'cpf', 'Não informado')}
Cargo: {calculation.employee.position}
Departamento: {calculation.employee.department}
Data de Admissão: {calculation.employee.hire_date.strftime('%d/%m/%Y')}

───────────────────────────────────────────────────────────────────────────────
                              DETALHES DO CÁLCULO
───────────────────────────────────────────────────────────────────────────────

DESCRIÇÃO                           REFERÊNCIA        VENCIMENTOS    DESCONTOS
───────────────────────────────────────────────────────────────────────────────
Salário Base                        {calculation.worked_hours:>8.2f}h    {calculation.base_salary:>10.2f}
Horas Extras ({calculation.overtime_hours:.2f}h)              {hourly_rate:>8.2f}/h    {overtime_value:>10.2f}
───────────────────────────────────────────────────────────────────────────────
TOTAL BRUTO                                                   {calculation.gross_amount:>10.2f}

INSS                                {calculation.gross_amount:>10.2f}                       {calculation.inss_amount:>10.2f}
IRRF                                {(calculation.gross_amount - calculation.inss_amount):>10.2f}                       {calculation.irrf_amount:>10.2f}
───────────────────────────────────────────────────────────────────────────────
TOTAL DESCONTOS                                                              {calculation.total_deductions:>10.2f}

═══════════════════════════════════════════════════════════════════════════════
VALOR LÍQUIDO A RECEBER                                      R$ {calculation.net_amount:>10.2f}
═══════════════════════════════════════════════════════════════════════════════

INFORMAÇÕES ADICIONAIS:
• Horas Trabalhadas: {calculation.worked_hours}
• Horas Extras: {calculation.overtime_hours}
• FGTS (8%): R$ {calculation.fgts_amount:.2f}
• Base FGTS: R$ {calculation.gross_amount:.2f}

Calculado em: {calculation.calculated_at.strftime('%d/%m/%Y %H:%M') if calculation.calculated_at else 'N/A'}
Por: {calculation.calculated_by.get_full_name() if calculation.calculated_by else 'Sistema'}

───────────────────────────────────────────────────────────────────────────────
Contracheque gerado pelo Sistema de RH em {timezone.now().strftime('%d/%m/%Y às %H:%M')}
═══════════════════════════════════════════════════════════════════════════════
        """
        
        response = HttpResponse(pdf_content, content_type='text/plain; charset=utf-8')
        filename = f"contracheque_{calculation.employee.employee_code}_{calculation.period.reference_year}_{calculation.period.reference_month:02d}.txt"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        
        return response

@login_required
def financial_reports(request):
    """Relatórios financeiros da folha de pagamento"""
    from django.db.models import Sum, Avg, Count, Q
    from django.utils import timezone
    from datetime import datetime, timedelta
    from decimal import Decimal
    from authentication.models import Employee
    
    # Filtros
    year_filter = request.GET.get('year', timezone.now().year)
    month_filter = request.GET.get('month')
    department_filter = request.GET.get('department')
    
    try:
        year_filter = int(year_filter)
    except (ValueError, TypeError):
        year_filter = timezone.now().year
    
    # Query base para cálculos aprovados/pagos
    calculations_query = PayrollCalculation.objects.filter(
        status__in=['aprovado', 'pago'],
        period__reference_year=year_filter
    ).select_related('period', 'employee')
    
    if month_filter:
        try:
            month_filter = int(month_filter)
            calculations_query = calculations_query.filter(period__reference_month=month_filter)
        except (ValueError, TypeError):
            pass
    
    if department_filter:
        calculations_query = calculations_query.filter(employee__department__icontains=department_filter)
    
    # Estatísticas gerais
    total_calculations = calculations_query.count()
    
    # Valores financeiros
    financial_summary = calculations_query.aggregate(
        total_gross=Sum('gross_amount'),
        total_net=Sum('net_amount'),
        total_deductions=Sum('total_deductions'),
        total_inss=Sum('inss_amount'),
        total_irrf=Sum('irrf_amount'),
        total_fgts=Sum('fgts_amount'),
        avg_salary=Avg('base_salary'),
        avg_net=Avg('net_amount')
    )
    
    # Converter None para Decimal zero
    for key, value in financial_summary.items():
        if value is None:
            financial_summary[key] = Decimal('0.00')
    
    # Dados por mês (para gráficos)
    monthly_data = []
    for month in range(1, 13):
        month_calcs = calculations_query.filter(period__reference_month=month)
        month_summary = month_calcs.aggregate(
            total_gross=Sum('gross_amount'),
            total_net=Sum('net_amount'),
            count=Count('id')
        )
        
        monthly_data.append({
            'month': month,
            'month_name': datetime(year_filter, month, 1).strftime('%B'),
            'month_short': datetime(year_filter, month, 1).strftime('%b'),
            'total_gross': month_summary['total_gross'] or Decimal('0.00'),
            'total_net': month_summary['total_net'] or Decimal('0.00'),
            'count': month_summary['count'] or 0
        })
    
    # Dados por departamento
    department_data = calculations_query.values('employee__department').annotate(
        total_gross=Sum('gross_amount'),
        total_net=Sum('net_amount'),
        count=Count('id'),
        avg_salary=Avg('base_salary')
    ).order_by('-total_gross')
    
    # Top funcionários por salário
    top_employees = calculations_query.select_related('employee').order_by('-net_amount')[:10]
    
    # Análise de custos
    cost_analysis = {
        'payroll_cost': financial_summary['total_gross'],
        'tax_cost': financial_summary['total_inss'] + financial_summary['total_irrf'],
        'fgts_cost': financial_summary['total_fgts'],
        'net_payment': financial_summary['total_net'],
        'total_cost': financial_summary['total_gross'] + financial_summary['total_fgts']
    }
    
    # Percentuais
    if cost_analysis['total_cost'] > 0:
        cost_percentages = {
            'payroll_pct': (cost_analysis['payroll_cost'] / cost_analysis['total_cost'] * 100),
            'tax_pct': (cost_analysis['tax_cost'] / cost_analysis['total_cost'] * 100),
            'fgts_pct': (cost_analysis['fgts_cost'] / cost_analysis['total_cost'] * 100)
        }
    else:
        cost_percentages = {'payroll_pct': 0, 'tax_pct': 0, 'fgts_pct': 0}
    
    # Comparação com mês anterior
    previous_month = month_filter - 1 if month_filter and month_filter > 1 else 12
    previous_year = year_filter if month_filter and month_filter > 1 else year_filter - 1
    
    previous_calcs = PayrollCalculation.objects.filter(
        status__in=['aprovado', 'pago'],
        period__reference_year=previous_year,
        period__reference_month=previous_month
    )
    
    previous_summary = previous_calcs.aggregate(
        total_gross=Sum('gross_amount'),
        total_net=Sum('net_amount')
    )
    
    # Calcular variação
    variation = {}
    if previous_summary['total_gross'] and financial_summary['total_gross']:
        variation['gross'] = ((financial_summary['total_gross'] - previous_summary['total_gross']) / 
                             previous_summary['total_gross'] * 100)
    else:
        variation['gross'] = 0
    
    if previous_summary['total_net'] and financial_summary['total_net']:
        variation['net'] = ((financial_summary['total_net'] - previous_summary['total_net']) / 
                           previous_summary['total_net'] * 100)
    else:
        variation['net'] = 0
    
    # Anos disponíveis
    available_years = list(
        PayrollPeriod.objects.values_list('reference_year', flat=True).distinct().order_by('-reference_year')
    )
    
    # Departamentos disponíveis
    available_departments = list(
        Employee.objects.filter(
            payroll_calculations__status__in=['aprovado', 'pago']
        ).values_list('department', flat=True).distinct()
    )
    
    # Meses para filtro
    months = [
        (1, 'Janeiro'), (2, 'Fevereiro'), (3, 'Março'), (4, 'Abril'),
        (5, 'Maio'), (6, 'Junho'), (7, 'Julho'), (8, 'Agosto'),
        (9, 'Setembro'), (10, 'Outubro'), (11, 'Novembro'), (12, 'Dezembro')
    ]
    
    context = {
        'financial_summary': financial_summary,
        'monthly_data': monthly_data,
        'department_data': department_data,
        'top_employees': top_employees,
        'cost_analysis': cost_analysis,
        'cost_percentages': cost_percentages,
        'variation': variation,
        'total_calculations': total_calculations,
        'available_years': available_years,
        'available_departments': available_departments,
        'months': months,
        'current_filters': {
            'year': year_filter,
            'month': month_filter,
            'department': department_filter
        }
    }
    
    return render(request, 'folha_pagamento/financial_reports.html', context)