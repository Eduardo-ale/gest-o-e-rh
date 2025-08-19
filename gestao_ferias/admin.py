from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from .models import (
    VacationPeriod, VacationRequest, VacationApproval, 
    CollectiveVacation, VacationNotification
)


@admin.register(VacationPeriod)
class VacationPeriodAdmin(admin.ModelAdmin):
    """Admin para períodos de férias"""
    list_display = [
        'employee', 'reference_date', 'days_earned', 'days_used', 
        'days_remaining', 'status', 'expiry_date', 'is_expired'
    ]
    list_filter = ['status', 'reference_date', 'expiry_date']
    search_fields = ['employee__full_name', 'employee__employee_code']
    readonly_fields = ['id', 'days_remaining', 'is_expired', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Informações Básicas', {
            'fields': ('id', 'employee', 'reference_date', 'status')
        }),
        ('Período Aquisitivo', {
            'fields': ('start_date', 'end_date', 'expiry_date')
        }),
        ('Dias de Férias', {
            'fields': ('days_earned', 'days_used', 'days_remaining')
        }),
        ('Auditoria', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    def is_expired(self, obj):
        """Indica se o período está vencido"""
        if obj.is_expired:
            return format_html('<span style="color: red;">Sim</span>')
        return format_html('<span style="color: green;">Não</span>')
    is_expired.short_description = 'Vencido'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('employee')


@admin.register(VacationRequest)
class VacationRequestAdmin(admin.ModelAdmin):
    """Admin para solicitações de férias"""
    list_display = [
        'employee', 'start_date', 'end_date', 'days_requested', 
        'request_type', 'status', 'advance_payment', 'created_at'
    ]
    list_filter = ['status', 'request_type', 'advance_payment', 'created_at']
    search_fields = ['employee__full_name', 'employee__employee_code', 'reason']
    readonly_fields = ['id', 'end_date', 'advance_amount', 'can_be_approved', 'is_active', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Informações Básicas', {
            'fields': ('id', 'employee', 'vacation_period', 'status')
        }),
        ('Período de Férias', {
            'fields': ('start_date', 'end_date', 'days_requested', 'request_type')
        }),
        ('Detalhes', {
            'fields': ('reason', 'advance_payment', 'advance_amount')
        }),
        ('Status', {
            'fields': ('can_be_approved', 'is_active')
        }),
        ('Auditoria', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('employee', 'vacation_period', 'created_by')


class VacationApprovalInline(admin.StackedInline):
    """Inline para aprovações de férias"""
    model = VacationApproval
    extra = 0
    readonly_fields = ['total_amount', 'approved_at', 'updated_at']


@admin.register(VacationApproval)
class VacationApprovalAdmin(admin.ModelAdmin):
    """Admin para aprovações de férias"""
    list_display = [
        'vacation_request', 'action', 'approved_by', 'approved_days', 
        'total_amount', 'approved_at'
    ]
    list_filter = ['action', 'approved_at']
    search_fields = [
        'vacation_request__employee__full_name', 
        'vacation_request__employee__employee_code',
        'approved_by__username'
    ]
    readonly_fields = ['id', 'total_amount', 'approved_at', 'updated_at']
    
    fieldsets = (
        ('Informações Básicas', {
            'fields': ('id', 'vacation_request', 'approved_by', 'action')
        }),
        ('Período Aprovado', {
            'fields': ('approved_start_date', 'approved_end_date', 'approved_days')
        }),
        ('Valores Calculados', {
            'fields': ('vacation_pay', 'one_third_bonus', 'total_amount')
        }),
        ('Observações', {
            'fields': ('comments',)
        }),
        ('Auditoria', {
            'fields': ('approved_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'vacation_request__employee', 'approved_by'
        )


@admin.register(CollectiveVacation)
class CollectiveVacationAdmin(admin.ModelAdmin):
    """Admin para férias coletivas"""
    list_display = [
        'name', 'start_date', 'end_date', 'days_count', 
        'department', 'status', 'affected_employees_count', 'created_at'
    ]
    list_filter = ['status', 'department', 'created_at']
    search_fields = ['name', 'description', 'department']
    readonly_fields = ['id', 'days_count', 'affected_employees_count', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Informações Básicas', {
            'fields': ('id', 'name', 'description', 'status')
        }),
        ('Período', {
            'fields': ('start_date', 'end_date', 'days_count')
        }),
        ('Abrangência', {
            'fields': ('department', 'affected_employees_count')
        }),
        ('Auditoria', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('created_by')


@admin.register(VacationNotification)
class VacationNotificationAdmin(admin.ModelAdmin):
    """Admin para notificações de férias"""
    list_display = [
        'recipient', 'notification_type', 'title', 'status', 
        'sent_at', 'read_at', 'created_at'
    ]
    list_filter = ['notification_type', 'status', 'created_at']
    search_fields = ['recipient__username', 'title', 'message']
    readonly_fields = ['id', 'sent_at', 'read_at', 'created_at']
    
    fieldsets = (
        ('Informações Básicas', {
            'fields': ('id', 'vacation_request', 'recipient', 'notification_type')
        }),
        ('Conteúdo', {
            'fields': ('title', 'message')
        }),
        ('Status', {
            'fields': ('status', 'sent_at', 'read_at')
        }),
        ('Auditoria', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        })
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'recipient', 'vacation_request__employee'
        )
    
    actions = ['mark_as_sent', 'mark_as_read']
    
    def mark_as_sent(self, request, queryset):
        """Marca notificações como enviadas"""
        updated = 0
        for notification in queryset:
            if notification.status == 'pendente':
                notification.mark_as_sent()
                updated += 1
        
        self.message_user(
            request, 
            f'{updated} notificações marcadas como enviadas.'
        )
    mark_as_sent.short_description = 'Marcar como enviadas'
    
    def mark_as_read(self, request, queryset):
        """Marca notificações como lidas"""
        updated = 0
        for notification in queryset:
            if notification.status != 'lida':
                notification.mark_as_read()
                updated += 1
        
        self.message_user(
            request, 
            f'{updated} notificações marcadas como lidas.'
        )
    mark_as_read.short_description = 'Marcar como lidas'


# Adicionar inlines aos modelos relacionados
VacationRequestAdmin.inlines = [VacationApprovalInline]
