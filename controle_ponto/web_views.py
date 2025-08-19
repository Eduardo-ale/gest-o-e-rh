"""
Views web para o módulo de controle de ponto
"""
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.db.models import Count, Q
from datetime import date, datetime, timedelta
import json

from .models import TimeRecord, WorkSchedule, EmployeeSchedule
from .services import TimeTrackingService
from authentication.models import Employee


@login_required
def ponto_dashboard(request):
    """Dashboard do controle de ponto"""
    from django.db.models import Count, Q
    from django.utils import timezone
    
    today = timezone.now().date()
    current_time = timezone.now().time()
    
    # Estatísticas avançadas
    total_records_today = TimeRecord.objects.filter(
        timestamp__date=today
    ).count()
    
    # Funcionários que fizeram entrada hoje
    employees_with_entrada = TimeRecord.objects.filter(
        timestamp__date=today,
        record_type='entrada'
    ).values('employee').distinct()
    
    # Funcionários que ainda não saíram (não têm saída após a última entrada)
    employees_present = 0
    for emp_record in employees_with_entrada:
        employee_id = emp_record['employee']
        last_record = TimeRecord.objects.filter(
            employee_id=employee_id,
            timestamp__date=today
        ).order_by('-timestamp').first()
        
        if last_record and last_record.record_type in ['entrada', 'volta_almoco', 'entrada_extra']:
            employees_present += 1
    
    # Calcular atrasos (simplificado - funcionários que entraram após 9h)
    late_arrivals = TimeRecord.objects.filter(
        timestamp__date=today,
        record_type='entrada',
        timestamp__time__gt='09:00:00'
    ).count()
    
    # Registros pendentes de aprovação
    pending_approvals = TimeRecord.objects.filter(
        status='pending'
    ).count()
    
    stats = {
        'total_records_today': total_records_today,
        'employees_present': employees_present,
        'late_arrivals': late_arrivals,
        'pending_approvals': pending_approvals
    }
    
    # Registros recentes com mais informações
    recent_records = TimeRecord.objects.filter(
        timestamp__date=today
    ).select_related('employee').order_by('-timestamp')[:15]
    
    # Informações do usuário atual
    user_profile = getattr(request.user, 'profile', None)
    current_user_employee = None
    user_today_records = []
    
    if user_profile and hasattr(user_profile, 'employee'):
        current_user_employee = user_profile.employee
        user_today_records = TimeRecord.objects.filter(
            employee=current_user_employee,
            timestamp__date=today
        ).order_by('timestamp')
    
    context = {
        'stats': stats,
        'recent_records': recent_records,
        'today': today,
        'current_time': timezone.now(),
        'current_user_employee': current_user_employee,
        'user_today_records': user_today_records,
    }
    
    return render(request, 'controle_ponto/dashboard.html', context)


@login_required
def time_records_list(request):
    """Lista de registros de ponto"""
    records = TimeRecord.objects.all().select_related('employee').order_by('-timestamp')
    
    # Filtros
    date_filter = request.GET.get('date')
    employee_filter = request.GET.get('employee')
    
    if date_filter:
        records = records.filter(timestamp__date=date_filter)
    
    if employee_filter:
        records = records.filter(employee__username__icontains=employee_filter)
    
    context = {
        'records': records[:50],  # Limitar a 50 registros
        'date_filter': date_filter,
        'employee_filter': employee_filter
    }
    
    return render(request, 'controle_ponto/records_list.html', context)


