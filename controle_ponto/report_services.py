from datetime import datetime, date, timedelta
from decimal import Decimal
from typing import List, Dict, Optional, Tuple
from django.utils import timezone
from django.db.models import Q, Sum, Avg, Count, F
from django.db.models.functions import TruncDate, TruncWeek, TruncMonth
from authentication.models import Employee
from .models import TimeRecord, WorkedHours, EmployeeSchedule, TimeRule


class TimeReportService:
    """Serviço para geração de relatórios de ponto e jornada"""
    
    def generate_period_report(
        self,
        start_date: date,
        end_date: date,
        employee_id: str = None,
        department: str = None,
        include_details: bool = True
    ) -> Dict:
        """
        Gera relatório de ponto por período
        
        Args:
            start_date: Data inicial do período
            end_date: Data final do período
            employee_id: ID do funcionário (opcional)
            department: Departamento (opcional)
            include_details: Incluir detalhes diários
            
        Returns:
            Dict: Relatório completo do período
        """
        # Construir queryset base
        queryset = WorkedHours.objects.filter(
            date__range=[start_date, end_date]
        ).select_related('employee')
        
        # Aplicar filtros
        if employee_id:
            queryset = queryset.filter(employee_id=employee_id)
        
        if department:
            queryset = queryset.filter(employee__department=department)
        
        # Calcular totais
        summary = queryset.aggregate(
            total_days=Count('id'),
            total_regular_hours=Sum('regular_hours'),
            total_overtime_hours=Sum('overtime_hours'),
            total_night_hours=Sum('night_hours'),
            total_holiday_hours=Sum('holiday_hours'),
            total_absence_hours=Sum('absence_hours'),
            total_worked_hours=Sum('total_hours'),
            avg_daily_hours=Avg('total_hours'),
            days_with_inconsistencies=Count('id', filter=Q(has_inconsistencies=True)),
            incomplete_days=Count('id', filter=Q(is_complete=False))
        )
        
        # Calcular estatísticas por funcionário
        employee_stats = self._calculate_employee_statistics(
            queryset, start_date, end_date
        )
        
        # Buscar detalhes diários se solicitado
        daily_details = []
        if include_details:
            daily_details = self._get_daily_details(queryset)
        
        # Aplicar regras de banco de horas
        bank_hours_summary = self._apply_bank_hours_rules(
            queryset, start_date, end_date
        )
        
        # Detectar inconsistências
        inconsistencies = self._detect_inconsistencies(
            queryset, start_date, end_date
        )
        
        return {
            'period': {
                'start_date': start_date,
                'end_date': end_date,
                'total_days': (end_date - start_date).days + 1
            },
            'filters': {
                'employee_id': employee_id,
                'department': department
            },
            'summary': {
                'total_days_worked': summary['total_days'] or 0,
                'total_regular_hours': float(summary['total_regular_hours'] or 0),
                'total_overtime_hours': float(summary['total_overtime_hours'] or 0),
                'total_night_hours': float(summary['total_night_hours'] or 0),
                'total_holiday_hours': float(summary['total_holiday_hours'] or 0),
                'total_absence_hours': float(summary['total_absence_hours'] or 0),
                'total_worked_hours': float(summary['total_worked_hours'] or 0),
                'average_daily_hours': float(summary['avg_daily_hours'] or 0),
                'days_with_inconsistencies': summary['days_with_inconsistencies'] or 0,
                'incomplete_days': summary['incomplete_days'] or 0,
                'completion_rate': self._calculate_completion_rate(summary)
            },
            'employee_statistics': employee_stats,
            'bank_hours': bank_hours_summary,
            'inconsistencies': inconsistencies,
            'daily_details': daily_details,
            'generated_at': timezone.now()
        }
    
    def generate_employee_report(
        self,
        employee_id: str,
        start_date: date,
        end_date: date
    ) -> Dict:
        """
        Gera relatório detalhado de um funcionário
        
        Args:
            employee_id: ID do funcionário
            start_date: Data inicial
            end_date: Data final
            
        Returns:
            Dict: Relatório detalhado do funcionário
        """
        try:
            employee = Employee.objects.get(id=employee_id)
        except Employee.DoesNotExist:
            raise ValueError("Funcionário não encontrado")
        
        # Buscar horas trabalhadas
        worked_hours = WorkedHours.objects.filter(
            employee=employee,
            date__range=[start_date, end_date]
        ).order_by('date')
        
        # Buscar registros de ponto
        time_records = TimeRecord.objects.filter(
            employee=employee,
            timestamp__date__range=[start_date, end_date]
        ).order_by('timestamp')
        
        # Calcular estatísticas
        stats = worked_hours.aggregate(
            total_days=Count('id'),
            total_regular_hours=Sum('regular_hours'),
            total_overtime_hours=Sum('overtime_hours'),
            total_night_hours=Sum('night_hours'),
            total_holiday_hours=Sum('holiday_hours'),
            total_absence_hours=Sum('absence_hours'),
            total_worked_hours=Sum('total_hours'),
            days_with_inconsistencies=Count('id', filter=Q(has_inconsistencies=True)),
            incomplete_days=Count('id', filter=Q(is_complete=False))
        )
        
        # Agrupar por semana
        weekly_summary = self._get_weekly_summary(worked_hours)
        
        # Buscar jornada atual
        current_schedule = self._get_employee_current_schedule(employee)
        
        # Calcular banco de horas
        bank_hours = self._calculate_employee_bank_hours(
            employee, start_date, end_date
        )
        
        # Detectar padrões e anomalias
        patterns = self._analyze_employee_patterns(worked_hours, time_records)
        
        return {
            'employee': {
                'id': str(employee.id),
                'name': employee.full_name,
                'employee_code': employee.employee_code,
                'department': employee.department,
                'position': employee.position
            },
            'period': {
                'start_date': start_date,
                'end_date': end_date,
                'total_days': (end_date - start_date).days + 1
            },
            'current_schedule': current_schedule,
            'summary': {
                'total_days_worked': stats['total_days'] or 0,
                'total_regular_hours': float(stats['total_regular_hours'] or 0),
                'total_overtime_hours': float(stats['total_overtime_hours'] or 0),
                'total_night_hours': float(stats['total_night_hours'] or 0),
                'total_holiday_hours': float(stats['total_holiday_hours'] or 0),
                'total_absence_hours': float(stats['total_absence_hours'] or 0),
                'total_worked_hours': float(stats['total_worked_hours'] or 0),
                'days_with_inconsistencies': stats['days_with_inconsistencies'] or 0,
                'incomplete_days': stats['incomplete_days'] or 0
            },
            'weekly_summary': weekly_summary,
            'bank_hours': bank_hours,
            'patterns_analysis': patterns,
            'daily_records': [
                {
                    'date': wh.date,
                    'regular_hours': float(wh.regular_hours),
                    'overtime_hours': float(wh.overtime_hours),
                    'night_hours': float(wh.night_hours),
                    'total_hours': float(wh.total_hours),
                    'is_complete': wh.is_complete,
                    'has_inconsistencies': wh.has_inconsistencies,
                    'observations': wh.observations,
                    'time_records': [
                        {
                            'timestamp': tr.timestamp,
                            'record_type': tr.record_type,
                            'record_type_display': tr.get_record_type_display(),
                            'status': tr.status
                        }
                        for tr in time_records.filter(timestamp__date=wh.date)
                    ]
                }
                for wh in worked_hours
            ],
            'generated_at': timezone.now()
        }
    
    def generate_department_report(
        self,
        department: str,
        start_date: date,
        end_date: date
    ) -> Dict:
        """
        Gera relatório por departamento
        
        Args:
            department: Nome do departamento
            start_date: Data inicial
            end_date: Data final
            
        Returns:
            Dict: Relatório do departamento
        """
        # Buscar funcionários do departamento
        employees = Employee.objects.filter(
            department=department,
            status='ativo'
        )
        
        if not employees.exists():
            raise ValueError("Departamento não encontrado ou sem funcionários ativos")
        
        # Buscar horas trabalhadas do departamento
        worked_hours = WorkedHours.objects.filter(
            employee__in=employees,
            date__range=[start_date, end_date]
        ).select_related('employee')
        
        # Calcular estatísticas gerais
        dept_stats = worked_hours.aggregate(
            total_employees=Count('employee', distinct=True),
            total_days=Count('id'),
            total_regular_hours=Sum('regular_hours'),
            total_overtime_hours=Sum('overtime_hours'),
            total_night_hours=Sum('night_hours'),
            total_holiday_hours=Sum('holiday_hours'),
            total_absence_hours=Sum('absence_hours'),
            total_worked_hours=Sum('total_hours'),
            avg_daily_hours=Avg('total_hours'),
            days_with_inconsistencies=Count('id', filter=Q(has_inconsistencies=True)),
            incomplete_days=Count('id', filter=Q(is_complete=False))
        )
        
        # Estatísticas por funcionário
        employee_breakdown = []
        for employee in employees:
            emp_hours = worked_hours.filter(employee=employee)
            emp_stats = emp_hours.aggregate(
                total_days=Count('id'),
                total_regular_hours=Sum('regular_hours'),
                total_overtime_hours=Sum('overtime_hours'),
                total_worked_hours=Sum('total_hours'),
                days_with_inconsistencies=Count('id', filter=Q(has_inconsistencies=True))
            )
            
            employee_breakdown.append({
                'employee': {
                    'id': str(employee.id),
                    'name': employee.full_name,
                    'employee_code': employee.employee_code,
                    'position': employee.position
                },
                'statistics': {
                    'total_days_worked': emp_stats['total_days'] or 0,
                    'total_regular_hours': float(emp_stats['total_regular_hours'] or 0),
                    'total_overtime_hours': float(emp_stats['total_overtime_hours'] or 0),
                    'total_worked_hours': float(emp_stats['total_worked_hours'] or 0),
                    'days_with_inconsistencies': emp_stats['days_with_inconsistencies'] or 0,
                    'avg_daily_hours': float(emp_stats['total_worked_hours'] or 0) / max(emp_stats['total_days'] or 1, 1)
                }
            })
        
        # Ranking de horas extras
        overtime_ranking = sorted(
            employee_breakdown,
            key=lambda x: x['statistics']['total_overtime_hours'],
            reverse=True
        )[:10]
        
        # Análise de tendências
        trends = self._analyze_department_trends(worked_hours, start_date, end_date)
        
        return {
            'department': department,
            'period': {
                'start_date': start_date,
                'end_date': end_date,
                'total_days': (end_date - start_date).days + 1
            },
            'summary': {
                'total_employees': dept_stats['total_employees'] or 0,
                'total_days_worked': dept_stats['total_days'] or 0,
                'total_regular_hours': float(dept_stats['total_regular_hours'] or 0),
                'total_overtime_hours': float(dept_stats['total_overtime_hours'] or 0),
                'total_night_hours': float(dept_stats['total_night_hours'] or 0),
                'total_holiday_hours': float(dept_stats['total_holiday_hours'] or 0),
                'total_absence_hours': float(dept_stats['total_absence_hours'] or 0),
                'total_worked_hours': float(dept_stats['total_worked_hours'] or 0),
                'average_daily_hours': float(dept_stats['avg_daily_hours'] or 0),
                'days_with_inconsistencies': dept_stats['days_with_inconsistencies'] or 0,
                'incomplete_days': dept_stats['incomplete_days'] or 0
            },
            'employee_breakdown': employee_breakdown,
            'overtime_ranking': overtime_ranking,
            'trends_analysis': trends,
            'generated_at': timezone.now()
        }
    
    def apply_bank_hours_rules(
        self,
        employee_id: str,
        start_date: date,
        end_date: date
    ) -> Dict:
        """
        Aplica regras de banco de horas para um funcionário
        
        Args:
            employee_id: ID do funcionário
            start_date: Data inicial
            end_date: Data final
            
        Returns:
            Dict: Resultado da aplicação das regras
        """
        try:
            employee = Employee.objects.get(id=employee_id)
        except Employee.DoesNotExist:
            raise ValueError("Funcionário não encontrado")
        
        # Buscar horas trabalhadas do período
        worked_hours = WorkedHours.objects.filter(
            employee=employee,
            date__range=[start_date, end_date]
        ).order_by('date')
        
        # Buscar regras de banco de horas vigentes
        bank_rules = TimeRule.objects.filter(
            rule_type='overtime',
            is_active=True,
            effective_from__lte=end_date
        ).filter(
            Q(effective_until__isnull=True) | Q(effective_until__gte=start_date)
        )
        
        # Calcular saldo inicial (período anterior)
        previous_balance = self._get_previous_bank_balance(employee, start_date)
        
        # Processar cada dia
        daily_calculations = []
        running_balance = previous_balance
        
        for wh in worked_hours:
            daily_calc = self._calculate_daily_bank_hours(
                wh, bank_rules, running_balance
            )
            daily_calculations.append(daily_calc)
            running_balance = daily_calc['new_balance']
        
        # Calcular totais do período
        total_overtime = sum(dc['overtime_hours'] for dc in daily_calculations)
        total_compensated = sum(dc['compensated_hours'] for dc in daily_calculations)
        total_banked = sum(dc['banked_hours'] for dc in daily_calculations)
        
        return {
            'employee': {
                'id': str(employee.id),
                'name': employee.full_name,
                'employee_code': employee.employee_code
            },
            'period': {
                'start_date': start_date,
                'end_date': end_date
            },
            'balance': {
                'previous_balance': float(previous_balance),
                'period_overtime': float(total_overtime),
                'period_compensated': float(total_compensated),
                'period_banked': float(total_banked),
                'final_balance': float(running_balance)
            },
            'daily_calculations': daily_calculations,
            'applied_rules': [
                {
                    'id': str(rule.id),
                    'name': rule.name,
                    'description': rule.description,
                    'value': float(rule.value)
                }
                for rule in bank_rules
            ],
            'generated_at': timezone.now()
        }
    
    def detect_inconsistencies(
        self,
        start_date: date,
        end_date: date,
        employee_id: str = None,
        department: str = None
    ) -> Dict:
        """
        Detecta inconsistências nos registros de ponto
        
        Args:
            start_date: Data inicial
            end_date: Data final
            employee_id: ID do funcionário (opcional)
            department: Departamento (opcional)
            
        Returns:
            Dict: Relatório de inconsistências
        """
        # Construir queryset
        queryset = TimeRecord.objects.filter(
            timestamp__date__range=[start_date, end_date]
        ).select_related('employee')
        
        if employee_id:
            queryset = queryset.filter(employee_id=employee_id)
        
        if department:
            queryset = queryset.filter(employee__department=department)
        
        inconsistencies = []
        
        # Agrupar por funcionário e data
        from itertools import groupby
        
        records_by_employee_date = {}
        for record in queryset.order_by('employee', 'timestamp__date', 'timestamp'):
            key = (record.employee.id, record.timestamp.date())
            if key not in records_by_employee_date:
                records_by_employee_date[key] = []
            records_by_employee_date[key].append(record)
        
        # Analisar cada grupo
        for (employee_id, date), records in records_by_employee_date.items():
            employee = records[0].employee
            
            # Verificar sequência lógica
            sequence_issues = self._check_sequence_inconsistencies(records)
            if sequence_issues:
                inconsistencies.extend([
                    {
                        'type': 'sequence_error',
                        'severity': 'high',
                        'employee': {
                            'id': str(employee.id),
                            'name': employee.full_name,
                            'employee_code': employee.employee_code
                        },
                        'date': date,
                        'description': issue,
                        'records_involved': [str(r.id) for r in records]
                    }
                    for issue in sequence_issues
                ])
            
            # Verificar horários inconsistentes
            time_issues = self._check_time_inconsistencies(records, employee, date)
            if time_issues:
                inconsistencies.extend([
                    {
                        'type': 'time_inconsistency',
                        'severity': 'medium',
                        'employee': {
                            'id': str(employee.id),
                            'name': employee.full_name,
                            'employee_code': employee.employee_code
                        },
                        'date': date,
                        'description': issue,
                        'records_involved': [str(r.id) for r in records]
                    }
                    for issue in time_issues
                ])
            
            # Verificar registros duplicados
            duplicate_issues = self._check_duplicate_records(records)
            if duplicate_issues:
                inconsistencies.extend([
                    {
                        'type': 'duplicate_record',
                        'severity': 'high',
                        'employee': {
                            'id': str(employee.id),
                            'name': employee.full_name,
                            'employee_code': employee.employee_code
                        },
                        'date': date,
                        'description': issue,
                        'records_involved': [str(r.id) for r in records]
                    }
                    for issue in duplicate_issues
                ])
        
        # Agrupar por tipo e severidade
        inconsistencies_by_type = {}
        inconsistencies_by_severity = {'high': 0, 'medium': 0, 'low': 0}
        
        for inc in inconsistencies:
            inc_type = inc['type']
            if inc_type not in inconsistencies_by_type:
                inconsistencies_by_type[inc_type] = 0
            inconsistencies_by_type[inc_type] += 1
            inconsistencies_by_severity[inc['severity']] += 1
        
        return {
            'period': {
                'start_date': start_date,
                'end_date': end_date
            },
            'filters': {
                'employee_id': employee_id,
                'department': department
            },
            'summary': {
                'total_inconsistencies': len(inconsistencies),
                'by_type': inconsistencies_by_type,
                'by_severity': inconsistencies_by_severity
            },
            'inconsistencies': inconsistencies,
            'generated_at': timezone.now()
        }
    
    def _calculate_employee_statistics(
        self, 
        queryset, 
        start_date: date, 
        end_date: date
    ) -> List[Dict]:
        """Calcula estatísticas por funcionário"""
        employee_stats = []
        
        # Agrupar por funcionário e calcular estatísticas
        employee_data = queryset.values('employee').annotate(
            total_days=Count('id'),
            total_regular_hours=Sum('regular_hours'),
            total_overtime_hours=Sum('overtime_hours'),
            total_worked_hours=Sum('total_hours'),
            days_with_inconsistencies=Count('id', filter=Q(has_inconsistencies=True))
        )
        
        for emp_data in employee_data:
            try:
                employee = Employee.objects.get(id=emp_data['employee'])
            except Employee.DoesNotExist:
                continue
            
            employee_stats.append({
                'employee': {
                    'id': str(employee.id),
                    'name': employee.full_name,
                    'employee_code': employee.employee_code,
                    'department': employee.department
                },
                'statistics': {
                    'total_days_worked': emp_data['total_days'] or 0,
                    'total_regular_hours': float(emp_data['total_regular_hours'] or 0),
                    'total_overtime_hours': float(emp_data['total_overtime_hours'] or 0),
                    'total_worked_hours': float(emp_data['total_worked_hours'] or 0),
                    'days_with_inconsistencies': emp_data['days_with_inconsistencies'] or 0,
                    'avg_daily_hours': float(emp_data['total_worked_hours'] or 0) / max(emp_data['total_days'] or 1, 1)
                }
            })
        
        return sorted(employee_stats, key=lambda x: x['employee']['name'])
    
    def _get_daily_details(self, queryset) -> List[Dict]:
        """Busca detalhes diários"""
        return [
            {
                'employee': {
                    'id': str(wh.employee.id),
                    'name': wh.employee.full_name,
                    'employee_code': wh.employee.employee_code
                },
                'date': wh.date,
                'regular_hours': float(wh.regular_hours),
                'overtime_hours': float(wh.overtime_hours),
                'night_hours': float(wh.night_hours),
                'total_hours': float(wh.total_hours),
                'is_complete': wh.is_complete,
                'has_inconsistencies': wh.has_inconsistencies,
                'observations': wh.observations
            }
            for wh in queryset.order_by('employee__full_name', 'date')
        ]
    
    def _apply_bank_hours_rules(
        self, 
        queryset, 
        start_date: date, 
        end_date: date
    ) -> Dict:
        """Aplica regras de banco de horas"""
        # Implementação simplificada - pode ser expandida
        total_overtime = queryset.aggregate(
            total=Sum('overtime_hours')
        )['total'] or Decimal('0.00')
        
        return {
            'total_overtime_generated': float(total_overtime),
            'total_compensated': 0.0,  # TODO: Implementar lógica de compensação
            'balance': float(total_overtime)
        }
    
    def _detect_inconsistencies(
        self, 
        queryset, 
        start_date: date, 
        end_date: date
    ) -> List[Dict]:
        """Detecta inconsistências básicas"""
        inconsistencies = []
        
        # Buscar dias com inconsistências marcadas
        inconsistent_days = queryset.filter(has_inconsistencies=True)
        
        for day in inconsistent_days:
            inconsistencies.append({
                'type': 'marked_inconsistency',
                'employee': {
                    'id': str(day.employee.id),
                    'name': day.employee.full_name
                },
                'date': day.date,
                'description': day.observations or 'Inconsistência detectada automaticamente'
            })
        
        return inconsistencies
    
    def _calculate_completion_rate(self, summary: Dict) -> float:
        """Calcula taxa de completude"""
        total_days = summary.get('total_days', 0)
        incomplete_days = summary.get('incomplete_days', 0)
        
        if total_days == 0:
            return 0.0
        
        complete_days = total_days - incomplete_days
        return (complete_days / total_days) * 100
    
    # Métodos auxiliares para relatório detalhado do funcionário
    
    def _get_weekly_summary(self, worked_hours) -> List[Dict]:
        """Agrupa horas por semana"""
        weekly_data = worked_hours.annotate(
            week=TruncWeek('date')
        ).values('week').annotate(
            total_days=Count('id'),
            total_regular_hours=Sum('regular_hours'),
            total_overtime_hours=Sum('overtime_hours'),
            total_worked_hours=Sum('total_hours')
        ).order_by('week')
        
        return [
            {
                'week_start': week['week'],
                'total_days_worked': week['total_days'],
                'total_regular_hours': float(week['total_regular_hours'] or 0),
                'total_overtime_hours': float(week['total_overtime_hours'] or 0),
                'total_worked_hours': float(week['total_worked_hours'] or 0)
            }
            for week in weekly_data
        ]
    
    def _get_employee_current_schedule(self, employee: Employee) -> Optional[Dict]:
        """Busca jornada atual do funcionário"""
        current_schedule = EmployeeSchedule.objects.filter(
            employee=employee,
            is_active=True,
            effective_from__lte=timezone.now().date()
        ).filter(
            Q(effective_until__isnull=True) | 
            Q(effective_until__gte=timezone.now().date())
        ).select_related('work_schedule').first()
        
        if current_schedule:
            return {
                'id': str(current_schedule.id),
                'name': current_schedule.work_schedule.name,
                'start_time': current_schedule.work_schedule.start_time,
                'end_time': current_schedule.work_schedule.end_time,
                'daily_hours': current_schedule.work_schedule.get_daily_hours(),
                'work_days': current_schedule.work_schedule.work_days
            }
        
        return None
    
    def _calculate_employee_bank_hours(
        self, 
        employee: Employee, 
        start_date: date, 
        end_date: date
    ) -> Dict:
        """Calcula banco de horas do funcionário"""
        # Implementação simplificada
        worked_hours = WorkedHours.objects.filter(
            employee=employee,
            date__range=[start_date, end_date]
        )
        
        total_overtime = worked_hours.aggregate(
            total=Sum('overtime_hours')
        )['total'] or Decimal('0.00')
        
        return {
            'period_overtime': float(total_overtime),
            'compensated_hours': 0.0,  # TODO: Implementar
            'current_balance': float(total_overtime)
        }
    
    def _analyze_employee_patterns(
        self, 
        worked_hours, 
        time_records
    ) -> Dict:
        """Analisa padrões do funcionário"""
        # Análise básica de padrões
        patterns = {
            'most_common_arrival_time': None,
            'most_common_departure_time': None,
            'average_daily_hours': 0.0,
            'punctuality_score': 0.0,
            'overtime_frequency': 0.0,
            'inconsistency_rate': 0.0
        }
        
        if not worked_hours.exists():
            return patterns
        
        # Calcular média de horas diárias
        avg_hours = worked_hours.aggregate(avg=Avg('total_hours'))['avg']
        patterns['average_daily_hours'] = float(avg_hours or 0)
        
        # Calcular frequência de horas extras
        total_days = worked_hours.count()
        overtime_days = worked_hours.filter(overtime_hours__gt=0).count()
        patterns['overtime_frequency'] = (overtime_days / total_days * 100) if total_days > 0 else 0
        
        # Calcular taxa de inconsistências
        inconsistent_days = worked_hours.filter(has_inconsistencies=True).count()
        patterns['inconsistency_rate'] = (inconsistent_days / total_days * 100) if total_days > 0 else 0
        
        # Analisar horários mais comuns
        entrada_records = time_records.filter(record_type='entrada')
        saida_records = time_records.filter(record_type='saida')
        
        if entrada_records.exists():
            # Calcular horário de entrada mais comum
            arrival_times = [r.timestamp.time() for r in entrada_records]
            if arrival_times:
                # Simplificado: usar o primeiro horário como mais comum
                patterns['most_common_arrival_time'] = arrival_times[0].strftime('%H:%M')
        
        if saida_records.exists():
            # Calcular horário de saída mais comum
            departure_times = [r.timestamp.time() for r in saida_records]
            if departure_times:
                # Simplificado: usar o primeiro horário como mais comum
                patterns['most_common_departure_time'] = departure_times[0].strftime('%H:%M')
        
        # Calcular pontuação de pontualidade (simplificado)
        # Baseado na taxa de dias sem inconsistências
        patterns['punctuality_score'] = 100 - patterns['inconsistency_rate']
        
        return patterns
    
    def _get_previous_bank_balance(self, employee: Employee, start_date: date) -> Decimal:
        """Busca saldo anterior do banco de horas"""
        # Implementação simplificada - buscar total de horas extras até a data
        previous_overtime = WorkedHours.objects.filter(
            employee=employee,
            date__lt=start_date
        ).aggregate(
            total=Sum('overtime_hours')
        )['total'] or Decimal('0.00')
        
        return previous_overtime
    
    def _calculate_daily_bank_hours(
        self, 
        worked_hours: WorkedHours, 
        bank_rules, 
        current_balance: Decimal
    ) -> Dict:
        """Calcula banco de horas para um dia específico"""
        overtime_hours = worked_hours.overtime_hours
        compensated_hours = Decimal('0.00')
        banked_hours = overtime_hours
        
        # Aplicar regras de banco de horas
        for rule in bank_rules:
            if rule.is_effective(worked_hours.date):
                if rule.calculation_type == 'percentage':
                    # Percentual das horas extras vai para compensação
                    compensation_rate = rule.value / 100
                    compensated_hours = overtime_hours * compensation_rate
                    banked_hours = overtime_hours - compensated_hours
                elif rule.calculation_type == 'hours':
                    # Limite máximo de horas que podem ser bancadas por dia
                    max_bank_hours = rule.value
                    if overtime_hours > max_bank_hours:
                        banked_hours = max_bank_hours
                        compensated_hours = overtime_hours - max_bank_hours
        
        new_balance = current_balance + banked_hours - compensated_hours
        
        return {
            'date': worked_hours.date,
            'overtime_hours': float(overtime_hours),
            'compensated_hours': float(compensated_hours),
            'banked_hours': float(banked_hours),
            'previous_balance': float(current_balance),
            'new_balance': float(new_balance)
        }
    
    def _analyze_department_trends(
        self, 
        worked_hours, 
        start_date: date, 
        end_date: date
    ) -> Dict:
        """Analisa tendências do departamento"""
        # Agrupar por semana para análise de tendências
        weekly_data = worked_hours.annotate(
            week=TruncWeek('date')
        ).values('week').annotate(
            total_hours=Sum('total_hours'),
            total_overtime=Sum('overtime_hours'),
            avg_daily_hours=Avg('total_hours')
        ).order_by('week')
        
        trends = {
            'weekly_progression': list(weekly_data),
            'overtime_trend': 'stable',
            'productivity_trend': 'stable',
            'peak_days': [],
            'low_days': []
        }
        
        if len(weekly_data) >= 2:
            # Calcular tendência de horas extras
            first_week_overtime = weekly_data[0]['total_overtime'] or 0
            last_week_overtime = weekly_data[-1]['total_overtime'] or 0
            
            if last_week_overtime > first_week_overtime * 1.1:
                trends['overtime_trend'] = 'increasing'
            elif last_week_overtime < first_week_overtime * 0.9:
                trends['overtime_trend'] = 'decreasing'
        
        # Identificar dias de pico e baixa
        daily_totals = worked_hours.values('date').annotate(
            total_hours=Sum('total_hours')
        ).order_by('-total_hours')
        
        if daily_totals:
            trends['peak_days'] = list(daily_totals[:3])  # Top 3 dias
            trends['low_days'] = list(daily_totals[-3:])  # Bottom 3 dias
        
        return trends
    
    def _check_sequence_inconsistencies(self, records: List[TimeRecord]) -> List[str]:
        """Verifica inconsistências de sequência nos registros"""
        issues = []
        
        if not records:
            return issues
        
        # Verificar se há registros órfãos
        record_types = [r.record_type for r in records]
        
        # Primeiro registro deve ser entrada
        if record_types[0] != 'entrada':
            issues.append("Primeiro registro do dia não é uma entrada")
        
        # Verificar sequência lógica
        expected_sequences = {
            'entrada': ['saida_almoco', 'saida'],
            'saida_almoco': ['volta_almoco'],
            'volta_almoco': ['saida', 'saida_almoco'],
            'saida': ['entrada_extra'],
            'entrada_extra': ['saida_extra'],
            'saida_extra': ['entrada_extra'],
        }
        
        for i in range(len(records) - 1):
            current_type = records[i].record_type
            next_type = records[i + 1].record_type
            
            expected_next = expected_sequences.get(current_type, [])
            if next_type not in expected_next:
                issues.append(
                    f"Sequência inválida: {current_type} seguido de {next_type}"
                )
        
        # Verificar se há saídas sem entradas correspondentes
        entrada_count = record_types.count('entrada') + record_types.count('entrada_extra')
        saida_count = record_types.count('saida') + record_types.count('saida_extra')
        
        if saida_count > entrada_count:
            issues.append("Mais saídas do que entradas registradas")
        
        return issues
    
    def _check_time_inconsistencies(
        self, 
        records: List[TimeRecord], 
        employee: Employee, 
        date: date
    ) -> List[str]:
        """Verifica inconsistências de horário"""
        issues = []
        
        if not records:
            return issues
        
        # Buscar jornada do funcionário
        schedule = self._get_employee_current_schedule(employee)
        if not schedule:
            return issues
        
        # Verificar horários muito fora do padrão
        for record in records:
            record_time = record.timestamp.time()
            
            if record.record_type == 'entrada':
                expected_time = schedule['start_time']
                # Tolerância de 2 horas
                tolerance = timedelta(hours=2)
                
                expected_datetime = datetime.combine(date, expected_time)
                record_datetime = datetime.combine(date, record_time)
                
                if abs(record_datetime - expected_datetime) > tolerance:
                    issues.append(
                        f"Entrada muito fora do horário esperado: "
                        f"{record_time} (esperado: {expected_time})"
                    )
            
            elif record.record_type == 'saida':
                expected_time = schedule['end_time']
                tolerance = timedelta(hours=3)  # Maior tolerância para saída
                
                expected_datetime = datetime.combine(date, expected_time)
                record_datetime = datetime.combine(date, record_time)
                
                if abs(record_datetime - expected_datetime) > tolerance:
                    issues.append(
                        f"Saída muito fora do horário esperado: "
                        f"{record_time} (esperado: {expected_time})"
                    )
        
        # Verificar intervalos muito longos entre registros
        for i in range(len(records) - 1):
            current_record = records[i]
            next_record = records[i + 1]
            
            time_diff = next_record.timestamp - current_record.timestamp
            
            # Se intervalo for maior que 12 horas, pode ser inconsistência
            if time_diff > timedelta(hours=12):
                issues.append(
                    f"Intervalo muito longo entre registros: "
                    f"{current_record.get_record_type_display()} às "
                    f"{current_record.timestamp.time()} e "
                    f"{next_record.get_record_type_display()} às "
                    f"{next_record.timestamp.time()}"
                )
        
        return issues
    
    def _check_duplicate_records(self, records: List[TimeRecord]) -> List[str]:
        """Verifica registros duplicados"""
        issues = []
        
        # Verificar registros muito próximos (menos de 2 minutos)
        for i in range(len(records) - 1):
            current_record = records[i]
            next_record = records[i + 1]
            
            time_diff = next_record.timestamp - current_record.timestamp
            
            if time_diff < timedelta(minutes=2):
                issues.append(
                    f"Registros muito próximos: "
                    f"{current_record.get_record_type_display()} às "
                    f"{current_record.timestamp.time()} e "
                    f"{next_record.get_record_type_display()} às "
                    f"{next_record.timestamp.time()}"
                )
        
        return issues
    
    def _analyze_patterns(self, employee_id: str, start_date: date, end_date: date) -> Dict:
        """Analisa padrões de comportamento do funcionário"""
        patterns = {
            'overtime_frequency': 0,
            'late_arrivals': 0,
            'early_departures': 0
        }
        
        # Analisar registros de entrada
        entrada_records = time_records.filter(record_type='entrada')
        if entrada_records.exists():
            # Calcular horário mais comum de chegada (simplificado)
            arrival_times = [r.timestamp.time() for r in entrada_records]
            if arrival_times:
                # Pegar o primeiro como exemplo (pode ser melhorado)
                patterns['most_common_arrival_time'] = arrival_times[0]
        
        # Calcular frequência de horas extras
        overtime_days = worked_hours.filter(overtime_hours__gt=0).count()
        total_days = worked_hours.count()
        if total_days > 0:
            patterns['overtime_frequency'] = (overtime_days / total_days) * 100
        
        return patterns
    
    def _analyze_department_trends(
        self, 
        worked_hours, 
        start_date: date, 
        end_date: date
    ) -> Dict:
        """Analisa tendências do departamento"""
        # Simplificar análise de tendências para evitar problemas de agregação
        from .models import WorkedHours
        from collections import defaultdict
        
        # Buscar dados mensais manualmente
        records = list(worked_hours.values('date', 'total_hours', 'overtime_hours'))
        monthly_data = defaultdict(lambda: {'total_hours': 0, 'total_overtime': 0, 'count': 0})
        
        for record in records:
            month_key = record['date'].replace(day=1)  # Primeiro dia do mês
            monthly_data[month_key]['total_hours'] += float(record['total_hours'] or 0)
            monthly_data[month_key]['total_overtime'] += float(record['overtime_hours'] or 0)
            monthly_data[month_key]['count'] += 1
        
        # Converter para lista ordenada
        monthly_trends = []
        for month, data in sorted(monthly_data.items()):
            avg_daily = data['total_hours'] / data['count'] if data['count'] > 0 else 0
            monthly_trends.append({
                'month': month,
                'total_hours': data['total_hours'],
                'total_overtime': data['total_overtime'],
                'avg_daily_hours': avg_daily
            })
        
        return {
            'monthly_trends': monthly_trends
        }
    
    # Métodos para banco de horas
    
    def _get_previous_bank_balance(
        self, 
        employee: Employee, 
        start_date: date
    ) -> Decimal:
        """Busca saldo anterior do banco de horas"""
        # TODO: Implementar busca em tabela de saldos de banco de horas
        # Por enquanto, retorna zero
        return Decimal('0.00')
    
    def _calculate_daily_bank_hours(
        self, 
        worked_hours: WorkedHours, 
        bank_rules, 
        current_balance: Decimal
    ) -> Dict:
        """Calcula banco de horas diário"""
        overtime_hours = worked_hours.overtime_hours
        compensated_hours = Decimal('0.00')
        banked_hours = overtime_hours
        
        # Aplicar regras (implementação simplificada)
        for rule in bank_rules:
            if rule.calculation_type == 'percentage':
                # Exemplo: 50% das horas extras vão para banco
                banked_hours = overtime_hours * (rule.value / 100)
                compensated_hours = overtime_hours - banked_hours
                break
        
        new_balance = float(current_balance) + float(banked_hours) - float(compensated_hours)
        
        return {
            'date': worked_hours.date,
            'overtime_hours': float(overtime_hours),
            'compensated_hours': float(compensated_hours),
            'banked_hours': float(banked_hours),
            'previous_balance': float(current_balance),
            'new_balance': float(new_balance)
        }
    
    # Métodos para detecção de inconsistências
    
    def _check_sequence_inconsistencies(self, records: List[TimeRecord]) -> List[str]:
        """Verifica inconsistências de sequência"""
        issues = []
        
        if not records:
            return issues
        
        # Verificar se há registros órfãos
        record_types = [r.record_type for r in records]
        
        # Deve começar com entrada
        if record_types[0] != 'entrada':
            issues.append("Dia não inicia com registro de entrada")
        
        # Verificar sequência lógica básica
        expected_pairs = [
            ('entrada', ['saida_almoco', 'saida']),
            ('saida_almoco', ['volta_almoco']),
            ('volta_almoco', ['saida']),
            ('entrada_extra', ['saida_extra'])
        ]
        
        for i, record_type in enumerate(record_types[:-1]):
            next_type = record_types[i + 1]
            
            for expected_first, expected_nexts in expected_pairs:
                if record_type == expected_first and next_type not in expected_nexts:
                    issues.append(
                        f"Sequência inválida: {record_type} seguido de {next_type}"
                    )
        
        return issues
    
    def _check_time_inconsistencies(
        self, 
        records: List[TimeRecord], 
        employee: Employee, 
        date: date
    ) -> List[str]:
        """Verifica inconsistências de horário"""
        issues = []
        
        # Buscar jornada do funcionário
        schedule = EmployeeSchedule.objects.filter(
            employee=employee,
            effective_from__lte=date,
            is_active=True
        ).filter(
            Q(effective_until__isnull=True) | Q(effective_until__gte=date)
        ).select_related('work_schedule').first()
        
        if not schedule:
            return issues
        
        work_schedule = schedule.work_schedule
        
        # Verificar horários de entrada e saída
        entrada_records = [r for r in records if r.record_type == 'entrada']
        saida_records = [r for r in records if r.record_type == 'saida']
        
        if entrada_records:
            entrada_time = entrada_records[0].timestamp.time()
            expected_start = work_schedule.start_time
            tolerance = timedelta(minutes=work_schedule.tolerance_minutes)
            
            # Converter para datetime para comparação
            entrada_dt = datetime.combine(date, entrada_time)
            expected_dt = datetime.combine(date, expected_start)
            
            if abs(entrada_dt - expected_dt) > tolerance:
                issues.append(
                    f"Entrada fora do horário esperado: {entrada_time} "
                    f"(esperado: {expected_start})"
                )
        
        if saida_records:
            saida_time = saida_records[-1].timestamp.time()
            expected_end = work_schedule.end_time
            tolerance = timedelta(minutes=work_schedule.tolerance_minutes)
            
            saida_dt = datetime.combine(date, saida_time)
            expected_dt = datetime.combine(date, expected_end)
            
            if abs(saida_dt - expected_dt) > tolerance:
                issues.append(
                    f"Saída fora do horário esperado: {saida_time} "
                    f"(esperado: {expected_end})"
                )
        
        return issues
    
    def _check_duplicate_records(self, records: List[TimeRecord]) -> List[str]:
        """Verifica registros duplicados"""
        issues = []
        
        # Verificar registros muito próximos (menos de 1 minuto)
        for i, record1 in enumerate(records):
            for record2 in records[i+1:]:
                time_diff = abs(
                    (record1.timestamp - record2.timestamp).total_seconds()
                )
                
                if time_diff < 60:  # Menos de 1 minuto
                    issues.append(
                        f"Registros duplicados ou muito próximos: "
                        f"{record1.timestamp} e {record2.timestamp}"
                    )
        
        return issues