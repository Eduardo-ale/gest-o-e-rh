import uuid
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from decimal import Decimal
from datetime import datetime, time, timedelta
from authentication.models import Employee


class WorkSchedule(models.Model):
    """Modelo para definir jornadas de trabalho"""
    SCHEDULE_TYPES = [
        ('fixo', 'Horário Fixo'),
        ('flexivel', 'Horário Flexível'),
        ('escala', 'Escala de Revezamento'),
        ('home_office', 'Home Office'),
    ]

    DAYS_OF_WEEK = [
        ('monday', 'Segunda-feira'),
        ('tuesday', 'Terça-feira'),
        ('wednesday', 'Quarta-feira'),
        ('thursday', 'Quinta-feira'),
        ('friday', 'Sexta-feira'),
        ('saturday', 'Sábado'),
        ('sunday', 'Domingo'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, verbose_name="Nome da Jornada")
    description = models.TextField(blank=True, verbose_name="Descrição")
    schedule_type = models.CharField(
        max_length=20, 
        choices=SCHEDULE_TYPES, 
        default='fixo',
        verbose_name="Tipo de Jornada"
    )
    
    # Horários padrão
    start_time = models.TimeField(verbose_name="Horário de Entrada")
    end_time = models.TimeField(verbose_name="Horário de Saída")
    lunch_start = models.TimeField(null=True, blank=True, verbose_name="Início do Almoço")
    lunch_end = models.TimeField(null=True, blank=True, verbose_name="Fim do Almoço")
    
    # Configurações de flexibilidade
    tolerance_minutes = models.PositiveIntegerField(
        default=10,
        validators=[MaxValueValidator(60)],
        verbose_name="Tolerância em Minutos"
    )
    flexible_start_time = models.TimeField(
        null=True, 
        blank=True,
        verbose_name="Horário Flexível de Entrada"
    )
    flexible_end_time = models.TimeField(
        null=True, 
        blank=True,
        verbose_name="Horário Flexível de Saída"
    )
    
    # Dias da semana aplicáveis
    work_days = models.JSONField(
        default=list,
        verbose_name="Dias de Trabalho",
        help_text="Lista dos dias da semana que esta jornada se aplica"
    )
    
    # Configurações de horas extras
    overtime_after_hours = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        default=Decimal('8.00'),
        verbose_name="Horas Extras Após"
    )
    
    is_active = models.BooleanField(default=True, verbose_name="Ativo")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Atualizado em")

    class Meta:
        verbose_name = "Jornada de Trabalho"
        verbose_name_plural = "Jornadas de Trabalho"
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.start_time} - {self.end_time})"

    def get_daily_hours(self):
        """Calcula as horas diárias da jornada"""
        start_datetime = datetime.combine(timezone.now().date(), self.start_time)
        end_datetime = datetime.combine(timezone.now().date(), self.end_time)
        
        # Se o horário de fim é menor que o de início, assume que vai para o próximo dia
        if end_datetime <= start_datetime:
            end_datetime += timedelta(days=1)
        
        total_time = end_datetime - start_datetime
        
        # Subtrai o tempo de almoço se configurado
        if self.lunch_start and self.lunch_end:
            lunch_start_datetime = datetime.combine(timezone.now().date(), self.lunch_start)
            lunch_end_datetime = datetime.combine(timezone.now().date(), self.lunch_end)
            lunch_duration = lunch_end_datetime - lunch_start_datetime
            total_time -= lunch_duration
        
        return total_time.total_seconds() / 3600  # Retorna em horas

    def is_work_day(self, day_of_week):
        """Verifica se um dia da semana é dia de trabalho para esta jornada"""
        day_names = {
            0: 'monday', 1: 'tuesday', 2: 'wednesday', 3: 'thursday',
            4: 'friday', 5: 'saturday', 6: 'sunday'
        }
        return day_names.get(day_of_week) in self.work_days


