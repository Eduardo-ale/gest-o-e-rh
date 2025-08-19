import uuid
from datetime import datetime, date, time, timedelta
from decimal import Decimal
from typing import List, Dict, Optional, Tuple
from django.utils import timezone
from django.db import transaction
from django.core.exceptions import ValidationError
from django.db.models import Q, Sum
from authentication.models import Employee, AuditLog
from .models import (
    TimeRecord, WorkSchedule, TimeRule, EmployeeSchedule, 
    WorkedHours
)


class TimeTrackingService:
    """Serviço principal para controle de ponto eletrônico"""
    
    def __init__(self):
        self.validator = TimeValidator()
        self.calculator = HoursCalculator()
    
    def record_time(
        self, 
        employee: Employee, 
        timestamp: datetime = None,
        record_type: str = None,
        source: str = 'web',
        location: str = '',
        device_id: str = '',
        ip_address: str = None,
        user=None,
        metadata: dict = None
    ) -> TimeRecord:
        """
        Registra um ponto para o funcionário
        
        Args:
            employee: Funcionário que está registrando o ponto
            timestamp: Data/hora do registro (padrão: agora)
            record_type: Tipo de registro (entrada, saida, etc.)
            source: Origem do registro (web, mobile, device)
            location: Localização do registro
            device_id: ID do dispositivo usado
            ip_address: IP do registro
            user: Usuário que criou o registro (para auditoria)
            metadata: Metadados adicionais
            
        Returns:
            TimeRecord: Registro de ponto criado
            
        Raises:
            ValidationError: Se o registro for inválido
        """
        if timestamp is None:
            timestamp = timezone.now()
        
        if metadata is None:
            metadata = {}
        
        # Determinar tipo de registro automaticamente se não fornecido
        if record_type is None:
            record_type = self._determine_record_type(employee, timestamp)
        
        # Criar o registro
        time_record = TimeRecord(
            employee=employee,
            timestamp=timestamp,
            record_type=record_type,
            source=source,
            location=location,
            device_id=device_id,
            ip_address=ip_address,
            metadata=metadata,
            created_by=user
        )
        
        # Validar o registro
        validation_result = self.validator.validate_time_record(time_record)
        if not validation_result['is_valid']:
            time_record.status = 'invalid'
            time_record.metadata['validation_errors'] = validation_result['errors']
        
        # Salvar o registro
        with transaction.atomic():
            time_record.save()
            
            # Log de auditoria
            if user:
                AuditLog.log_action(
                    user=user,
                    action='create',
                    obj=time_record,
                    changes={'record_type': record_type, 'timestamp': str(timestamp)}
                )
            
            # Recalcular horas do dia se o registro for válido
            if time_record.status == 'valid':
                self.calculate_daily_hours(employee, timestamp.date())
        
        return time_record
    
    def _determine_record_type(self, employee: Employee, timestamp: datetime) -> str:
        """Determina automaticamente o tipo de registro baseado no contexto"""
        date = timestamp.date()
        
        # Buscar registros do mesmo dia
        daily_records = TimeRecord.objects.filter(
            employee=employee,
            timestamp__date=date,
            status='valid'
        ).order_by('timestamp')
        
        if not daily_records.exists():
            return 'entrada'
        
        last_record = daily_records.last()
        
        # Lógica para determinar próximo tipo de registro
        next_types = {
            'entrada': 'saida_almoco',
            'saida_almoco': 'volta_almoco',
            'volta_almoco': 'saida',
            'saida': 'entrada_extra',
            'entrada_extra': 'saida_extra',
            'saida_extra': 'entrada_extra',
        }
        
        # Verificar se é horário de almoço
        schedule = self._get_employee_schedule(employee, date)
        if schedule and schedule.get('lunch_start'):
            current_time = timestamp.time()
            lunch_start = schedule['lunch_start']
            lunch_end = schedule['lunch_end']
            
            # Se está próximo do horário de almoço e último registro foi entrada
            if (last_record.record_type == 'entrada' and 
                self._is_near_time(current_time, lunch_start, minutes=30)):
                return 'saida_almoco'
        
        return next_types.get(last_record.record_type, 'entrada')
    
    def _is_near_time(self, current_time: time, target_time: time, minutes: int = 30) -> bool:
        """Verifica se um horário está próximo de outro dentro de uma margem"""
        current_minutes = current_time.hour * 60 + current_time.minute
        target_minutes = target_time.hour * 60 + target_time.minute
        return abs(current_minutes - target_minutes) <= minutes
    
    def calculate_daily_hours(self, employee: Employee, date: date) -> WorkedHours:
        """
        Calcula as horas trabalhadas de um funcionário em um dia específico
        
        Args:
            employee: Funcionário
            date: Data para calcular
            
        Returns:
            WorkedHours: Objeto com as horas calculadas
        """
        # Buscar registros do dia
        daily_records = TimeRecord.objects.filter(
            employee=employee,
            timestamp__date=date,
            status='valid'
        ).order_by('timestamp')
        
        # Buscar ou criar registro de horas trabalhadas
        worked_hours, created = WorkedHours.objects.get_or_create(
            employee=employee,
            date=date,
            defaults={
                'regular_hours': Decimal('0.00'),
                'overtime_hours': Decimal('0.00'),
                'night_hours': Decimal('0.00'),
                'holiday_hours': Decimal('0.00'),
                'absence_hours': Decimal('0.00'),
                'break_time': Decimal('0.00'),
            }
        )
        
        # Calcular horas usando o calculador
        calculation_result = self.calculator.calculate_worked_hours(
            employee, date, daily_records.values()
        )
        
        # Atualizar o registro
        worked_hours.regular_hours = calculation_result['regular_hours']
        worked_hours.overtime_hours = calculation_result['overtime_hours']
        worked_hours.night_hours = calculation_result['night_hours']
        worked_hours.holiday_hours = calculation_result['holiday_hours']
        worked_hours.absence_hours = calculation_result['absence_hours']
        worked_hours.break_time = calculation_result['break_time']
        worked_hours.is_complete = calculation_result['is_complete']
        worked_hours.has_inconsistencies = calculation_result['has_inconsistencies']
        worked_hours.observations = calculation_result['observations']
        worked_hours.calculation_metadata = calculation_result['metadata']
        
        worked_hours.save()
        
        return worked_hours
    
    def get_employee_records(
        self, 
        employee: Employee, 
        start_date: date = None, 
        end_date: date = None,
        record_type: str = None
    ) -> List[TimeRecord]:
        """
        Busca registros de ponto de um funcionário
        
        Args:
            employee: Funcionário
            start_date: Data inicial (padrão: início do mês atual)
            end_date: Data final (padrão: hoje)
            record_type: Filtrar por tipo de registro
            
        Returns:
            List[TimeRecord]: Lista de registros
        """
        if start_date is None:
            start_date = timezone.now().date().replace(day=1)
        
        if end_date is None:
            end_date = timezone.now().date()
        
        queryset = TimeRecord.objects.filter(
            employee=employee,
            timestamp__date__range=[start_date, end_date]
        )
        
        if record_type:
            queryset = queryset.filter(record_type=record_type)
        
        return queryset.order_by('timestamp')
    
    def generate_time_report(
        self, 
        filters: dict = None
    ) -> Dict:
        """
        Gera relatório de ponto com filtros
        
        Args:
            filters: Dicionário com filtros (employee_id, department, start_date, end_date)
            
        Returns:
            Dict: Relatório com dados agregados
        """
        if filters is None:
            filters = {}
        
        # Construir queryset base
        queryset = WorkedHours.objects.all()
        
        # Aplicar filtros
        if filters.get('employee_id'):
            queryset = queryset.filter(employee_id=filters['employee_id'])
        
        if filters.get('department'):
            queryset = queryset.filter(employee__department=filters['department'])
        
        if filters.get('start_date'):
            queryset = queryset.filter(date__gte=filters['start_date'])
        
        if filters.get('end_date'):
            queryset = queryset.filter(date__lte=filters['end_date'])
        
        # Calcular agregações
        aggregations = queryset.aggregate(
            total_regular_hours=Sum('regular_hours'),
            total_overtime_hours=Sum('overtime_hours'),
            total_night_hours=Sum('night_hours'),
            total_holiday_hours=Sum('holiday_hours'),
            total_absence_hours=Sum('absence_hours'),
        )
        
        # Buscar registros detalhados
        records = list(queryset.select_related('employee').order_by('-date'))
        
        return {
            'summary': aggregations,
            'records': records,
            'filters_applied': filters,
            'total_records': len(records),
            'generated_at': timezone.now()
        }
    
    def sync_with_device(self, device_id: str, records_data: List[Dict]) -> Dict:
        """
        Sincroniza registros de um dispositivo físico
        
        Args:
            device_id: ID do dispositivo
            records_data: Lista de dados dos registros
            
        Returns:
            Dict: Resultado da sincronização
        """
        results = {
            'success': 0,
            'errors': 0,
            'duplicates': 0,
            'details': []
        }
        
        for record_data in records_data:
            try:
                # Verificar se já existe
                existing = TimeRecord.objects.filter(
                    employee_id=record_data['employee_id'],
                    timestamp=record_data['timestamp'],
                    device_id=device_id
                ).first()
                
                if existing:
                    results['duplicates'] += 1
                    results['details'].append({
                        'employee_id': record_data['employee_id'],
                        'timestamp': record_data['timestamp'],
                        'status': 'duplicate'
                    })
                    continue
                
                # Buscar funcionário
                employee = Employee.objects.get(id=record_data['employee_id'])
                
                # Criar registro
                time_record = self.record_time(
                    employee=employee,
                    timestamp=record_data['timestamp'],
                    record_type=record_data.get('record_type'),
                    source='device',
                    device_id=device_id,
                    metadata=record_data.get('metadata', {})
                )
                
                results['success'] += 1
                results['details'].append({
                    'employee_id': record_data['employee_id'],
                    'timestamp': record_data['timestamp'],
                    'status': 'success',
                    'record_id': str(time_record.id)
                })
                
            except Exception as e:
                results['errors'] += 1
                results['details'].append({
                    'employee_id': record_data.get('employee_id'),
                    'timestamp': record_data.get('timestamp'),
                    'status': 'error',
                    'error': str(e)
                })
        
        return results
    
    def _get_employee_schedule(self, employee: Employee, date: date) -> Optional[Dict]:
        """Busca a jornada de trabalho efetiva do funcionário para uma data"""
        schedule_assignment = EmployeeSchedule.objects.filter(
            employee=employee,
            effective_from__lte=date,
            is_active=True
        ).filter(
            Q(effective_until__isnull=True) | Q(effective_until__gte=date)
        ).first()
        
        if schedule_assignment:
            return schedule_assignment.get_effective_schedule()
        
        return None