@login_required
def meus_registros(request):
    """Página de registros do usuário logado"""
    from django.core.paginator import Paginator
    from django.db.models import Q
    from datetime import datetime, timedelta
    import calendar
    
    # Obter funcionário do usuário logado
    user_profile = getattr(request.user, 'profile', None)
    if not user_profile or not hasattr(user_profile, 'employee'):
        context = {
            'error': 'Funcionário não encontrado para o usuário logado.',
            'employee': None,
            'records': [],
            'stats': {}
        }
        return render(request, 'controle_ponto/meus_registros.html', context)
    
    employee = user_profile.employee
    
    # Filtros
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    record_type = request.GET.get('record_type')
    status_filter = request.GET.get('status')
    
    # Data padrão: último mês
    if not date_from and not date_to:
        today = timezone.now().date()
        date_from = (today - timedelta(days=30)).strftime('%Y-%m-%d')
        date_to = today.strftime('%Y-%m-%d')
    
    # Query base
    records_query = TimeRecord.objects.filter(employee=employee)
    
    # Aplicar filtros
    if date_from:
        try:
            date_from_obj = datetime.strptime(date_from, '%Y-%m-%d').date()
            records_query = records_query.filter(timestamp__date__gte=date_from_obj)
        except ValueError:
            pass
    
    if date_to:
        try:
            date_to_obj = datetime.strptime(date_to, '%Y-%m-%d').date()
            records_query = records_query.filter(timestamp__date__lte=date_to_obj)
        except ValueError:
            pass
    
    if record_type:
        records_query = records_query.filter(record_type=record_type)
    
    if status_filter:
        records_query = records_query.filter(status=status_filter)
    
    # Ordenar por data/hora decrescente
    records_query = records_query.order_by('-timestamp')
    
    # Paginação
    paginator = Paginator(records_query, 20)  # 20 registros por página
    page_number = request.GET.get('page')
    records_page = paginator.get_page(page_number)
    
    # Estatísticas do período
    stats = _calculate_user_stats(employee, date_from, date_to)
    
    # Registros agrupados por dia para melhor visualização
    records_by_day = {}
    for record in records_page:
        day_key = record.timestamp.date()
        if day_key not in records_by_day:
            records_by_day[day_key] = []
        records_by_day[day_key].append(record)
    
    # Registros de hoje
    today_records = TimeRecord.objects.filter(
        employee=employee,
        timestamp__date=timezone.now().date()
    ).order_by('timestamp')
    
    context = {
        'employee': employee,
        'records_page': records_page,
        'records_by_day': records_by_day,
        'today_records': today_records,
        'stats': stats,
        'filters': {
            'date_from': date_from,
            'date_to': date_to,
            'record_type': record_type,
            'status': status_filter
        },
        'record_types': TimeRecord.RECORD_TYPES,
        'status_choices': TimeRecord.STATUS_CHOICES,
        'current_time': timezone.now(),
    }
    
    return render(request, 'controle_ponto/meus_registros.html', context)


def _calculate_user_stats(employee, date_from, date_to):
    """Calcula estatísticas do usuário para o período"""
    from django.db.models import Count, Q
    from datetime import datetime, timedelta
    
    # Converter strings para objetos date se necessário
    if isinstance(date_from, str):
        date_from = datetime.strptime(date_from, '%Y-%m-%d').date()
    if isinstance(date_to, str):
        date_to = datetime.strptime(date_to, '%Y-%m-%d').date()
    
    # Query base para o período
    period_records = TimeRecord.objects.filter(
        employee=employee,
        timestamp__date__gte=date_from,
        timestamp__date__lte=date_to
    )
    
    # Estatísticas básicas
    total_records = period_records.count()
    
    # Contagem por tipo de registro
    record_type_counts = {}
    for record_type, display_name in TimeRecord.RECORD_TYPES:
        count = period_records.filter(record_type=record_type).count()
        record_type_counts[record_type] = {
            'count': count,
            'display': display_name
        }
    
    # Contagem por status
    status_counts = {}
    for status, display_name in TimeRecord.STATUS_CHOICES:
        count = period_records.filter(status=status).count()
        status_counts[status] = {
            'count': count,
            'display': display_name
        }
    
    # Dias trabalhados (dias com pelo menos uma entrada)
    days_worked = period_records.filter(
        record_type='entrada'
    ).values('timestamp__date').distinct().count()
    
    # Registros pendentes
    pending_records = period_records.filter(status='pending').count()
    
    # Registros ajustados
    adjusted_records = period_records.filter(status='adjusted').count()
    
    # Calcular total de dias no período
    total_days = (date_to - date_from).days + 1
    
    # Calcular dias úteis (segunda a sexta)
    business_days = 0
    current_date = date_from
    while current_date <= date_to:
        if current_date.weekday() < 5:  # 0-4 são segunda a sexta
            business_days += 1
        current_date += timedelta(days=1)
    
    return {
        'total_records': total_records,
        'record_type_counts': record_type_counts,
        'status_counts': status_counts,
        'days_worked': days_worked,
        'pending_records': pending_records,
        'adjusted_records': adjusted_records,
        'total_days': total_days,
        'business_days': business_days,
        'attendance_rate': round((days_worked / business_days * 100), 1) if business_days > 0 else 0
    }


