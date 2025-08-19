from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from .models import HiringProcess, DocumentChecklist, Contract, OnboardingTask


class DocumentChecklistInline(admin.StackedInline):
    """Inline para checklist de documentos"""
    model = DocumentChecklist
    extra = 0
    readonly_fields = ['completion_percentage', 'missing_documents']
    
    fieldsets = (
        ('Documentos Pessoais', {
            'fields': ('rg_copy', 'cpf_copy', 'birth_certificate', 'proof_of_address', 'photo_3x4')
        }),
        ('Documentos Trabalhistas', {
            'fields': ('work_card', 'pis_card', 'voter_registration', 'military_certificate')
        }),
        ('Outros Documentos', {
            'fields': ('bank_account_proof', 'medical_exam', 'education_certificate')
        }),
        ('Documentos Familiares', {
            'fields': ('marriage_certificate', 'children_birth_certificates')
        }),
        ('Status', {
            'fields': ('completion_percentage', 'missing_documents'),
            'classes': ('collapse',)
        })
    )


class ContractInline(admin.StackedInline):
    """Inline para contrato"""
    model = Contract
    extra = 0
    readonly_fields = ['contract_number', 'is_fully_signed', 'days_until_probation_end']
    
    fieldsets = (
        ('Dados do Contrato', {
            'fields': ('contract_number', 'contract_type', 'start_date', 'end_date')
        }),
        ('Termos Contratuais', {
            'fields': ('salary', 'benefits', 'work_hours', 'probation_period')
        }),
        ('Assinaturas', {
            'fields': ('status', 'employee_signature_date', 'company_signature_date', 'signed_by_company')
        }),
        ('Status', {
            'fields': ('is_fully_signed', 'days_until_probation_end'),
            'classes': ('collapse',)
        })
    )


class OnboardingTaskInline(admin.TabularInline):
    """Inline para tarefas de integração"""
    model = OnboardingTask
    extra = 0
    readonly_fields = ['is_overdue']
    fields = ['title', 'task_type', 'assigned_to', 'due_date', 'status', 'priority', 'is_overdue']


@admin.register(HiringProcess)
class HiringProcessAdmin(admin.ModelAdmin):
    """Admin para processos de contratação"""
    
    list_display = [
        'employee_code', 'full_name', 'department', 'position', 
        'status_badge', 'completion_percentage', 'hire_date', 'created_at'
    ]
    list_filter = ['status', 'department', 'position', 'hire_date', 'created_at']
    search_fields = ['full_name', 'employee_code', 'cpf', 'email']
    readonly_fields = ['employee_code', 'completion_percentage', 'is_completed', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Identificação', {
            'fields': ('employee_code', 'full_name', 'status')
        }),
        ('Dados Pessoais', {
            'fields': ('cpf', 'pis', 'birth_date', 'email', 'phone', 'address')
        }),
        ('Dados Contratuais', {
            'fields': ('hire_date', 'base_salary', 'department', 'position', 'work_schedule')
        }),
        ('Dados Bancários', {
            'fields': ('bank_details',)
        }),
        ('Controle', {
            'fields': ('created_by', 'notes', 'completion_percentage', 'is_completed'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'completed_at'),
            'classes': ('collapse',)
        })
    )
    
    inlines = [DocumentChecklistInline, ContractInline, OnboardingTaskInline]
    
    def status_badge(self, obj):
        """Exibe status com badge colorido"""
        colors = {
            'iniciado': 'blue',
            'documentos_pendentes': 'orange',
            'validacao': 'yellow',
            'contrato_gerado': 'purple',
            'assinado': 'green',
            'finalizado': 'success',
            'cancelado': 'red'
        }
        color = colors.get(obj.status, 'secondary')
        return format_html(
            '<span class="badge badge-{}">{}</span>',
            color,
            obj.get_status_display()
        )
    status_badge.short_description = 'Status'
    
    def completion_percentage(self, obj):
        """Exibe porcentagem de conclusão"""
        percentage = obj.completion_percentage
        if percentage == 100:
            color = 'success'
        elif percentage >= 70:
            color = 'warning'
        else:
            color = 'danger'
        
        return format_html(
            '<div class="progress" style="width: 100px;">'
            '<div class="progress-bar bg-{}" style="width: {}%">{:.0f}%</div>'
            '</div>',
            color, percentage, percentage
        )
    completion_percentage.short_description = 'Conclusão'
    
    def get_queryset(self, request):
        """Otimiza queries"""
        return super().get_queryset(request).select_related('created_by').prefetch_related(
            'document_checklist', 'contract', 'onboarding_tasks'
        )