class TimeValidator:
    """Classe para validação de registros de ponto"""
    
    def validate_time_record(self, time_record: TimeRecord) -> Dict:
        """
        Valida um registro de ponto
        
        Args:
            time_record: Registro a ser validado
            
        Returns:
            Dict: Resultado da validação com is_valid e errors
        """
        errors = []
        
        # Validação básica de timestamp
        if time_record.timestamp > timezone.now():
            errors.append("Não é possível registrar ponto no futuro")
        
        # Validação de sequência
        sequence_validation = self._validate_sequence(time_record)
        if not sequence_validation['is_valid']:
            errors.extend(sequence_validation['errors'])
        
        # Validação de jornada
        schedule_validation = self._validate_schedule_compliance(time_record)
        if not schedule_validation['is_valid']:
            errors.extend(schedule_validation['errors'])
        
        # Validação de duplicatas
        duplicate_validation = self._validate_duplicates(time_record)
        if not duplicate_validation['is_valid']:
            errors.extend(duplicate_validation['errors'])
        
        return {
            'is_valid': len(errors) == 0,
            'errors': errors
        }
    
    def _validate_sequence(self, time_record: TimeRecord) -> Dict:
        """Valida a sequência lógica dos registros"""
        errors = []
        
        # Buscar último registro do mesmo dia
        last_record = TimeRecord.objects.filter(
            employee=time_record.employee,
            timestamp__date=time_record.timestamp.date(),
            status='valid'
        ).exclude(
            id=time_record.id if time_record.id else None
        ).order_by('timestamp').last()
        
        if not last_record:
            # Primeiro registro deve ser entrada
            if time_record.record_type != 'entrada':
                errors.append("O primeiro registro do dia deve ser uma entrada")
        else:
            # Validar sequência baseada no último registro
            valid_next_types = {
                'entrada': ['saida_almoco', 'saida'],
                'saida_almoco': ['volta_almoco'],
                'volta_almoco': ['saida', 'saida_almoco'],
                'saida': ['entrada_extra'],
                'entrada_extra': ['saida_extra'],
                'saida_extra': ['entrada_extra'],
            }
            
            expected_types = valid_next_types.get(last_record.record_type, [])
            if time_record.record_type not in expected_types:
                errors.append(
                    f"Sequência inválida. Após {last_record.get_record_type_display()}, "
                    f"esperado: {', '.join([dict(TimeRecord.RECORD_TYPES)[t] for t in expected_types])}"
                )
        
        return {
            'is_valid': len(errors) == 0,
            'errors': errors
        }
    
    def _validate_schedule_compliance(self, time_record: TimeRecord) -> Dict:
        """Valida conformidade com a jornada de trabalho"""
        errors = []
        warnings = []
        
        # Buscar jornada do funcionário
        schedule_assignment = EmployeeSchedule.objects.filter(
            employee=time_record.employee,
            effective_from__lte=time_record.timestamp.date(),
            is_active=True
        ).filter(
            Q(effective_until__isnull=True) | 
            Q(effective_until__gte=time_record.timestamp.date())
        ).first()
        
        if not schedule_assignment:
            warnings.append("Funcionário não possui jornada de trabalho configurada")
            return {'is_valid': True, 'errors': errors, 'warnings': warnings}
        
        schedule = schedule_assignment.get_effective_schedule()
        record_time = time_record.timestamp.time()
        
        # Verificar se é dia de trabalho
        weekday = time_record.timestamp.weekday()
        if not schedule_assignment.work_schedule.is_work_day(weekday):
            warnings.append("Registro em dia não útil para esta jornada")
        
        # Validar horários baseado no tipo de registro
        if time_record.record_type == 'entrada':
            expected_time = schedule['start_time']
            tolerance = timedelta(minutes=schedule['tolerance_minutes'])
            
            if self._time_difference(record_time, expected_time) > tolerance:
                warnings.append(f"Entrada fora do horário esperado ({expected_time})")
        
        elif time_record.record_type == 'saida':
            expected_time = schedule['end_time']
            tolerance = timedelta(minutes=schedule['tolerance_minutes'])
            
            if self._time_difference(record_time, expected_time) > tolerance:
                warnings.append(f"Saída fora do horário esperado ({expected_time})")
        
        return {
            'is_valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings
        }
    
    def _validate_duplicates(self, time_record: TimeRecord) -> Dict:
        """Valida duplicatas de registros"""
        errors = []
        
        # Verificar registros muito próximos (menos de 1 minuto)
        nearby_records = TimeRecord.objects.filter(
            employee=time_record.employee,
            timestamp__range=[
                time_record.timestamp - timedelta(minutes=1),
                time_record.timestamp + timedelta(minutes=1)
            ]
        ).exclude(
            id=time_record.id if time_record.id else None
        )
        
        if nearby_records.exists():
            errors.append("Já existe um registro muito próximo a este horário")
        
        return {
            'is_valid': len(errors) == 0,
            'errors': errors
        }
    
    def _time_difference(self, time1: time, time2: time) -> timedelta:
        """Calcula a diferença entre dois horários"""
        dt1 = datetime.combine(date.today(), time1)
        dt2 = datetime.combine(date.today(), time2)
        return abs(dt1 - dt2)