class TimeRule(models.Model):
    """Modelo para definir regras de ponto eletrônico"""
    RULE_TYPES = [
        ('tolerance', 'Tolerância'),
        ('overtime', 'Hora Extra'),
        ('break', 'Intervalo'),
        ('absence', 'Ausência'),
        ('holiday', 'Feriado'),
        ('night_shift', 'Adicional Noturno'),
    ]

    CALCULATION_TYPES = [
        ('minutes', 'Minutos'),
        ('hours', 'Horas'),
        ('percentage', 'Porcentagem'),
        ('fixed_value', 'Valor Fixo'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, verbose_name="Nome da Regra")
    description = models.TextField(blank=True, verbose_name="Descrição")
    rule_type = models.CharField(
        max_length=20, 
        choices=RULE_TYPES,
        verbose_name="Tipo de Regra"
    )
    calculation_type = models.CharField(
        max_length=20,
        choices=CALCULATION_TYPES,
        verbose_name="Tipo de Cálculo"
    )
    
    # Configurações da regra
    value = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="Valor"
    )
    min_threshold = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Limite Mínimo"
    )
    max_threshold = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Limite Máximo"
    )
    
    # Configurações de aplicação
    applies_to_overtime = models.BooleanField(default=False, verbose_name="Aplica a Horas Extras")
    applies_to_night_shift = models.BooleanField(default=False, verbose_name="Aplica a Turno Noturno")
    applies_to_holidays = models.BooleanField(default=False, verbose_name="Aplica a Feriados")
    applies_to_weekends = models.BooleanField(default=False, verbose_name="Aplica a Fins de Semana")
    
    # Período de vigência
    effective_from = models.DateField(verbose_name="Vigente a partir de")
    effective_until = models.DateField(null=True, blank=True, verbose_name="Vigente até")
    
    is_active = models.BooleanField(default=True, verbose_name="Ativo")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Atualizado em")

    class Meta:
        verbose_name = "Regra de Ponto"
        verbose_name_plural = "Regras de Ponto"
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.get_rule_type_display()})"

    def is_effective(self, date=None):
        """Verifica se a regra está vigente em uma data específica"""
        if date is None:
            date = timezone.now().date()
        
        if not self.is_active:
            return False
        
        if date < self.effective_from:
            return False
        
        if self.effective_until and date > self.effective_until:
            return False
        
        return True


class TimeRecord(models.Model):
    """Modelo para registros de ponto eletrônico"""
    RECORD_TYPES = [
        ('entrada', 'Entrada'),
        ('saida_almoco', 'Saída para Almoço'),
        ('volta_almoco', 'Volta do Almoço'),
        ('saida', 'Saída'),
        ('entrada_extra', 'Entrada Extra'),
        ('saida_extra', 'Saída Extra'),
    ]

    RECORD_SOURCES = [
        ('web', 'Interface Web'),
        ('mobile', 'Aplicativo Mobile'),
        ('device', 'Dispositivo Físico'),
        ('manual', 'Registro Manual'),
        ('import', 'Importação'),
    ]

    STATUS_CHOICES = [
        ('valid', 'Válido'),
        ('pending', 'Pendente'),
        ('invalid', 'Inválido'),
        ('adjusted', 'Ajustado'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name='time_records',
        verbose_name="Funcionário"
    )
    timestamp = models.DateTimeField(verbose_name="Data/Hora do Registro")
    record_type = models.CharField(
        max_length=20,
        choices=RECORD_TYPES,
        verbose_name="Tipo de Registro"
    )
    source = models.CharField(
        max_length=20,
        choices=RECORD_SOURCES,
        default='web',
        verbose_name="Origem do Registro"
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='valid',
        verbose_name="Status"
    )
    
    # Informações de localização e dispositivo
    location = models.CharField(max_length=200, blank=True, verbose_name="Localização")
    device_id = models.CharField(max_length=100, blank=True, verbose_name="ID do Dispositivo")
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name="Endereço IP")
    
    # Metadados adicionais
    metadata = models.JSONField(
        default=dict,
        verbose_name="Metadados",
        help_text="Informações adicionais sobre o registro"
    )
    
    # Campos de auditoria
    created_by = models.ForeignKey(
        'auth.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_time_records',
        verbose_name="Criado por"
    )
    adjusted_by = models.ForeignKey(
        'auth.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='adjusted_time_records',
        verbose_name="Ajustado por"
    )
    adjustment_reason = models.TextField(blank=True, verbose_name="Motivo do Ajuste")
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Atualizado em")

    class Meta:
        verbose_name = "Registro de Ponto"
        verbose_name_plural = "Registros de Ponto"
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['employee', 'timestamp']),
            models.Index(fields=['timestamp', 'record_type']),
            models.Index(fields=['employee', 'timestamp', 'record_type']),
        ]

    def __str__(self):
        return f"{self.employee.full_name} - {self.get_record_type_display()} - {self.timestamp}"

    @property
    def date(self):
        """Retorna apenas a data do registro"""
        return self.timestamp.date()

    @property
    def time(self):
        """Retorna apenas o horário do registro"""
        return self.timestamp.time()

    def clean(self):
        """Validações customizadas"""
        from django.core.exceptions import ValidationError
        
        # Não permitir registros futuros
        if self.timestamp > timezone.now():
            raise ValidationError({'timestamp': 'Não é possível registrar ponto no futuro.'})
        
        # Validar sequência lógica de registros
        if self.pk is None:  # Apenas para novos registros
            self._validate_record_sequence()

    def _validate_record_sequence(self):
        """Valida a sequência lógica dos registros de ponto"""
        from django.core.exceptions import ValidationError
        
        # Buscar o último registro do mesmo dia
        same_day_records = TimeRecord.objects.filter(
            employee=self.employee,
            timestamp__date=self.timestamp.date(),
            status='valid'
        ).order_by('timestamp')
        
        if not same_day_records.exists():
            # Primeiro registro do dia deve ser entrada
            if self.record_type != 'entrada':
                raise ValidationError({
                    'record_type': 'O primeiro registro do dia deve ser uma entrada.'
                })
        else:
            last_record = same_day_records.last()
            
            # Definir sequência válida
            valid_sequences = {
                'entrada': ['saida_almoco', 'saida'],
                'saida_almoco': ['volta_almoco'],
                'volta_almoco': ['saida', 'saida_almoco'],
                'saida': ['entrada_extra'],
                'entrada_extra': ['saida_extra'],
                'saida_extra': ['entrada_extra'],
            }
            
            if self.record_type not in valid_sequences.get(last_record.record_type, []):
                raise ValidationError({
                    'record_type': f'Sequência inválida. Após {last_record.get_record_type_display()}, '
                                 f'esperado: {", ".join([dict(self.RECORD_TYPES)[t] for t in valid_sequences.get(last_record.record_type, [])])}'
                })


