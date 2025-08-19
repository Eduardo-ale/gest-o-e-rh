from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from .models import (
    IndicadorGerencial, RelatorioPersonalizado, HistoricoAbsenteismo,
    HistoricoTurnover, ConfiguracaoMeta
)


@admin.register(IndicadorGerencial)
class IndicadorGerencialAdmin(admin.ModelAdmin):
    list_display = [
        'tipo', 'periodo', 'data_referencia', 'valor_formatado', 
        'meta_formatada', 'departamento', 'status_meta', 'calculado_em'
    ]
    list_filter = [
        'tipo', 'periodo', 'departamento', 'data_referencia', 'calculado_em'
    ]
    search_fields = ['departamento']
    date_hierarchy = 'data_referencia'
    ordering = ['-data_referencia', 'tipo']
    readonly_fields = ['calculado_em', 'calculado_por']
    
    fieldsets = (
        ('Informações Básicas', {
            'fields': ('tipo', 'periodo', 'data_referencia', 'departamento')
        }),
        ('Valores', {
            'fields': ('valor', 'meta')
        }),
        ('Detalhes Adicionais', {
            'fields': ('detalhes',),
            'classes': ('collapse',)
        }),
        ('Auditoria', {
            'fields': ('calculado_em', 'calculado_por'),
            'classes': ('collapse',)
        })
    )
    
    def valor_formatado(self, obj):
        return f"{obj.valor}%"
    valor_formatado.short_description = 'Valor'
    valor_formatado.admin_order_field = 'valor'
    
    def meta_formatada(self, obj):
        if obj.meta:
            return f"{obj.meta}%"
        return "-"
    meta_formatada.short_description = 'Meta'
    meta_formatada.admin_order_field = 'meta'
    
    def status_meta(self, obj):
        if not obj.meta:
            return format_html('<span style="color: gray;">Sem meta</span>')
        
        if obj.valor <= obj.meta:
            return format_html('<span style="color: green;">✓ Atingida</span>')
        else:
            return format_html('<span style="color: red;">✗ Não atingida</span>')
    status_meta.short_description = 'Status da Meta'
    
    def save_model(self, request, obj, form, change):
        if not change:  # Novo objeto
            obj.calculado_por = request.user
        super().save_model(request, obj, form, change)


@admin.register(RelatorioPersonalizado)
class RelatorioPersonalizadoAdmin(admin.ModelAdmin):
    list_display = [
        'nome', 'usuario', 'publico', 'indicadores_count', 
        'criado_em', 'atualizado_em'
    ]
    list_filter = ['publico', 'criado_em', 'atualizado_em']
    search_fields = ['nome', 'descricao', 'usuario__username', 'usuario__first_name']
    date_hierarchy = 'criado_em'
    ordering = ['-atualizado_em']
    readonly_fields = ['criado_em', 'atualizado_em']
    
    fieldsets = (
        ('Informações Básicas', {
            'fields': ('nome', 'descricao', 'usuario', 'publico')
        }),
        ('Configurações', {
            'fields': ('filtros', 'indicadores_selecionados', 'configuracao_grafico'),
            'classes': ('collapse',)
        }),
        ('Auditoria', {
            'fields': ('criado_em', 'atualizado_em'),
            'classes': ('collapse',)
        })
    )
    
    def indicadores_count(self, obj):
        return len(obj.indicadores_selecionados)
    indicadores_count.short_description = 'Qtd. Indicadores'


@admin.register(HistoricoAbsenteismo)
class HistoricoAbsenteismoAdmin(admin.ModelAdmin):
    list_display = [
        'funcionario', 'tipo_ausencia', 'data_inicio', 'data_fim',
        'horas_perdidas', 'tem_documento', 'registrado_em'
    ]
    list_filter = [
        'tipo_ausencia', 'data_inicio', 'registrado_em',
        'funcionario__department'
    ]
    search_fields = [
        'funcionario__full_name', 'funcionario__employee_code',
        'justificativa'
    ]
    date_hierarchy = 'data_inicio'
    ordering = ['-data_inicio']
    readonly_fields = ['registrado_em', 'registrado_por']
    
    fieldsets = (
        ('Funcionário e Período', {
            'fields': ('funcionario', 'data_inicio', 'data_fim')
        }),
        ('Detalhes da Ausência', {
            'fields': ('tipo_ausencia', 'horas_perdidas', 'justificativa')
        }),
        ('Documentação', {
            'fields': ('documento_comprobatorio',)
        }),
        ('Auditoria', {
            'fields': ('registrado_em', 'registrado_por'),
            'classes': ('collapse',)
        })
    )
    
    def tem_documento(self, obj):
        if obj.documento_comprobatorio:
            return format_html('<span style="color: green;">✓ Sim</span>')
        return format_html('<span style="color: red;">✗ Não</span>')
    tem_documento.short_description = 'Documento'
    
    def save_model(self, request, obj, form, change):
        if not change:  # Novo objeto
            obj.registrado_por = request.user
        super().save_model(request, obj, form, change)