class HoursCalculator:
    """Classe para cálculo de horas trabalhadas"""
    
    def calculate_worked_hours(
        self, 
        employee: Employee, 
        date: date, 
        records: List[Dict]
    ) -> Dict:
        """
        Calcula as horas trabalhadas baseado nos registros de ponto
        
        Args:
            employee: Funcionário
            date: Data dos registros
            records: Lista de registros de ponto
            
        Returns:
            Dict: Horas calculadas por categoria
        """
        result = {
            'regular_hours': Decimal('0.00'),
            'overtime_hours': Decimal('0.00'),
            'night_hours': Decimal('0.00'),
            'holiday_hours': Decimal('0.00'),
            'absence_hours': Decimal('0.00'),
            'break_time': Decimal('0.00'),
            'is_complete': False,
            'has_inconsistencies': False,
            'observations': '',
            'metadata': {}
        }
        
        if not records:
            result['absence_hours'] = self._get_expected_daily_hours(employee, date)
            result['observations'] = 'Nenhum registro de ponto encontrado'
            return result
        
        # Ordenar registros por timestamp
        sorted_records = sorted(records, key=lambda x: x['timestamp'])
        
        # Agrupar registros em pares (entrada/saída)
        work_periods = self._group_work_periods(sorted_records)
        
        # Calcular horas para cada período
        total_worked = Decimal('0.00')
        total_break = Decimal('0.00')
        
        for period in work_periods:
            if period['end_time']:
                period_hours = self._calculate_period_hours(
                    period['start_time'], 
                    period['end_time']
                )
                
                if period['is_break']:
                    total_break += period_hours
                else:
                    total_worked += period_hours
        
        # Buscar jornada esperada
        expected_hours = self._get_expected_daily_hours(employee, date)
        
        # Distribuir horas entre categorias
        if total_worked <= expected_hours:
            result['regular_hours'] = total_worked
        else:
            result['regular_hours'] = expected_hours
            result['overtime_hours'] = total_worked - expected_hours
        
        # Calcular horas noturnas
        result['night_hours'] = self._calculate_night_hours(work_periods)
        
        # Verificar se é feriado
        if self._is_holiday(date):
            result['holiday_hours'] = result['regular_hours']
            result['regular_hours'] = Decimal('0.00')
        
        # Calcular ausências
        if total_worked < expected_hours:
            result['absence_hours'] = expected_hours - total_worked
        
        result['break_time'] = total_break
        result['is_complete'] = self._is_day_complete(sorted_records)
        result['has_inconsistencies'] = self._check_inconsistencies(sorted_records)
        result['observations'] = self._generate_observations(sorted_records, work_periods)
        result['metadata'] = {
            'calculation_date': timezone.now().isoformat(),
            'records_count': len(records),
            'work_periods': len(work_periods),
            'expected_hours': float(expected_hours)
        }
        
        return result
    
    def _group_work_periods(self, records: List[Dict]) -> List[Dict]:
        """Agrupa registros em períodos de trabalho"""
        periods = []
        current_period = None
        
        for record in records:
            record_type = record['record_type']
            timestamp = record['timestamp']
            
            if record_type == 'entrada':
                current_period = {
                    'start_time': timestamp,
                    'end_time': None,
                    'is_break': False
                }
            
            elif record_type == 'saida' and current_period:
                current_period['end_time'] = timestamp
                periods.append(current_period)
                current_period = None
            
            elif record_type == 'saida_almoco' and current_period:
                current_period['end_time'] = timestamp
                periods.append(current_period)
                # Iniciar período de intervalo
                current_period = {
                    'start_time': timestamp,
                    'end_time': None,
                    'is_break': True
                }
            
            elif record_type == 'volta_almoco' and current_period:
                current_period['end_time'] = timestamp
                periods.append(current_period)
                # Iniciar novo período de trabalho
                current_period = {
                    'start_time': timestamp,
                    'end_time': None,
                    'is_break': False
                }
            
            elif record_type == 'entrada_extra':
                current_period = {
                    'start_time': timestamp,
                    'end_time': None,
                    'is_break': False
                }
            
            elif record_type == 'saida_extra' and current_period:
                current_period['end_time'] = timestamp
                periods.append(current_period)
                current_period = None
        
        # Se há período em aberto, adicionar sem fim
        if current_period:
            periods.append(current_period)
        
        return periods
    
    def _calculate_period_hours(self, start_time: datetime, end_time: datetime) -> Decimal:
        """Calcula horas de um período"""
        if isinstance(start_time, str):
            start_time = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
        if isinstance(end_time, str):
            end_time = datetime.fromisoformat(end_time.replace('Z', '+00:00'))
        
        duration = end_time - start_time
        hours = Decimal(str(duration.total_seconds() / 3600))
        return hours.quantize(Decimal('0.01'))
    
    def _calculate_night_hours(self, work_periods: List[Dict]) -> Decimal:
        """Calcula horas noturnas (22h às 5h)"""
        night_hours = Decimal('0.00')
        
        for period in work_periods:
            if period['is_break'] or not period['end_time']:
                continue
            
            start_time = period['start_time']
            end_time = period['end_time']
            
            # Converter para datetime se necessário
            if isinstance(start_time, str):
                start_time = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
            if isinstance(end_time, str):
                end_time = datetime.fromisoformat(end_time.replace('Z', '+00:00'))
            
            # Calcular interseção com período noturno
            night_start = start_time.replace(hour=22, minute=0, second=0, microsecond=0)
            night_end = (start_time + timedelta(days=1)).replace(hour=5, minute=0, second=0, microsecond=0)
            
            # Se o período de trabalho cruza com o período noturno
            overlap_start = max(start_time, night_start)
            overlap_end = min(end_time, night_end)
            
            if overlap_start < overlap_end:
                overlap_duration = overlap_end - overlap_start
                night_hours += Decimal(str(overlap_duration.total_seconds() / 3600))
        
        return night_hours.quantize(Decimal('0.01'))
    
    def _get_expected_daily_hours(self, employee: Employee, date: date) -> Decimal:
        """Busca as horas esperadas para o dia baseado na jornada"""
        schedule_assignment = EmployeeSchedule.objects.filter(
            employee=employee,
            effective_from__lte=date,
            is_active=True
        ).filter(
            Q(effective_until__isnull=True) | Q(effective_until__gte=date)
        ).first()
        
        if schedule_assignment:
            return Decimal(str(schedule_assignment.work_schedule.get_daily_hours()))
        
        return Decimal('8.00')  # Padrão de 8 horas
    
    def _is_holiday(self, date: date) -> bool:
        """Verifica se a data é feriado"""
        # TODO: Implementar verificação de feriados
        # Por enquanto, apenas verifica fins de semana
        return date.weekday() >= 5
    
    def _is_day_complete(self, records: List[Dict]) -> bool:
        """Verifica se o dia está completo (tem entrada e saída)"""
        if not records:
            return False
        
        record_types = [r['record_type'] for r in records]
        has_entrada = 'entrada' in record_types
        has_saida = 'saida' in record_types
        
        return has_entrada and has_saida
    
    def _check_inconsistencies(self, records: List[Dict]) -> bool:
        """Verifica inconsistências nos registros"""
        if not records:
            return False
        
        # Verificar registros órfãos
        record_types = [r['record_type'] for r in records]
        
        # Deve ter número par de registros (entrada/saída)
        if len(record_types) % 2 != 0:
            return True
        
        # Verificar sequência lógica
        expected_sequence = ['entrada', 'saida']
        for i in range(0, len(record_types), 2):
            if i + 1 < len(record_types):
                if (record_types[i] not in ['entrada', 'entrada_extra'] or 
                    record_types[i + 1] not in ['saida', 'saida_extra']):
                    return True
        
        return False
    
    def _generate_observations(self, records: List[Dict], work_periods: List[Dict]) -> str:
        """Gera observações sobre o dia de trabalho"""
        observations = []
        
        if not records:
            observations.append("Nenhum registro de ponto")
            return "; ".join(observations)
        
        # Verificar registros incompletos
        incomplete_periods = [p for p in work_periods if not p['end_time']]
        if incomplete_periods:
            observations.append(f"{len(incomplete_periods)} período(s) sem saída")
        
        # Verificar horas extras
        total_worked = sum([
            self._calculate_period_hours(p['start_time'], p['end_time'])
            for p in work_periods 
            if p['end_time'] and not p['is_break']
        ])
        
        if total_worked > Decimal('8.00'):
            observations.append(f"Horas extras: {total_worked - Decimal('8.00'):.2f}h")
        
        # Verificar intervalos longos
        long_breaks = [
            p for p in work_periods 
            if p['is_break'] and p['end_time'] and 
            self._calculate_period_hours(p['start_time'], p['end_time']) > Decimal('2.00')
        ]
        
        if long_breaks:
            observations.append("Intervalo(s) prolongado(s)")
        
        return "; ".join(observations) if observations else "Dia normal"