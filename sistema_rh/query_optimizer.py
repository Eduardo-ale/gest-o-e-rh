"""
Sistema de otimização de queries do banco de dados
"""
from typing import Dict, List, Any, Optional
from django.db import connection
from django.db.models import QuerySet, Q, Prefetch
from django.db.models.query import RawQuerySet
from django.core.cache import cache
import time
import logging

logger = logging.getLogger(__name__)


class QueryOptimizer:
    """Otimizador de queries com análise de performance"""
    
    def __init__(self):
        self.slow_query_threshold = 1.0  # 1 segundo
        self.query_cache = {}
    
    def analyze_query(self, queryset: QuerySet) -> Dict[str, Any]:
        """Analisa performance de uma query"""
        start_time = time.time()
        
        # Força execução da query
        list(queryset)
        
        execution_time = time.time() - start_time
        
        # Obtém SQL gerado
        sql_query = str(queryset.query)
        
        analysis = {
            'execution_time': execution_time,
            'sql_query': sql_query,
            'is_slow': execution_time > self.slow_query_threshold,
            'query_count': len(connection.queries),
        }
        
        if analysis['is_slow']:
            logger.warning(f"Query lenta detectada: {execution_time:.2f}s - {sql_query[:100]}...")
        
        return analysis
    
    def optimize_employee_queries(self, queryset: QuerySet) -> QuerySet:
        """Otimiza queries relacionadas a funcionários"""
        return queryset.select_related(
            'user',
            'department',
            'position'
        ).prefetch_related(
            'roles',
            Prefetch(
                'time_records',
                queryset=None,  # Será definido conforme necessário
                to_attr='recent_time_records'
            )
        )
    
    def optimize_payroll_queries(self, queryset: QuerySet) -> QuerySet:
        """Otimiza queries de folha de pagamento"""
        return queryset.select_related(
            'employee__user',
            'employee__department',
            'period'
        ).prefetch_related(
            'salary_components',
            'deductions'
        )
    
    def optimize_time_record_queries(self, queryset: QuerySet) -> QuerySet:
        """Otimiza queries de registros de ponto"""
        return queryset.select_related(
            'employee__user',
            'employee__department'
        ).order_by('-timestamp')
    
    def optimize_vacation_queries(self, queryset: QuerySet) -> QuerySet:
        """Otimiza queries de férias"""
        return queryset.select_related(
            'employee__user',
            'approved_by'
        ).prefetch_related(
            'vacation_documents'
        )
    
    def create_efficient_filter(self, model_class, filters: Dict[str, Any]) -> Q:
        """Cria filtros eficientes usando Q objects"""
        q_objects = Q()
        
        for field, value in filters.items():
            if value is not None:
                if isinstance(value, list):
                    q_objects &= Q(**{f"{field}__in": value})
                elif isinstance(value, dict):
                    # Para filtros complexos como ranges
                    for operator, val in value.items():
                        q_objects &= Q(**{f"{field}__{operator}": val})
                else:
                    q_objects &= Q(**{field: value})
        
        return q_objects


class DatabaseIndexManager:
    """Gerenciador de índices do banco de dados"""
    
    @staticmethod
    def get_missing_indexes() -> List[Dict[str, Any]]:
        """Identifica índices que podem estar faltando"""
        missing_indexes = []
        
        # Análise baseada em queries comuns
        common_queries = [
            {
                'table': 'authentication_employee',
                'columns': ['status', 'department_id'],
                'reason': 'Filtros frequentes por status e departamento'
            },
            {
                'table': 'controle_ponto_timerecord',
                'columns': ['employee_id', 'timestamp'],
                'reason': 'Consultas de ponto por funcionário e data'
            },
            {
                'table': 'folha_pagamento_payrollcalculation',
                'columns': ['period_id', 'employee_id'],
                'reason': 'Cálculos de folha por período e funcionário'
            },
            {
                'table': 'gestao_ferias_vacationrequest',
                'columns': ['employee_id', 'status', 'start_date'],
                'reason': 'Consultas de férias por funcionário e status'
            }
        ]
        
        return common_queries
    
    @staticmethod
    def suggest_composite_indexes() -> List[str]:
        """Sugere índices compostos para otimização"""
        suggestions = [
            "CREATE INDEX idx_employee_status_dept ON authentication_employee(status, department_id);",
            "CREATE INDEX idx_timerecord_emp_date ON controle_ponto_timerecord(employee_id, timestamp);",
            "CREATE INDEX idx_payroll_period_emp ON folha_pagamento_payrollcalculation(period_id, employee_id);",
            "CREATE INDEX idx_vacation_emp_status ON gestao_ferias_vacationrequest(employee_id, status);",
            "CREATE INDEX idx_vacation_dates ON gestao_ferias_vacationrequest(start_date, end_date);",
        ]
        return suggestions