@login_required
def quick_punch(request):
    """Página para bater ponto rapidamente"""
    from django.utils import timezone
    from authentication.models import Employee
    from .services import TimeTrackingService
    from django.core.exceptions import ValidationError
    import json
    
    if request.method == 'POST':
        try:
            # Obter dados do POST
            data = json.loads(request.body) if request.content_type == 'application/json' else request.POST
            
            # Determinar funcionário
            user_profile = getattr(request.user, 'profile', None)
            if not user_profile or not hasattr(user_profile, 'employee'):
                return JsonResponse({
                    'success': False, 
                    'error': 'Funcionário não encontrado para o usuário'
                }, status=400)
            
            employee = user_profile.employee
            
            # Obter dados opcionais
            location = data.get('location', '')
            latitude = data.get('latitude')
            longitude = data.get('longitude')
            record_type = data.get('record_type')  # Opcional - será determinado automaticamente se não fornecido
            
            # Preparar metadados
            metadata = {
                'user_agent': request.META.get('HTTP_USER_AGENT', ''),
                'source_page': 'quick_punch'
            }
            
            if latitude and longitude:
                metadata['coordinates'] = {
                    'latitude': float(latitude),
                    'longitude': float(longitude)
                }
            
            # Obter IP do cliente
            x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
            if x_forwarded_for:
                ip_address = x_forwarded_for.split(',')[0]
            else:
                ip_address = request.META.get('REMOTE_ADDR')
            
            # Usar o serviço para registrar o ponto
            service = TimeTrackingService()
            time_record = service.record_time(
                employee=employee,
                timestamp=timezone.now(),
                record_type=record_type,  # Se None, será determinado automaticamente
                source='web',
                location=location,
                ip_address=ip_address,
                user=request.user,
                metadata=metadata
            )
            
            # Buscar próximo tipo esperado
            next_expected_type = _get_next_expected_record_type(employee)
            
            return JsonResponse({
                'success': True,
                'message': f'Ponto registrado com sucesso!',
                'record': {
                    'id': str(time_record.id),
                    'type': time_record.record_type,
                    'type_display': time_record.get_record_type_display(),
                    'timestamp': time_record.timestamp.strftime('%H:%M:%S'),
                    'date': time_record.timestamp.strftime('%d/%m/%Y'),
                    'location': time_record.location
                },
                'next_expected_type': next_expected_type
            })
            
        except ValidationError as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=400)
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': f'Erro interno: {str(e)}'
            }, status=500)
    
    # GET request - renderizar página
    user_profile = getattr(request.user, 'profile', None)
    employee = None
    if user_profile and hasattr(user_profile, 'employee'):
        employee = user_profile.employee
    
    # Buscar registros do dia atual
    today_records = []
    next_expected_type = None
    if employee:
        today_records = TimeRecord.objects.filter(
            employee=employee,
            timestamp__date=timezone.now().date()
        ).order_by('timestamp')
        next_expected_type = _get_next_expected_record_type(employee)
    
    context = {
        'employee': employee,
        'today_records': today_records,
        'next_expected_type': next_expected_type,
        'current_time': timezone.now(),
    }
    
    return render(request, 'controle_ponto/quick_punch.html', context)


def _get_next_expected_record_type(employee):
    """Determina o próximo tipo de registro esperado para o funcionário"""
    from django.utils import timezone
    
    # Buscar último registro do dia
    today_records = TimeRecord.objects.filter(
        employee=employee,
        timestamp__date=timezone.now().date(),
        status='valid'
    ).order_by('timestamp')
    
    if not today_records.exists():
        return {
            'type': 'entrada',
            'display': 'Entrada',
            'description': 'Primeiro registro do dia'
        }
    
    last_record = today_records.last()
    
    # Mapeamento do próximo tipo esperado
    next_type_map = {
        'entrada': {
            'type': 'saida_almoco',
            'display': 'Saída para Almoço',
            'description': 'Registrar saída para almoço'
        },
        'saida_almoco': {
            'type': 'volta_almoco',
            'display': 'Volta do Almoço',
            'description': 'Registrar volta do almoço'
        },
        'volta_almoco': {
            'type': 'saida',
            'display': 'Saída',
            'description': 'Registrar saída do trabalho'
        },
        'saida': {
            'type': 'entrada_extra',
            'display': 'Entrada Extra',
            'description': 'Registrar entrada para hora extra'
        },
        'entrada_extra': {
            'type': 'saida_extra',
            'display': 'Saída Extra',
            'description': 'Registrar saída da hora extra'
        },
        'saida_extra': {
            'type': 'entrada_extra',
            'display': 'Entrada Extra',
            'description': 'Registrar nova entrada para hora extra'
        }
    }
    
    return next_type_map.get(last_record.record_type, {
        'type': 'entrada',
        'display': 'Entrada',
        'description': 'Próximo registro'
    })