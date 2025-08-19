from rest_framework import serializers
from .models import (
    PayrollPeriod, PayrollCalculation, PayrollCalculationItem,
    SalaryComponent, Payslip
)
from authentication.models import Employee


class SalaryComponentSerializer(serializers.ModelSerializer):
    """Serializer para componentes salariais"""
    
    class Meta:
        model = SalaryComponent
        fields = [
            'id', 'code', 'name', 'description', 'type', 'calculation_type',
            'default_value', 'formula', 'is_active', 'affects_inss',
            'affects_irrf', 'affects_fgts', 'is_mandatory', 'order',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def validate_code(self, value):
        """Valida se o código é único"""
        if self.instance and self.instance.code == value:
            return value
        
        if SalaryComponent.objects.filter(code=value).exists():
            raise serializers.ValidationError("Código já existe")
        
        return value
    
    def validate_formula(self, value):
        """Valida fórmula se o tipo de cálculo for 'formula'"""
        calculation_type = self.initial_data.get('calculation_type')
        
        if calculation_type == 'formula' and not value:
            raise serializers.ValidationError(
                "Fórmula é obrigatória para tipo de cálculo 'formula'"
            )
        
        return value


class PayrollCalculationItemSerializer(serializers.ModelSerializer):
    """Serializer para itens de cálculo de folha"""
    component_name = serializers.CharField(source='component.name', read_only=True)
    component_code = serializers.CharField(source='component.code', read_only=True)
    component_type = serializers.CharField(source='component.type', read_only=True)
    
    class Meta:
        model = PayrollCalculationItem
        fields = [
            'id', 'component', 'component_name', 'component_code', 'component_type',
            'reference_value', 'calculated_value', 'quantity', 'rate',
            'calculation_formula', 'notes', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class PayrollCalculationSerializer(serializers.ModelSerializer):
    """Serializer para cálculos de folha"""
    employee_name = serializers.CharField(source='employee.full_name', read_only=True)
    employee_code = serializers.CharField(source='employee.employee_code', read_only=True)
    period_name = serializers.CharField(source='period.name', read_only=True)
    calculated_by_name = serializers.CharField(source='calculated_by.get_full_name', read_only=True)
    items = PayrollCalculationItemSerializer(many=True, read_only=True)
    
    class Meta:
        model = PayrollCalculation
        fields = [
            'id', 'period', 'period_name', 'employee', 'employee_name', 'employee_code',
            'status', 'base_salary', 'worked_hours', 'overtime_hours',
            'gross_amount', 'total_earnings', 'total_deductions', 'net_amount',
            'inss_amount', 'irrf_amount', 'fgts_amount',
            'calculation_details', 'error_message', 'calculated_at',
            'calculated_by', 'calculated_by_name', 'created_at', 'updated_at',
            'items'
        ]
        read_only_fields = [
            'id', 'gross_amount', 'total_earnings', 'total_deductions',
            'net_amount', 'inss_amount', 'irrf_amount', 'fgts_amount',
            'calculation_details', 'calculated_at', 'calculated_by',
            'created_at', 'updated_at', 'items'
        ]


class PayrollPeriodSerializer(serializers.ModelSerializer):
    """Serializer para períodos de folha"""
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    closed_by_name = serializers.CharField(source='closed_by.get_full_name', read_only=True)
    total_employees = serializers.IntegerField(read_only=True)
    total_gross_amount = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    total_net_amount = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    calculations_summary = serializers.SerializerMethodField()
    
    class Meta:
        model = PayrollPeriod
        fields = [
            'id', 'name', 'reference_month', 'reference_year',
            'start_date', 'end_date', 'payment_date', 'status', 'description',
            'created_by', 'created_by_name', 'created_at', 'updated_at',
            'closed_at', 'closed_by', 'closed_by_name',
            'total_employees', 'total_gross_amount', 'total_net_amount',
            'calculations_summary'
        ]
        read_only_fields = [
            'id', 'created_by', 'created_at', 'updated_at',
            'closed_at', 'closed_by', 'total_employees',
            'total_gross_amount', 'total_net_amount'
        ]
    
    def get_calculations_summary(self, obj):
        """Retorna resumo dos cálculos do período"""
        calculations = obj.calculations.all()
        
        return {
            'total': calculations.count(),
            'calculado': calculations.filter(status='calculado').count(),
            'aprovado': calculations.filter(status='aprovado').count(),
            'pago': calculations.filter(status='pago').count(),
            'erro': calculations.filter(status='erro').count(),
        }
    
    def validate(self, data):
        """Validações customizadas"""
        start_date = data.get('start_date')
        end_date = data.get('end_date')
        payment_date = data.get('payment_date')
        
        if start_date and end_date and start_date >= end_date:
            raise serializers.ValidationError({
                'end_date': 'Data de fim deve ser posterior à data de início'
            })
        
        if payment_date and end_date and payment_date < end_date:
            raise serializers.ValidationError({
                'payment_date': 'Data de pagamento deve ser posterior à data de fim do período'
            })
        
        # Verifica se já existe período para o mês/ano
        reference_month = data.get('reference_month')
        reference_year = data.get('reference_year')
        
        if reference_month and reference_year:
            existing = PayrollPeriod.objects.filter(
                reference_month=reference_month,
                reference_year=reference_year
            )
            
            if self.instance:
                existing = existing.exclude(id=self.instance.id)
            
            if existing.exists():
                raise serializers.ValidationError({
                    'reference_month': 'Já existe período para este mês/ano'
                })
        
        return data


class PayslipSerializer(serializers.ModelSerializer):
    """Serializer para contracheques"""
    employee_name = serializers.CharField(source='calculation.employee.full_name', read_only=True)
    employee_code = serializers.CharField(source='calculation.employee.employee_code', read_only=True)
    period_name = serializers.CharField(source='calculation.period.name', read_only=True)
    generated_by_name = serializers.CharField(source='generated_by.get_full_name', read_only=True)
    calculation_data = PayrollCalculationSerializer(source='calculation', read_only=True)
    
    class Meta:
        model = Payslip
        fields = [
            'id', 'calculation', 'payslip_number', 'pdf_file',
            'generated_at', 'generated_by', 'generated_by_name',
            'sent_to_employee', 'sent_at',
            'employee_name', 'employee_code', 'period_name',
            'calculation_data'
        ]
        read_only_fields = [
            'id', 'payslip_number', 'generated_at', 'generated_by',
            'employee_name', 'employee_code', 'period_name'
        ]


class PayrollSummarySerializer(serializers.Serializer):
    """Serializer para resumos de folha"""
    period_id = serializers.UUIDField()
    period_name = serializers.CharField()
    reference_month = serializers.IntegerField()
    reference_year = serializers.IntegerField()
    status = serializers.CharField()
    total_employees = serializers.IntegerField()
    total_gross_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    total_net_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    total_inss = serializers.DecimalField(max_digits=12, decimal_places=2)
    total_irrf = serializers.DecimalField(max_digits=12, decimal_places=2)
    total_fgts = serializers.DecimalField(max_digits=12, decimal_places=2)
    created_at = serializers.DateTimeField()
    payment_date = serializers.DateField()


class EmployeePayrollHistorySerializer(serializers.Serializer):
    """Serializer para histórico de folha do funcionário"""
    employee_id = serializers.UUIDField()
    employee_name = serializers.CharField()
    employee_code = serializers.CharField()
    calculations = PayrollCalculationSerializer(many=True)
    total_periods = serializers.IntegerField()
    average_gross = serializers.DecimalField(max_digits=12, decimal_places=2)
    average_net = serializers.DecimalField(max_digits=12, decimal_places=2)