class QueryProfiler:
    """Profiler para análise detalhada de queries"""
    
    def __init__(self):
        self.enabled = False
        self.queries = []
    
    def enable(self):
        """Habilita profiling de queries"""
        self.enabled = True
        self.queries = []
    
    def disable(self):
        """Desabilita profiling"""
        self.enabled = False
    
    def profile_view(self, view_func):
        """Decorator para profiling de views"""
        def wrapper(*args, **kwargs):
            if not self.enabled:
                return view_func(*args, **kwargs)
            
            initial_queries = len(connection.queries)
            start_time = time.time()
            
            result = view_func(*args, **kwargs)
            
            end_time = time.time()
            final_queries = len(connection.queries)
            
            query_count = final_queries - initial_queries
            execution_time = end_time - start_time
            
            profile_data = {
                'view': view_func.__name__,
                'query_count': query_count,
                'execution_time': execution_time,
                'queries': connection.queries[initial_queries:final_queries]
            }
            
            self.queries.append(profile_data)
            
            if query_count > 10:  # Muitas queries
                logger.warning(f"View {view_func.__name__} executou {query_count} queries")
            
            if execution_time > 2.0:  # View lenta
                logger.warning(f"View {view_func.__name__} demorou {execution_time:.2f}s")
            
            return result
        
        return wrapper
    
    def get_profile_report(self) -> Dict[str, Any]:
        """Retorna relatório de profiling"""
        if not self.queries:
            return {'message': 'Nenhum dado de profiling disponível'}
        
        total_queries = sum(q['query_count'] for q in self.queries)
        total_time = sum(q['execution_time'] for q in self.queries)
        
        slow_views = [q for q in self.queries if q['execution_time'] > 1.0]
        heavy_views = [q for q in self.queries if q['query_count'] > 5]
        
        return {
            'total_views': len(self.queries),
            'total_queries': total_queries,
            'total_time': total_time,
            'average_queries_per_view': total_queries / len(self.queries),
            'average_time_per_view': total_time / len(self.queries),
            'slow_views': slow_views,
            'heavy_views': heavy_views,
        }


# Instâncias globais
query_optimizer = QueryOptimizer()
query_profiler = QueryProfiler()


def optimize_common_queries():
    """Otimizações para queries mais comuns do sistema"""
    
    # Funcionários ativos por departamento
    def get_active_employees_by_department(department_id: int):
        from authentication.models import Employee
        return Employee.objects.filter(
            status='active',
            department_id=department_id
        ).select_related('user', 'department').only(
            'id', 'employee_code', 'user__first_name', 
            'user__last_name', 'department__name'
        )
    
    # Registros de ponto do mês atual
    def get_current_month_time_records(employee_id: int):
        from controle_ponto.models import TimeRecord
        from datetime import datetime, date
        
        today = date.today()
        start_of_month = today.replace(day=1)
        
        return TimeRecord.objects.filter(
            employee_id=employee_id,
            timestamp__date__gte=start_of_month
        ).select_related('employee').order_by('timestamp')
    
    # Cálculos de folha do período atual
    def get_current_payroll_calculations():
        from folha_pagamento.models import PayrollCalculation, PayrollPeriod
        
        try:
            current_period = PayrollPeriod.objects.filter(
                status='active'
            ).first()
            
            if current_period:
                return PayrollCalculation.objects.filter(
                    period=current_period
                ).select_related(
                    'employee__user', 'period'
                ).prefetch_related('salary_components')
        except:
            return PayrollCalculation.objects.none()
    
    return {
        'active_employees_by_department': get_active_employees_by_department,
        'current_month_time_records': get_current_month_time_records,
        'current_payroll_calculations': get_current_payroll_calculations,
    }


def create_database_views():
    """Cria views do banco para queries complexas frequentes"""
    views_sql = [
        """
        CREATE OR REPLACE VIEW employee_summary AS
        SELECT 
            e.id,
            e.employee_code,
            u.first_name || ' ' || u.last_name as full_name,
            e.status,
            d.name as department_name,
            e.hire_date,
            COUNT(tr.id) as total_time_records
        FROM authentication_employee e
        JOIN auth_user u ON e.user_id = u.id
        LEFT JOIN authentication_department d ON e.department_id = d.id
        LEFT JOIN controle_ponto_timerecord tr ON e.id = tr.employee_id
        GROUP BY e.id, e.employee_code, u.first_name, u.last_name, 
                 e.status, d.name, e.hire_date;
        """,
        
        """
        CREATE OR REPLACE VIEW monthly_attendance_summary AS
        SELECT 
            e.id as employee_id,
            e.employee_code,
            DATE_TRUNC('month', tr.timestamp) as month_year,
            COUNT(DISTINCT DATE(tr.timestamp)) as days_worked,
            SUM(CASE WHEN tr.record_type = 'overtime' THEN 1 ELSE 0 END) as overtime_records
        FROM authentication_employee e
        JOIN controle_ponto_timerecord tr ON e.id = tr.employee_id
        GROUP BY e.id, e.employee_code, DATE_TRUNC('month', tr.timestamp);
        """,
        
        """
        CREATE OR REPLACE VIEW payroll_summary AS
        SELECT 
            pc.period_id,
            COUNT(pc.id) as total_employees,
            SUM(pc.base_amount) as total_base_amount,
            SUM(pc.overtime_amount) as total_overtime,
            SUM(pc.deductions) as total_deductions,
            SUM(pc.net_amount) as total_net_amount
        FROM folha_pagamento_payrollcalculation pc
        GROUP BY pc.period_id;
        """
    ]
    
    return views_sql