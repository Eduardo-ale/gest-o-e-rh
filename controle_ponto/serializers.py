from rest_framework import serializers
from django.utils import timezone
from authentication.models import Employee
from .models import (
    TimeRecord, WorkSchedule, TimeRule, EmployeeSchedule, WorkedHours
)


class EmployeeBasicSerializer(serializers.ModelSerializer):
    """Serializer básico para funcionário"""
    class Meta:
        model = Employee
        fields = ['id', 'employee_code', 'full_name', 'department', 'position']


class TimeRecordSerializer(serializers.ModelSerializer):
    """Serializer para registros de ponto"""
    employee = EmployeeBasicSerializer(read_only=True)
    record_type_display = serializers.CharField(source='get_record_type_display', read_only=True)
    source_display = serializers.CharField(source='get_source_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    date = serializers.DateField(read_only=True)
    time = serializers.TimeField(read_only=True)
    
    class Meta:
        model = TimeRecord
        fields = [
            'id', 'employee', 'timestamp', 'date', 'time',
            'record_type', 'record_type_display',
            'source', 'source_display',
            'status', 'status_display',
            'location', 'device_id', 'ip_address',
            'metadata', 'adjustment_reason',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'ip_address']


class TimeRecordCreateSerializer(serializers.Serializer):
    """Serializer para criação de registros de ponto"""
    employee_id = serializers.UUIDField(required=False)
    timestamp = serializers.DateTimeField(required=False)
    record_type = serializers.ChoiceField(
        choices=TimeRecord.RECORD_TYPES,
        required=False
    )
    source = serializers.ChoiceField(
        choices=TimeRecord.RECORD_SOURCES,
        default='web'
    )
    location = serializers.CharField(max_length=200, required=False, default='')
    device_id = serializers.CharField(max_length=100, required=False, default='')
    metadata = serializers.JSONField(required=False, default=dict)
    
    def validate_timestamp(self, value):
        """Validar timestamp"""
        if value and value > timezone.now():
            raise serializers.ValidationError(
                "Não é possível registrar ponto no futuro"
            )
        return value
    
    def validate_employee_id(self, value):
        """Validar se o funcionário existe"""
        if value:
            try:
                Employee.objects.get(id=value)
            except Employee.DoesNotExist:
                raise serializers.ValidationError("Funcionário não encontrado")
        return value


class WorkScheduleSerializer(serializers.ModelSerializer):
    """Serializer para jornadas de trabalho"""
    schedule_type_display = serializers.CharField(source='get_schedule_type_display', read_only=True)
    daily_hours = serializers.SerializerMethodField()
    
    class Meta:
        model = WorkSchedule
        fields = [
            'id', 'name', 'description',
            'schedule_type', 'schedule_type_display',
            'start_time', 'end_time', 'lunch_start', 'lunch_end',
            'tolerance_minutes', 'flexible_start_time', 'flexible_end_time',
            'work_days', 'overtime_after_hours', 'daily_hours',
            'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_daily_hours(self, obj):
        """Calcular horas diárias da jornada"""
        return obj.get_daily_hours()
    
    def validate_work_days(self, value):
        """Validar dias de trabalho"""
        valid_days = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
        if not isinstance(value, list):
            raise serializers.ValidationError("work_days deve ser uma lista")
        
        for day in value:
            if day not in valid_days:
                raise serializers.ValidationError(f"Dia inválido: {day}")
        
        return value
    
    def validate(self, data):
        """Validações gerais"""
        start_time = data.get('start_time')
        end_time = data.get('end_time')
        lunch_start = data.get('lunch_start')
        lunch_end = data.get('lunch_end')
        
        # Validar horário de almoço
        if lunch_start and lunch_end:
            if lunch_start >= lunch_end:
                raise serializers.ValidationError(
                    "Horário de início do almoço deve ser anterior ao fim"
                )
            
            if start_time and lunch_start <= start_time:
                raise serializers.ValidationError(
                    "Horário de almoço deve ser após o início do expediente"
                )
            
            if end_time and lunch_end >= end_time:
                raise serializers.ValidationError(
                    "Horário de almoço deve ser antes do fim do expediente"
                )
        
        return data


class TimeRuleSerializer(serializers.ModelSerializer):
    """Serializer para regras de ponto"""
    rule_type_display = serializers.CharField(source='get_rule_type_display', read_only=True)
    calculation_type_display = serializers.CharField(source='get_calculation_type_display', read_only=True)
    is_effective_now = serializers.SerializerMethodField()
    
    class Meta:
        model = TimeRule
        fields = [
            'id', 'name', 'description',
            'rule_type', 'rule_type_display',
            'calculation_type', 'calculation_type_display',
            'value', 'min_threshold', 'max_threshold',
            'applies_to_overtime', 'applies_to_night_shift',
            'applies_to_holidays', 'applies_to_weekends',
            'effective_from', 'effective_until', 'is_effective_now',
            'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_is_effective_now(self, obj):
        """Verificar se a regra está vigente agora"""
        return obj.is_effective()
    
    def validate(self, data):
        """Validações gerais"""
        effective_from = data.get('effective_from')
        effective_until = data.get('effective_until')
        
        if effective_from and effective_until:
            if effective_from >= effective_until:
                raise serializers.ValidationError(
                    "Data de início deve ser anterior à data de fim"
                )
        
        min_threshold = data.get('min_threshold')
        max_threshold = data.get('max_threshold')
        
        if min_threshold and max_threshold:
            if min_threshold >= max_threshold:
                raise serializers.ValidationError(
                    "Limite mínimo deve ser menor que o máximo"
                )
        
        return data


class EmployeeScheduleSerializer(serializers.ModelSerializer):
    """Serializer para jornadas dos funcionários"""
    employee = EmployeeBasicSerializer(read_only=True)
    employee_id = serializers.UUIDField(write_only=True)
    work_schedule = WorkScheduleSerializer(read_only=True)
    work_schedule_id = serializers.UUIDField(write_only=True)
    is_effective_now = serializers.SerializerMethodField()
    effective_schedule = serializers.SerializerMethodField()
    
    class Meta:
        model = EmployeeSchedule
        fields = [
            'id', 'employee', 'employee_id',
            'work_schedule', 'work_schedule_id',
            'effective_from', 'effective_until', 'is_effective_now',
            'custom_start_time', 'custom_end_time',
            'custom_lunch_start', 'custom_lunch_end',
            'effective_schedule', 'is_active',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_is_effective_now(self, obj):
        """Verificar se a jornada está vigente agora"""
        return obj.is_effective()
    
    def get_effective_schedule(self, obj):
        """Obter jornada efetiva com personalizações"""
        return obj.get_effective_schedule()
    
    def validate_employee_id(self, value):
        """Validar se o funcionário existe"""
        try:
            Employee.objects.get(id=value)
        except Employee.DoesNotExist:
            raise serializers.ValidationError("Funcionário não encontrado")
        return value
    
    def validate_work_schedule_id(self, value):
        """Validar se a jornada existe"""
        try:
            WorkSchedule.objects.get(id=value)
        except WorkSchedule.DoesNotExist:
            raise serializers.ValidationError("Jornada de trabalho não encontrada")
        return value
    
    def validate(self, data):
        """Validações gerais"""
        effective_from = data.get('effective_from')
        effective_until = data.get('effective_until')
        
        if effective_from and effective_until:
            if effective_from >= effective_until:
                raise serializers.ValidationError(
                    "Data de início deve ser anterior à data de fim"
                )
        
        # Validar horários personalizados
        custom_start = data.get('custom_start_time')
        custom_end = data.get('custom_end_time')
        custom_lunch_start = data.get('custom_lunch_start')
        custom_lunch_end = data.get('custom_lunch_end')
        
        if custom_lunch_start and custom_lunch_end:
            if custom_lunch_start >= custom_lunch_end:
                raise serializers.ValidationError(
                    "Horário personalizado de início do almoço deve ser anterior ao fim"
                )
        
        return data


class WorkedHoursSerializer(serializers.ModelSerializer):
    """Serializer para horas trabalhadas"""
    employee = EmployeeBasicSerializer(read_only=True)
    total_hours_display = serializers.SerializerMethodField()
    
    class Meta:
        model = WorkedHours
        fields = [
            'id', 'employee', 'date',
            'regular_hours', 'overtime_hours', 'night_hours',
            'holiday_hours', 'absence_hours', 'total_hours',
            'total_hours_display', 'break_time',
            'is_complete', 'has_inconsistencies', 'observations',
            'calculation_metadata', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_total_hours_display(self, obj):
        """Formatar total de horas para exibição"""
        hours = int(obj.total_hours)
        minutes = int((obj.total_hours - hours) * 60)
        return f"{hours:02d}:{minutes:02d}"


class TimeRecordBulkCreateSerializer(serializers.Serializer):
    """Serializer para criação em lote de registros"""
    records = serializers.ListField(
        child=TimeRecordCreateSerializer(),
        min_length=1,
        max_length=100
    )
    
    def validate_records(self, value):
        """Validar lista de registros"""
        employee_ids = set()
        timestamps = set()
        
        for record in value:
            # Coletar IDs de funcionários para validação
            if 'employee_id' in record:
                employee_ids.add(record['employee_id'])
            
            # Verificar duplicatas de timestamp por funcionário
            key = (record.get('employee_id'), record.get('timestamp'))
            if key in timestamps:
                raise serializers.ValidationError(
                    "Registros duplicados encontrados (mesmo funcionário e timestamp)"
                )
            timestamps.add(key)
        
        # Validar se todos os funcionários existem
        if employee_ids:
            existing_employees = set(
                Employee.objects.filter(id__in=employee_ids).values_list('id', flat=True)
            )
            missing_employees = employee_ids - existing_employees
            if missing_employees:
                raise serializers.ValidationError(
                    f"Funcionários não encontrados: {list(missing_employees)}"
                )
        
        return value


class TimeReportFilterSerializer(serializers.Serializer):
    """Serializer para filtros de relatório"""
    employee_id = serializers.UUIDField(required=False)
    department = serializers.CharField(max_length=100, required=False)
    start_date = serializers.DateField(required=False)
    end_date = serializers.DateField(required=False)
    include_inconsistencies = serializers.BooleanField(default=False)
    include_incomplete_days = serializers.BooleanField(default=True)
    
    def validate(self, data):
        """Validar filtros"""
        start_date = data.get('start_date')
        end_date = data.get('end_date')
        
        if start_date and end_date:
            if start_date > end_date:
                raise serializers.ValidationError(
                    "Data inicial deve ser anterior à data final"
                )
            
            # Limitar período máximo a 1 ano
            if (end_date - start_date).days > 365:
                raise serializers.ValidationError(
                    "Período máximo permitido é de 1 ano"
                )
        
        return data


class ReportSummarySerializer(serializers.Serializer):
    """Serializer para resumo de relatórios"""
    total_days_worked = serializers.IntegerField()
    total_regular_hours = serializers.FloatField()
    total_overtime_hours = serializers.FloatField()
    total_night_hours = serializers.FloatField()
    total_holiday_hours = serializers.FloatField()
    total_absence_hours = serializers.FloatField()
    total_worked_hours = serializers.FloatField()
    average_daily_hours = serializers.FloatField()
    days_with_inconsistencies = serializers.IntegerField()
    incomplete_days = serializers.IntegerField()
    completion_rate = serializers.FloatField()


class EmployeeStatisticsSerializer(serializers.Serializer):
    """Serializer para estatísticas de funcionário"""
    employee = EmployeeBasicSerializer()
    statistics = serializers.DictField()


class BankHoursSerializer(serializers.Serializer):
    """Serializer para banco de horas"""
    previous_balance = serializers.FloatField()
    period_overtime = serializers.FloatField()
    period_compensated = serializers.FloatField()
    period_banked = serializers.FloatField()
    final_balance = serializers.FloatField()


class InconsistencySerializer(serializers.Serializer):
    """Serializer para inconsistências"""
    type = serializers.CharField()
    severity = serializers.CharField()
    employee = EmployeeBasicSerializer()
    date = serializers.DateField()
    description = serializers.CharField()
    records_involved = serializers.ListField(child=serializers.CharField())


class DeviceSyncSerializer(serializers.Serializer):
    """Serializer para sincronização com dispositivos"""
    device_id = serializers.CharField(max_length=100)
    records = serializers.ListField(
        child=serializers.DictField(),
        min_length=1,
        max_length=1000
    )
    
    def validate_records(self, value):
        """Validar registros do dispositivo"""
        required_fields = ['employee_id', 'timestamp']
        
        for i, record in enumerate(value):
            # Verificar campos obrigatórios
            for field in required_fields:
                if field not in record:
                    raise serializers.ValidationError(
                        f"Campo '{field}' obrigatório no registro {i}"
                    )
            
            # Validar formato do timestamp
            try:
                if isinstance(record['timestamp'], str):
                    from django.utils.dateparse import parse_datetime
                    parsed_timestamp = parse_datetime(record['timestamp'])
                    if not parsed_timestamp:
                        raise ValueError("Formato inválido")
            except (ValueError, TypeError):
                raise serializers.ValidationError(
                    f"Timestamp inválido no registro {i}"
                )
            
            # Validar UUID do funcionário
            try:
                from uuid import UUID
                UUID(str(record['employee_id']))
            except (ValueError, TypeError):
                raise serializers.ValidationError(
                    f"employee_id inválido no registro {i}"
                )
        
        return value