class EmployeeSchedule(models.Model):
    """Modelo para associar funcionários às jornadas de trabalho"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name='schedules',
        verbose_name="Funcionário"
    )
    work_schedule = models.ForeignKey(
        WorkSchedule,
        on_delete=models.CASCADE,
        related_name='employees',
        verbose_name="Jornada de Trabalho"
    )
    
    # Período de vigência
    effective_from = models.DateField(verbose_name="Vigente a partir de")
    effective_until = models.DateField(null=True, blank=True, verbose_name="Vigente até")
    
    # Configurações específicas do funcionário
    custom_start_time = models.TimeField(null=True, blank=True, verbose_name="Horário Personalizado de Entrada")
    custom_end_time = models.TimeField(null=True, blank=True, verbose_name="Horário Personalizado de Saída")
    custom_lunch_start = models.TimeField(null=True, blank=True, verbose_name="Início Personalizado do Almoço")
    custom_lunch_end = models.TimeField(null=True, blank=True, verbose_name="Fim Personalizado do Almoço")
    
    is_active = models.BooleanField(default=True, verbose_name="Ativo")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Atualizado em")

    class Meta:
        verbose_name = "Jornada do Funcionário"
        verbose_name_plural = "Jornadas dos Funcionários"
        ordering = ['-effective_from']
        unique_together = ['employee', 'effective_from']

    def __str__(self):
        return f"{self.employee.full_name} - {self.work_schedule.name}"

    def get_effective_schedule(self):
        """Retorna a jornada efetiva considerando personalizações"""
        return {
            'start_time': self.custom_start_time or self.work_schedule.start_time,
            'end_time': self.custom_end_time or self.work_schedule.end_time,
            'lunch_start': self.custom_lunch_start or self.work_schedule.lunch_start,
            'lunch_end': self.custom_lunch_end or self.work_schedule.lunch_end,
            'tolerance_minutes': self.work_schedule.tolerance_minutes,
            'work_days': self.work_schedule.work_days,
        }

    def is_effective(self, date=None):
        """Verifica se a jornada está vigente em uma data específica"""
        if date is None:
            date = timezone.now().date()
        
        if not self.is_active:
            return False
        
        if date < self.effective_from:
            return False
        
        if self.effective_until and date > self.effective_until:
            return False
        
        return True


class WorkedHours(models.Model):
    """Modelo para armazenar horas trabalhadas calculadas"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name='worked_hours',
        verbose_name="Funcionário"
    )
    date = models.DateField(verbose_name="Data")
    
    # Horas calculadas
    regular_hours = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Horas Normais"
    )
    overtime_hours = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Horas Extras"
    )
    night_hours = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Horas Noturnas"
    )
    holiday_hours = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Horas em Feriado"
    )
    absence_hours = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Horas de Ausência"
    )
    
    # Informações adicionais
    total_hours = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Total de Horas"
    )
    break_time = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Tempo de Intervalo"
    )
    
    # Status e observações
    is_complete = models.BooleanField(default=False, verbose_name="Dia Completo")
    has_inconsistencies = models.BooleanField(default=False, verbose_name="Possui Inconsistências")
    observations = models.TextField(blank=True, verbose_name="Observações")
    
    # Metadados do cálculo
    calculation_metadata = models.JSONField(
        default=dict,
        verbose_name="Metadados do Cálculo"
    )
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Atualizado em")

    class Meta:
        verbose_name = "Horas Trabalhadas"
        verbose_name_plural = "Horas Trabalhadas"
        ordering = ['-date']
        unique_together = ['employee', 'date']
        indexes = [
            models.Index(fields=['employee', 'date']),
            models.Index(fields=['date', 'is_complete']),
        ]

    def __str__(self):
        return f"{self.employee.full_name} - {self.date} - {self.total_hours}h"

    def save(self, *args, **kwargs):
        """Calcula o total de horas antes de salvar"""
        self.total_hours = (
            self.regular_hours + 
            self.overtime_hours + 
            self.night_hours + 
            self.holiday_hours
        )
        super().save(*args, **kwargs)