@admin.register(HistoricoTurnover)
class HistoricoTurnoverAdmin(admin.ModelAdmin):
    list_display = [
        'funcionario', 'tipo_saida', 'data_desligamento', 
        'tempo_empresa_formatado', 'departamento_saida', 'custo_substituicao_formatado'
    ]
    list_filter = [
        'tipo_saida', 'data_desligamento', 'departamento_saida', 'registrado_em'
    ]
    search_fields = [
        'funcionario__full_name', 'funcionario__employee_code',
        'motivo_detalhado', 'departamento_saida', 'cargo_saida'
    ]
    date_hierarchy = 'data_desligamento'
    ordering = ['-data_desligamento']
    readonly_fields = ['registrado_em', 'registrado_por', 'tempo_empresa_dias']
    
    fieldsets = (
        ('Funcionário', {
            'fields': ('funcionario', 'data_admissao', 'data_desligamento')
        }),
        ('Detalhes do Desligamento', {
            'fields': ('tipo_saida', 'motivo_detalhado')
        }),
        ('Informações do Cargo', {
            'fields': ('departamento_saida', 'cargo_saida', 'salario_saida')
        }),
        ('Custos', {
            'fields': ('custo_substituicao',)
        }),
        ('Auditoria', {
            'fields': ('tempo_empresa_dias', 'registrado_em', 'registrado_por'),
            'classes': ('collapse',)
        })
    )
    
    def tempo_empresa_formatado(self, obj):
        dias = obj.tempo_empresa_dias
        anos = dias // 365
        meses = (dias % 365) // 30
        dias_restantes = dias % 30
        
        partes = []
        if anos > 0:
            partes.append(f"{anos} ano{'s' if anos > 1 else ''}")
        if meses > 0:
            partes.append(f"{meses} mês{'es' if meses > 1 else ''}")
        if dias_restantes > 0:
            partes.append(f"{dias_restantes} dia{'s' if dias_restantes > 1 else ''}")
        
        return ", ".join(partes) if partes else "0 dias"
    tempo_empresa_formatado.short_description = 'Tempo na Empresa'
    tempo_empresa_formatado.admin_order_field = 'tempo_empresa_dias'
    
    def custo_substituicao_formatado(self, obj):
        if obj.custo_substituicao:
            return f"R$ {obj.custo_substituicao:,.2f}"
        return "-"
    custo_substituicao_formatado.short_description = 'Custo Substituição'
    custo_substituicao_formatado.admin_order_field = 'custo_substituicao'
    
    def save_model(self, request, obj, form, change):
        if not change:  # Novo objeto
            obj.registrado_por = request.user
            # Calcular tempo na empresa
            if obj.data_admissao and obj.data_desligamento:
                obj.tempo_empresa_dias = (obj.data_desligamento - obj.data_admissao).days
        super().save_model(request, obj, form, change)


@admin.register(ConfiguracaoMeta)
class ConfiguracaoMetaAdmin(admin.ModelAdmin):
    list_display = [
        'tipo_indicador_display', 'departamento', 'meta_valor_formatada',
        'faixa_meta', 'vigencia_formatada', 'status_ativo', 'criado_em'
    ]
    list_filter = [
        'tipo_indicador', 'ativo', 'departamento', 'vigencia_inicio', 'criado_em'
    ]
    search_fields = ['departamento']
    date_hierarchy = 'vigencia_inicio'
    ordering = ['-vigencia_inicio', 'tipo_indicador']
    readonly_fields = ['criado_em', 'criado_por']
    
    fieldsets = (
        ('Configuração da Meta', {
            'fields': ('tipo_indicador', 'departamento', 'ativo')
        }),
        ('Valores da Meta', {
            'fields': ('meta_valor', 'meta_minima', 'meta_maxima')
        }),
        ('Vigência', {
            'fields': ('vigencia_inicio', 'vigencia_fim')
        }),
        ('Auditoria', {
            'fields': ('criado_em', 'criado_por'),
            'classes': ('collapse',)
        })
    )
    
    def tipo_indicador_display(self, obj):
        return obj.get_tipo_indicador_display()
    tipo_indicador_display.short_description = 'Tipo de Indicador'
    tipo_indicador_display.admin_order_field = 'tipo_indicador'
    
    def meta_valor_formatada(self, obj):
        return f"{obj.meta_valor}%"
    meta_valor_formatada.short_description = 'Meta'
    meta_valor_formatada.admin_order_field = 'meta_valor'
    
    def faixa_meta(self, obj):
        if obj.meta_minima and obj.meta_maxima:
            return f"{obj.meta_minima}% - {obj.meta_maxima}%"
        return "-"
    faixa_meta.short_description = 'Faixa'
    
    def vigencia_formatada(self, obj):
        inicio = obj.vigencia_inicio.strftime('%d/%m/%Y')
        if obj.vigencia_fim:
            fim = obj.vigencia_fim.strftime('%d/%m/%Y')
            return f"{inicio} - {fim}"
        return f"{inicio} - Indefinido"
    vigencia_formatada.short_description = 'Vigência'
    
    def status_ativo(self, obj):
        if obj.ativo:
            return format_html('<span style="color: green;">✓ Ativa</span>')
        return format_html('<span style="color: red;">✗ Inativa</span>')
    status_ativo.short_description = 'Status'
    status_ativo.admin_order_field = 'ativo'
    
    def save_model(self, request, obj, form, change):
        if not change:  # Novo objeto
            obj.criado_por = request.user
        super().save_model(request, obj, form, change)
    
    actions = ['desativar_metas', 'ativar_metas']
    
    def desativar_metas(self, request, queryset):
        count = queryset.update(ativo=False)
        self.message_user(request, f'{count} meta(s) desativada(s) com sucesso.')
    desativar_metas.short_description = 'Desativar metas selecionadas'
    
    def ativar_metas(self, request, queryset):
        count = queryset.update(ativo=True)
        self.message_user(request, f'{count} meta(s) ativada(s) com sucesso.')
    ativar_metas.short_description = 'Ativar metas selecionadas'