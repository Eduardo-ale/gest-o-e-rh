from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from .models import (
    PayrollPeriod, PayrollCalculation, PayrollCalculationItem,
    SalaryComponent, Payslip
)


@admin.register(SalaryComponent)
class SalaryComponentAdmin(admin.ModelAdmin):
    """Admin para componentes salariais"""
    list_display = [
        'code', 'name', 'type', 'calculation_type', 'default_value',
        'is_active', 'is_mandatory', 'order'
    ]
    list_filter = ['type', 'calculation_type', 'is_active', 'is_mandatory']
    search_fields = ['code', 'name', 'description']
    ordering = ['order', 'name']
    
    fieldsets = (
        ('Informações Básicas', {
            'fields': ('code', 'name', 'description', 'type')
        }),
        ('Configuração de Cálculo', {
            'fields': ('calculation_type', 'default_value', 'formula')
        }),
        ('Configurações', {
            'fields': ('is_active', 'is_mandatory', 'order')
        }),
        ('Impactos Fiscais', {
            'fields': ('affects_inss', 'affects_irrf', 'affects_fgts')
        }),
    )


class PayrollCalculationItemInline(admin.TabularInline):
    """Inline para itens de cálculo"""
    model = PayrollCalculationItem
    extra = 0
    readonly_fields = ['component', 'calculated_value', 'calculation_formula']
    
    def has_add_permission(self, request, obj=None):
        return False


@admin.register(PayrollCalculation)
class PayrollCalculationAdmin(admin.ModelAdmin):
    """Admin para cálculos de folha"""
    list_display = [
        'employee_name', 'period_name', 'status', 'base_salary',
        'gross_amount', 'net_amount', 'calculated_at'
    ]
    list_filter = ['status', 'period__reference_year', 'period__reference_month']
    search_fields = ['employee__full_name', 'employee__employee_code']
    readonly_fields = [
        'gross_amount', 'total_earnings', 'total_deductions', 'net_amount',
        'inss_amount', 'irrf_amount', 'fgts_amount', 'calculated_at',
        'calculation_details'
    ]
    inlines = [PayrollCalculationItemInline]
    
    fieldsets = (
        ('Informações Básicas', {
            'fields': ('period', 'employee', 'status')
        }),
        ('Dados de Trabalho', {
            'fields': ('base_salary', 'worked_hours', 'overtime_hours')
        }),
        ('Valores Calculados', {
            'fields': (
                'gross_amount', 'total_earnings', 'total_deductions', 'net_amount'
            ),
            'classes': ['collapse']
        }),
        ('Impostos e Contribuições', {
            'fields': ('inss_amount', 'irrf_amount', 'fgts_amount'),
            'classes': ['collapse']
        }),
        ('Metadados', {
            'fields': ('calculated_at', 'calculated_by', 'error_message'),
            'classes': ['collapse']
        }),
    )
    
    def employee_name(self, obj):
        return obj.employee.full_name
    employee_name.short_description = 'Funcionário'
    
    def period_name(self, obj):
        return str(obj.period)
    period_name.short_description = 'Período'
    
    def has_add_permission(self, request):
        return False  # Cálculos são criados via serviço


@admin.register(PayrollPeriod)
class PayrollPeriodAdmin(admin.ModelAdmin):
    """Admin para períodos de folha"""
    list_display = [
        'name', 'reference_month', 'reference_year', 'status',
        'total_employees', 'total_gross_amount', 'payment_date'
    ]
    list_filter = ['status', 'reference_year', 'reference_month']
    search_fields = ['name', 'description']
    readonly_fields = ['total_employees', 'total_gross_amount', 'total_net_amount']
    
    fieldsets = (
        ('Informações do Período', {
            'fields': ('name', 'reference_month', 'reference_year', 'description')
        }),
        ('Datas', {
            'fields': ('start_date', 'end_date', 'payment_date')
        }),
        ('Status', {
            'fields': ('status',)
        }),
        ('Resumo', {
            'fields': ('total_employees', 'total_gross_amount', 'total_net_amount'),
            'classes': ['collapse']
        }),
        ('Auditoria', {
            'fields': ('created_by', 'closed_by', 'closed_at'),
            'classes': ['collapse']
        }),
    )
    
    def save_model(self, request, obj, form, change):
        if not change:  # Novo objeto
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
    
    def get_readonly_fields(self, request, obj=None):
        readonly = list(self.readonly_fields)
        if obj and obj.is_closed:
            readonly.extend(['reference_month', 'reference_year', 'start_date', 'end_date'])
        return readonly


@admin.register(Payslip)
class PayslipAdmin(admin.ModelAdmin):
    """Admin para contracheques"""
    list_display = [
        'payslip_number', 'employee_name', 'period_name',
        'generated_at', 'sent_to_employee', 'pdf_link'
    ]
    list_filter = [
        'sent_to_employee', 'calculation__period__reference_year',
        'calculation__period__reference_month'
    ]
    search_fields = [
        'payslip_number', 'calculation__employee__full_name',
        'calculation__employee__employee_code'
    ]
    readonly_fields = ['payslip_number', 'generated_at']
    
    fieldsets = (
        ('Informações do Contracheque', {
            'fields': ('calculation', 'payslip_number', 'pdf_file')
        }),
        ('Status de Envio', {
            'fields': ('sent_to_employee', 'sent_at')
        }),
        ('Auditoria', {
            'fields': ('generated_at', 'generated_by'),
            'classes': ['collapse']
        }),
    )
    
    def employee_name(self, obj):
        return obj.calculation.employee.full_name
    employee_name.short_description = 'Funcionário'
    
    def period_name(self, obj):
        return str(obj.calculation.period)
    period_name.short_description = 'Período'
    
    def pdf_link(self, obj):
        if obj.pdf_file:
            return format_html(
                '<a href="{}" target="_blank">Visualizar PDF</a>',
                obj.pdf_file.url
            )
        return "Não gerado"
    pdf_link.short_description = 'PDF'
    
    def has_add_permission(self, request):
        return False  # Contracheques são gerados via serviço