@admin.register(DocumentChecklist)
class DocumentChecklistAdmin(admin.ModelAdmin):
    """Admin para checklist de documentos"""
    
    list_display = ['hiring_process', 'completion_percentage_display', 'updated_at']
    list_filter = ['updated_at']
    search_fields = ['hiring_process__full_name', 'hiring_process__employee_code']
    readonly_fields = ['completion_percentage', 'missing_documents']
    
    fieldsets = (
        ('Processo', {
            'fields': ('hiring_process',)
        }),
        ('Documentos Pessoais', {
            'fields': ('rg_copy', 'cpf_copy', 'birth_certificate', 'proof_of_address', 'photo_3x4')
        }),
        ('Documentos Trabalhistas', {
            'fields': ('work_card', 'pis_card', 'voter_registration', 'military_certificate')
        }),
        ('Outros Documentos', {
            'fields': ('bank_account_proof', 'medical_exam', 'education_certificate')
        }),
        ('Documentos Familiares', {
            'fields': ('marriage_certificate', 'children_birth_certificates')
        }),
        ('Status', {
            'fields': ('completion_percentage', 'missing_documents'),
            'classes': ('collapse',)
        })
    )
    
    def completion_percentage_display(self, obj):
        """Exibe porcentagem com barra de progresso"""
        percentage = obj.completion_percentage
        if percentage == 100:
            color = 'success'
        elif percentage >= 70:
            color = 'warning'
        else:
            color = 'danger'
        
        return format_html(
            '<div class="progress" style="width: 150px;">'
            '<div class="progress-bar bg-{}" style="width: {}%">{:.0f}%</div>'
            '</div>',
            color, percentage, percentage
        )
    completion_percentage_display.short_description = 'Conclusão'


@admin.register(Contract)
class ContractAdmin(admin.ModelAdmin):
    """Admin para contratos"""
    
    list_display = [
        'contract_number', 'hiring_process', 'contract_type', 
        'status_badge', 'start_date', 'is_fully_signed'
    ]
    list_filter = ['contract_type', 'status', 'start_date', 'created_at']
    search_fields = ['contract_number', 'hiring_process__full_name']
    readonly_fields = ['contract_number', 'is_fully_signed', 'days_until_probation_end']
    
    fieldsets = (
        ('Dados do Contrato', {
            'fields': ('hiring_process', 'contract_number', 'contract_type', 'status')
        }),
        ('Período', {
            'fields': ('start_date', 'end_date', 'probation_period', 'days_until_probation_end')
        }),
        ('Termos Contratuais', {
            'fields': ('salary', 'benefits', 'work_hours')
        }),
        ('Assinaturas', {
            'fields': (
                'employee_signature_date', 'company_signature_date', 
                'signed_by_company', 'is_fully_signed'
            )
        }),
        ('Arquivo', {
            'fields': ('contract_file',)
        })
    )
    
    def status_badge(self, obj):
        """Exibe status com badge colorido"""
        colors = {
            'rascunho': 'secondary',
            'gerado': 'info',
            'enviado': 'warning',
            'assinado_funcionario': 'primary',
            'assinado_empresa': 'primary',
            'finalizado': 'success',
            'cancelado': 'danger'
        }
        color = colors.get(obj.status, 'secondary')
        return format_html(
            '<span class="badge badge-{}">{}</span>',
            color,
            obj.get_status_display()
        )
    status_badge.short_description = 'Status'


@admin.register(OnboardingTask)
class OnboardingTaskAdmin(admin.ModelAdmin):
    """Admin para tarefas de integração"""
    
    list_display = [
        'title', 'hiring_process', 'task_type', 'assigned_to', 
        'status_badge', 'due_date', 'priority', 'is_overdue'
    ]
    list_filter = ['task_type', 'status', 'priority', 'due_date', 'assigned_to']
    search_fields = ['title', 'hiring_process__full_name', 'assigned_to__username']
    
    fieldsets = (
        ('Tarefa', {
            'fields': ('hiring_process', 'title', 'description', 'task_type')
        }),
        ('Responsabilidade', {
            'fields': ('assigned_to', 'priority')
        }),
        ('Prazos', {
            'fields': ('due_date', 'completed_date', 'status')
        })
    )
    
    def status_badge(self, obj):
        """Exibe status com badge colorido"""
        colors = {
            'pendente': 'secondary',
            'em_andamento': 'warning',
            'concluida': 'success',
            'cancelada': 'danger'
        }
        color = colors.get(obj.status, 'secondary')
        return format_html(
            '<span class="badge badge-{}">{}</span>',
            color,
            obj.get_status_display()
        )
    status_badge.short_description = 'Status'
    
    def get_queryset(self, request):
        """Otimiza queries"""
        return super().get_queryset(request).select_related(
            'hiring_process', 'assigned_to'
        )
