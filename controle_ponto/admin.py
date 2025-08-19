from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from .models import (
    TimeRecord, WorkSchedule, TimeRule, EmployeeSchedule, WorkedHours
)


@admin.register(WorkSchedule)
class WorkScheduleAdmin(admin.ModelAdmin):
    """Admin para jornadas de trabalho"""
    list_display = [
        'name', 'schedule_type', 'start_time', 'end_time', 
        'daily_hours_display', 'is_active', 'created_at'
    ]
    list_filter = ['schedule_type', 'is_active', 'created_at']
    search_fields = ['name', 'description']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Informações Básicas', {
            'fields': ('name', 'description', 'schedule_type', 'is_active')
        }),
        ('Horários', {
            'fields': (
                'start_time', 'end_time', 
                'lunch_start', 'lunch_end',
                'tolerance_minutes'
            )
        }),
        ('Flexibilidade', {
            'fields': ('flexible_start_time', 'flexible_end_time'),
            'classes': ('collapse',)
        }),
        ('Configurações', {
            'fields': ('work_days', 'overtime_after_hours')
        }),
        ('Auditoria', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    def daily_hours_display(self, obj):
        """Exibir horas diárias calculadas"""
        hours = obj.get_daily_hours()
        return f"{hours:.2f}h"
    daily_hours_display.short_description = "Horas Diárias"


@admin.register(TimeRule)
class TimeRuleAdmin(admin.ModelAdmin):
    """Admin para regras de ponto"""
    list_display = [
        'name', 'rule_type', 'calculation_type', 'value',
        'effective_from', 'effective_until', 'is_effective_display', 'is_active'
    ]
    list_filter = [
        'rule_type', 'calculation_type', 'is_active',
        'applies_to_overtime', 'applies_to_night_shift',
        'applies_to_holidays', 'applies_to_weekends'
    ]
    search_fields = ['name', 'description']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Informações Básicas', {
            'fields': ('name', 'description', 'rule_type', 'is_active')
        }),
        ('Cálculo', {
            'fields': (
                'calculation_type', 'value',
                'min_threshold', 'max_threshold'
            )
        }),
        ('Aplicação', {
            'fields': (
                'applies_to_overtime', 'applies_to_night_shift',
                'applies_to_holidays', 'applies_to_weekends'
            )
        }),
        ('Vigência', {
            'fields': ('effective_from', 'effective_until')
        }),
        ('Auditoria', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    def is_effective_display(self, obj):
        """Exibir se a regra está vigente"""
        if obj.is_effective():
            return format_html('<span style="color: green;">✓ Vigente</span>')
        return format_html('<span style="color: red;">✗ Não Vigente</span>')
    is_effective_display.short_description = "Status"


@admin.register(EmployeeSchedule)
class EmployeeScheduleAdmin(admin.ModelAdmin):
    """Admin para jornadas dos funcionários"""
    list_display = [
        'employee', 'work_schedule', 'effective_from', 
        'effective_until', 'is_effective_display', 'is_active'
    ]
    list_filter = ['work_schedule', 'is_active', 'effective_from']
    search_fields = [
        'employee__full_name', 'employee__employee_code',
        'work_schedule__name'
    ]
    readonly_fields = ['created_at', 'updated_at']
    autocomplete_fields = ['employee', 'work_schedule']
    
    fieldsets = (
        ('Associação', {
            'fields': ('employee', 'work_schedule', 'is_active')
        }),
        ('Vigência', {
            'fields': ('effective_from', 'effective_until')
        }),
        ('Personalizações', {
            'fields': (
                'custom_start_time', 'custom_end_time',
                'custom_lunch_start', 'custom_lunch_end'
            ),
            'classes': ('collapse',)
        }),
        ('Auditoria', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    def is_effective_display(self, obj):
        """Exibir se a jornada está vigente"""
        if obj.is_effective():
            return format_html('<span style="color: green;">✓ Vigente</span>')
        return format_html('<span style="color: red;">✗ Não Vigente</span>')
    is_effective_display.short_description = "Status"


@admin.register(TimeRecord)
class TimeRecordAdmin(admin.ModelAdmin):
    """Admin para registros de ponto"""
    list_display = [
        'employee', 'timestamp', 'record_type', 'source',
        'status', 'location', 'created_by'
    ]
    list_filter = [
        'record_type', 'source', 'status', 'timestamp',
        'employee__department'
    ]
    search_fields = [
        'employee__full_name', 'employee__employee_code',
        'location', 'device_id'
    ]
    readonly_fields = [
        'created_at', 'updated_at', 'ip_address', 'date', 'time'
    ]
    autocomplete_fields = ['employee', 'created_by', 'adjusted_by']
    date_hierarchy = 'timestamp'
    
    fieldsets = (
        ('Registro', {
            'fields': (
                'employee', 'timestamp', 'date', 'time',
                'record_type', 'status'
            )
        }),
        ('Origem', {
            'fields': ('source', 'location', 'device_id', 'ip_address')
        }),
        ('Metadados', {
            'fields': ('metadata',),
            'classes': ('collapse',)
        }),
        ('Ajustes', {
            'fields': ('adjusted_by', 'adjustment_reason'),
            'classes': ('collapse',)
        }),
        ('Auditoria', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    actions = ['mark_as_valid', 'mark_as_invalid', 'recalculate_hours']
    
    def mark_as_valid(self, request, queryset):
        """Marcar registros como válidos"""
        updated = queryset.update(status='valid')
        self.message_user(
            request,
            f'{updated} registro(s) marcado(s) como válido(s).'
        )
    mark_as_valid.short_description = "Marcar como válido"
    
    def mark_as_invalid(self, request, queryset):
        """Marcar registros como inválidos"""
        updated = queryset.update(status='invalid')
        self.message_user(
            request,
            f'{updated} registro(s) marcado(s) como inválido(s).'
        )
    mark_as_invalid.short_description = "Marcar como inválido"
    
    def recalculate_hours(self, request, queryset):
        """Recalcular horas dos dias dos registros selecionados"""
        from .services import TimeTrackingService
        
        service = TimeTrackingService()
        dates_employees = set()
        
        for record in queryset:
            dates_employees.add((record.employee, record.timestamp.date()))
        
        for employee, date in dates_employees:
            service.calculate_daily_hours(employee, date)
        
        self.message_user(
            request,
            f'Horas recalculadas para {len(dates_employees)} dia(s)/funcionário(s).'
        )
    recalculate_hours.short_description = "Recalcular horas"


@admin.register(WorkedHours)
class WorkedHoursAdmin(admin.ModelAdmin):
    """Admin para horas trabalhadas"""
    list_display = [
        'employee', 'date', 'total_hours', 'regular_hours',
        'overtime_hours', 'is_complete', 'has_inconsistencies'
    ]
    list_filter = [
        'is_complete', 'has_inconsistencies', 'date',
        'employee__department'
    ]
    search_fields = [
        'employee__full_name', 'employee__employee_code',
        'observations'
    ]
    readonly_fields = ['created_at', 'updated_at', 'total_hours']
    autocomplete_fields = ['employee']
    date_hierarchy = 'date'
    
    fieldsets = (
        ('Funcionário e Data', {
            'fields': ('employee', 'date')
        }),
        ('Horas Trabalhadas', {
            'fields': (
                'regular_hours', 'overtime_hours', 'night_hours',
                'holiday_hours', 'absence_hours', 'total_hours'
            )
        }),
        ('Informações Adicionais', {
            'fields': (
                'break_time', 'is_complete', 'has_inconsistencies',
                'observations'
            )
        }),
        ('Metadados', {
            'fields': ('calculation_metadata',),
            'classes': ('collapse',)
        }),
        ('Auditoria', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    actions = ['recalculate_selected_hours']
    
    def recalculate_selected_hours(self, request, queryset):
        """Recalcular horas selecionadas"""
        from .services import TimeTrackingService
        
        service = TimeTrackingService()
        count = 0
        
        for worked_hours in queryset:
            service.calculate_daily_hours(worked_hours.employee, worked_hours.date)
            count += 1
        
        self.message_user(
            request,
            f'{count} registro(s) de horas recalculado(s).'
        )
    recalculate_selected_hours.short_description = "Recalcular horas selecionadas"
    
    def get_queryset(self, request):
        """Otimizar queryset"""
        return super().get_queryset(request).select_related('employee')

# ===== ADMIN PARA MODELOS DE DISPOSITIVOS =====

from .device_models import Device, DeviceEmployee, DeviceSyncLog, OfflineRecord


@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    """Admin para dispositivos de ponto"""
    list_display = [
        'device_id', 'name', 'device_type', 'connection_type',
        'status', 'is_online_display', 'location', 'last_sync'
    ]
    list_filter = [
        'device_type', 'connection_type', 'status', 'is_online',
        'auto_sync_enabled', 'created_at'
    ]
    search_fields = ['device_id', 'name', 'location', 'ip_address']
    readonly_fields = [
        'created_at', 'updated_at', 'last_sync', 'last_heartbeat'
    ]
    
    fieldsets = (
        ('Informações Básicas', {
            'fields': (
                'device_id', 'name', 'description', 'device_type',
                'location', 'status'
            )
        }),
        ('Conexão', {
            'fields': (
                'connection_type', 'ip_address', 'port',
                'serial_port', 'timezone_name'
            )
        }),
        ('Sincronização', {
            'fields': (
                'sync_interval', 'auto_sync_enabled',
                'offline_storage_enabled', 'max_offline_records'
            )
        }),
        ('Autenticação', {
            'fields': ('auth_key', 'firmware_version'),
            'classes': ('collapse',)
        }),
        ('Status', {
            'fields': ('is_online', 'last_sync', 'last_heartbeat'),
            'classes': ('collapse',)
        }),
        ('Configurações Específicas', {
            'fields': ('configuration',),
            'classes': ('collapse',)
        }),
        ('Auditoria', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    actions = ['test_connection', 'sync_records', 'mark_offline', 'mark_active']
    
    def is_online_display(self, obj):
        """Exibir status online com cores"""
        if obj.is_online:
            return format_html('<span style="color: green;">🟢 Online</span>')
        return format_html('<span style="color: red;">🔴 Offline</span>')
    is_online_display.short_description = "Status"
    
    def test_connection(self, request, queryset):
        """Testar conexão com dispositivos selecionados"""
        from .device_services import DeviceIntegrationService
        
        service = DeviceIntegrationService()
        success_count = 0
        
        for device in queryset:
            try:
                result = service.test_device_connection(device)
                if result['success']:
                    success_count += 1
            except Exception:
                pass
        
        self.message_user(
            request,
            f'{success_count} de {queryset.count()} dispositivo(s) conectado(s) com sucesso.'
        )
    test_connection.short_description = "Testar conexão"
    
    def sync_records(self, request, queryset):
        """Sincronizar registros dos dispositivos selecionados"""
        from .device_services import DeviceIntegrationService
        
        service = DeviceIntegrationService()
        total_records = 0
        
        for device in queryset:
            try:
                sync_log = service.sync_device_records(device)
                total_records += sync_log.records_processed
            except Exception:
                pass
        
        self.message_user(
            request,
            f'{total_records} registro(s) sincronizado(s) de {queryset.count()} dispositivo(s).'
        )
    sync_records.short_description = "Sincronizar registros"
    
    def mark_offline(self, request, queryset):
        """Marcar dispositivos como offline"""
        updated = 0
        for device in queryset:
            device.mark_offline()
            updated += 1
        
        self.message_user(
            request,
            f'{updated} dispositivo(s) marcado(s) como offline.'
        )
    mark_offline.short_description = "Marcar como offline"
    
    def mark_active(self, request, queryset):
        """Marcar dispositivos como ativos"""
        updated = queryset.update(status='active')
        self.message_user(
            request,
            f'{updated} dispositivo(s) marcado(s) como ativo(s).'
        )
    mark_active.short_description = "Marcar como ativo"


@admin.register(DeviceEmployee)
class DeviceEmployeeAdmin(admin.ModelAdmin):
    """Admin para funcionários dos dispositivos"""
    list_display = [
        'employee', 'device', 'device_user_id', 'is_active',
        'enrolled_at', 'last_used'
    ]
    list_filter = [
        'is_active', 'device__device_type', 'enrolled_at',
        'device__status'
    ]
    search_fields = [
        'employee__full_name', 'employee__employee_code',
        'device__name', 'device__device_id', 'device_user_id'
    ]
    readonly_fields = ['enrolled_at', 'last_used']
    autocomplete_fields = ['employee', 'device']
    
    fieldsets = (
        ('Associação', {
            'fields': ('employee', 'device', 'is_active')
        }),
        ('Dados do Dispositivo', {
            'fields': (
                'device_user_id', 'rfid_card_number', 'pin_code'
            )
        }),
        ('Biometria', {
            'fields': ('biometric_template',),
            'classes': ('collapse',)
        }),
        ('Permissões', {
            'fields': ('permissions',),
            'classes': ('collapse',)
        }),
        ('Histórico', {
            'fields': ('enrolled_at', 'last_used'),
            'classes': ('collapse',)
        })
    )
    
    actions = ['sync_to_device', 'remove_from_device', 'activate_employees']
    
    def sync_to_device(self, request, queryset):
        """Sincronizar funcionários para os dispositivos"""
        from .device_services import DeviceIntegrationService
        
        service = DeviceIntegrationService()
        success_count = 0
        
        for device_employee in queryset:
            try:
                success = service.sync_employee_to_device(
                    device_employee.device,
                    device_employee.employee
                )
                if success:
                    success_count += 1
            except Exception:
                pass
        
        self.message_user(
            request,
            f'{success_count} de {queryset.count()} funcionário(s) sincronizado(s).'
        )
    sync_to_device.short_description = "Sincronizar para dispositivo"
    
    def remove_from_device(self, request, queryset):
        """Remover funcionários dos dispositivos"""
        from .device_services import DeviceIntegrationService
        
        service = DeviceIntegrationService()
        success_count = 0
        
        for device_employee in queryset:
            try:
                success = service.remove_employee_from_device(
                    device_employee.device,
                    device_employee.employee
                )
                if success:
                    success_count += 1
            except Exception:
                pass
        
        self.message_user(
            request,
            f'{success_count} de {queryset.count()} funcionário(s) removido(s).'
        )
    remove_from_device.short_description = "Remover do dispositivo"
    
    def activate_employees(self, request, queryset):
        """Ativar funcionários nos dispositivos"""
        updated = queryset.update(is_active=True)
        self.message_user(
            request,
            f'{updated} funcionário(s) ativado(s) nos dispositivos.'
        )
    activate_employees.short_description = "Ativar nos dispositivos"


@admin.register(DeviceSyncLog)
class DeviceSyncLogAdmin(admin.ModelAdmin):
    """Admin para logs de sincronização"""
    list_display = [
        'device', 'sync_type', 'status', 'records_processed',
        'records_failed', 'duration_display', 'started_at'
    ]
    list_filter = [
        'sync_type', 'status', 'started_at', 'device__device_type'
    ]
    search_fields = [
        'device__name', 'device__device_id', 'error_message'
    ]
    readonly_fields = [
        'started_at', 'completed_at', 'duration_seconds'
    ]
    autocomplete_fields = ['device']
    date_hierarchy = 'started_at'
    
    fieldsets = (
        ('Sincronização', {
            'fields': (
                'device', 'sync_type', 'status',
                'started_at', 'completed_at', 'duration_seconds'
            )
        }),
        ('Estatísticas', {
            'fields': (
                'records_sent', 'records_received',
                'records_processed', 'records_failed'
            )
        }),
        ('Detalhes', {
            'fields': ('error_message', 'details'),
            'classes': ('collapse',)
        })
    )
    
    def duration_display(self, obj):
        """Exibir duração formatada"""
        if obj.duration_seconds:
            return f"{obj.duration_seconds}s"
        return "-"
    duration_display.short_description = "Duração"
    
    def has_add_permission(self, request):
        """Não permitir criação manual de logs"""
        return False
    
    def has_change_permission(self, request, obj=None):
        """Não permitir edição de logs"""
        return False


@admin.register(OfflineRecord)
class OfflineRecordAdmin(admin.ModelAdmin):
    """Admin para registros offline"""
    list_display = [
        'device', 'device_user_id', 'device_timestamp',
        'record_type', 'status', 'processed_at'
    ]
    list_filter = [
        'status', 'record_type', 'device_timestamp',
        'device__device_type', 'processed_at'
    ]
    search_fields = [
        'device__name', 'device__device_id',
        'device_user_id', 'device_record_id'
    ]
    readonly_fields = [
        'created_at', 'updated_at', 'processed_at', 'time_record'
    ]
    autocomplete_fields = ['device', 'time_record']
    date_hierarchy = 'device_timestamp'
    
    fieldsets = (
        ('Registro', {
            'fields': (
                'device', 'device_user_id', 'device_timestamp',
                'record_type', 'device_record_id'
            )
        }),
        ('Status', {
            'fields': ('status', 'processed_at', 'error_message')
        }),
        ('Dados', {
            'fields': ('raw_data',),
            'classes': ('collapse',)
        }),
        ('Processamento', {
            'fields': ('time_record',),
            'classes': ('collapse',)
        }),
        ('Auditoria', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    actions = ['process_offline_records', 'mark_as_failed']
    
    def process_offline_records(self, request, queryset):
        """Processar registros offline selecionados"""
        from .device_services import DeviceFallbackService
        
        service = DeviceFallbackService()
        processed_count = 0
        
        for offline_record in queryset.filter(status='pending'):
            try:
                # Simular processamento individual
                from .device_services import DeviceIntegrationService
                integration_service = DeviceIntegrationService()
                
                success = integration_service._process_device_record(
                    offline_record.device,
                    offline_record.raw_data
                )
                
                if success:
                    offline_record.status = 'processed'
                    offline_record.processed_at = timezone.now()
                    offline_record.save()
                    processed_count += 1
                else:
                    offline_record.status = 'failed'
                    offline_record.error_message = 'Falha no processamento'
                    offline_record.save()
                    
            except Exception as e:
                offline_record.status = 'failed'
                offline_record.error_message = str(e)
                offline_record.save()
        
        self.message_user(
            request,
            f'{processed_count} registro(s) offline processado(s).'
        )
    process_offline_records.short_description = "Processar registros offline"
    
    def mark_as_failed(self, request, queryset):
        """Marcar registros como falha"""
        updated = queryset.update(status='failed')
        self.message_user(
            request,
            f'{updated} registro(s) marcado(s) como falha.'
        )
    mark_as_failed.short_description = "Marcar como falha"
    
    def has_add_permission(self, request):
        """Não permitir criação manual de registros offline"""
        return False