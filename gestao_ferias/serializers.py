from rest_framework import serializers
from authentication.models import Employee, User
from .models import (
    VacationPeriod, VacationRequest, VacationApproval, 
    CollectiveVacation, VacationNotification
)


class EmployeeBasicSerializer(serializers.ModelSerializer):
    """Serializer básico para Employee"""
    class Meta:
        model = Employee
        fields = ['id', 'employee_code', 'full_name', 'department', 'position']


class UserBasicSerializer(serializers.ModelSerializer):
    """Serializer básico para User"""
    class Meta:
        model = User
        fields = ['id', 'username', 'first_name', 'last_name', 'email']


class VacationPeriodSerializer(serializers.ModelSerializer):
    """Serializer para VacationPeriod"""
    employee = EmployeeBasicSerializer(read_only=True)
    employee_id = serializers.UUIDField(write_only=True)
    is_expired = serializers.ReadOnlyField()
    can_request_vacation = serializers.ReadOnlyField()
    
    class Meta:
        model = VacationPeriod
        fields = [
            'id', 'employee', 'employee_id', 'reference_date', 'start_date', 
            'end_date', 'days_earned', 'days_used', 'days_remaining', 
            'status', 'expiry_date', 'is_expired', 'can_request_vacation',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'days_remaining', 'created_at', 'updated_at']

    def validate_employee_id(self, value):
        """Valida se o funcionário existe"""
        try:
            Employee.objects.get(id=value)
        except Employee.DoesNotExist:
            raise serializers.ValidationError("Funcionário não encontrado.")
        return value


class VacationRequestSerializer(serializers.ModelSerializer):
    """Serializer para VacationRequest"""
    employee = EmployeeBasicSerializer(read_only=True)
    employee_id = serializers.UUIDField(write_only=True)
    vacation_period = VacationPeriodSerializer(read_only=True)
    vacation_period_id = serializers.UUIDField(write_only=True, required=False)
    created_by = UserBasicSerializer(read_only=True)
    can_be_approved = serializers.ReadOnlyField()
    is_active = serializers.ReadOnlyField()
    
    class Meta:
        model = VacationRequest
        fields = [
            'id', 'employee', 'employee_id', 'vacation_period', 'vacation_period_id',
            'start_date', 'end_date', 'days_requested', 'request_type', 'reason',
            'status', 'advance_payment', 'advance_amount', 'created_by',
            'can_be_approved', 'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'end_date', 'advance_amount', 'status', 
            'created_at', 'updated_at'
        ]

    def validate_employee_id(self, value):
        """Valida se o funcionário existe"""
        try:
            Employee.objects.get(id=value)
        except Employee.DoesNotExist:
            raise serializers.ValidationError("Funcionário não encontrado.")
        return value

    def validate_days_requested(self, value):
        """Valida número de dias solicitados"""
        if value < 1 or value > 30:
            raise serializers.ValidationError(
                "Número de dias deve estar entre 1 e 30."
            )
        return value

    def validate(self, data):
        """Validações cruzadas"""
        start_date = data.get('start_date')
        days_requested = data.get('days_requested')
        
        if start_date and days_requested:
            # Validar se a data de início não é no passado
            from django.utils import timezone
            if start_date < timezone.now().date():
                raise serializers.ValidationError({
                    'start_date': 'Data de início não pode ser no passado.'
                })
        
        return data


class VacationApprovalSerializer(serializers.ModelSerializer):
    """Serializer para VacationApproval"""
    vacation_request = VacationRequestSerializer(read_only=True)
    approved_by = UserBasicSerializer(read_only=True)
    
    class Meta:
        model = VacationApproval
        fields = [
            'id', 'vacation_request', 'approved_by', 'action', 'comments',
            'approved_start_date', 'approved_end_date', 'approved_days',
            'vacation_pay', 'one_third_bonus', 'total_amount',
            'approved_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'vacation_pay', 'one_third_bonus', 'total_amount',
            'approved_at', 'updated_at'
        ]


class CollectiveVacationSerializer(serializers.ModelSerializer):
    """Serializer para CollectiveVacation"""
    created_by = UserBasicSerializer(read_only=True)
    affected_employees_count = serializers.ReadOnlyField()
    
    class Meta:
        model = CollectiveVacation
        fields = [
            'id', 'name', 'description', 'start_date', 'end_date', 
            'days_count', 'department', 'status', 'created_by',
            'affected_employees_count', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'days_count', 'created_at', 'updated_at']

    def validate(self, data):
        """Validações cruzadas"""
        start_date = data.get('start_date')
        end_date = data.get('end_date')
        
        if start_date and end_date:
            if start_date >= end_date:
                raise serializers.ValidationError({
                    'end_date': 'Data fim deve ser posterior à data início.'
                })
            
            # Validar se as datas não são no passado
            from django.utils import timezone
            if start_date < timezone.now().date():
                raise serializers.ValidationError({
                    'start_date': 'Data de início não pode ser no passado.'
                })
        
        return data


class VacationNotificationSerializer(serializers.ModelSerializer):
    """Serializer para VacationNotification"""
    vacation_request = VacationRequestSerializer(read_only=True)
    recipient = UserBasicSerializer(read_only=True)
    
    class Meta:
        model = VacationNotification
        fields = [
            'id', 'vacation_request', 'recipient', 'notification_type',
            'title', 'message', 'status', 'sent_at', 'read_at', 'created_at'
        ]
        read_only_fields = [
            'id', 'status', 'sent_at', 'read_at', 'created_at'
        ]


class VacationSummarySerializer(serializers.Serializer):
    """Serializer para resumo de férias"""
    employee = EmployeeBasicSerializer(read_only=True)
    total_days_earned = serializers.IntegerField(read_only=True)
    total_days_used = serializers.IntegerField(read_only=True)
    total_days_remaining = serializers.IntegerField(read_only=True)
    can_request_vacation = serializers.BooleanField(read_only=True)
    periods_count = serializers.IntegerField(read_only=True)
    requests_count = serializers.IntegerField(read_only=True)
    expiring_soon_count = serializers.IntegerField(read_only=True)
    next_vacation = VacationRequestSerializer(read_only=True, allow_null=True)


class VacationCalculationSerializer(serializers.Serializer):
    """Serializer para cálculos de férias"""
    reference_salary = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    daily_salary = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    days = serializers.IntegerField(read_only=True)
    vacation_pay = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    one_third_bonus = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    gross_amount = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    inss_discount = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    ir_discount = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    net_amount = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)


class VacationAvailabilitySerializer(serializers.Serializer):
    """Serializer para verificação de disponibilidade"""
    available = serializers.BooleanField(read_only=True)
    reason = serializers.CharField(read_only=True, required=False)
    available_days = serializers.IntegerField(read_only=True, required=False)
    period = VacationPeriodSerializer(read_only=True, required=False)
    days_until_expiry = serializers.IntegerField(read_only=True, required=False)
    warning = serializers.CharField(read_only=True, required=False)
    conflicting_requests = serializers.ListField(read_only=True, required=False)