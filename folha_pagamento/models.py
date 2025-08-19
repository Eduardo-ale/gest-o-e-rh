import uuid
from typing import Dict, Any
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from decimal import Decimal
from authentication.models import Employee
from django.core.exceptions import ValidationError


class PayrollPeriod(models.Model):
    """Modelo para representar períodos de folha de pagamento"""
    STATUS_CHOICES = [
        ('aberto', 'Aberto'),
        ('processando', 'Processando'),
        ('fechado', 'Fechado'),
        ('pago', 'Pago'),
        ('cancelado', 'Cancelado'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, verbose_name="Nome do Período")
    reference_month = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(12)],
        verbose_name="Mês de Referência"
    )
    reference_year = models.PositiveIntegerField(
        validators=[MinValueValidator(2020), MaxValueValidator(2050)],
        verbose_name="Ano de Referência"
    )
    start_date = models.DateField(verbose_name="Data de Início")
    end_date = models.DateField(verbose_name="Data de Fim")
    payment_date = models.DateField(verbose_name="Data de Pagamento")
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='aberto',
        verbose_name="Status"
    )
    description = models.TextField(blank=True, verbose_name="Descrição")
    created_by = models.ForeignKey(
        'auth.User',
        on_delete=models.PROTECT,
        related_name='created_payroll_periods',
        verbose_name="Criado por"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Atualizado em")
    closed_at = models.DateTimeField(null=True, blank=True, verbose_name="Fechado em")
    closed_by = models.ForeignKey(
        'auth.User',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='closed_payroll_periods',
        verbose_name="Fechado por"
    )

    class Meta:
        verbose_name = "Período de Folha"
        verbose_name_plural = "Períodos de Folha"
        ordering = ['-reference_year', '-reference_month']
        unique_together = ['reference_month', 'reference_year']

    def __str__(self):
        return f"{self.name} - {self.reference_month:02d}/{self.reference_year}"

    def clean(self):
        """Validações customizadas"""
        if self.start_date and self.end_date and self.start_date >= self.end_date:
            raise ValidationError({'end_date': 'Data de fim deve ser posterior à data de início.'})
        
        if self.payment_date and self.end_date and self.payment_date < self.end_date:
            raise ValidationError({'payment_date': 'Data de pagamento deve ser posterior à data de fim do período.'})

    @property
    def is_closed(self):
        """Verifica se o período está fechado"""
        return self.status in ['fechado', 'pago']

    @property
    def total_employees(self):
        """Retorna o total de funcionários no período"""
        return self.calculations.count()

    @property
    def total_gross_amount(self):
        """Retorna o valor bruto total da folha"""
        return self.calculations.aggregate(
            total=models.Sum('gross_amount')
        )['total'] or Decimal('0.00')

    @property
    def total_net_amount(self):
        """Retorna o valor líquido total da folha"""
        return self.calculations.aggregate(
            total=models.Sum('net_amount')
        )['total'] or Decimal('0.00')


class SalaryComponent(models.Model):
    """Modelo para componentes salariais (proventos e descontos)"""
    TYPE_CHOICES = [
        ('provento', 'Provento'),
        ('desconto', 'Desconto'),
    ]

    CALCULATION_TYPE_CHOICES = [
        ('fixo', 'Valor Fixo'),
        ('percentual', 'Percentual'),
        ('formula', 'Fórmula'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(max_length=20, unique=True, verbose_name="Código")
    name = models.CharField(max_length=100, verbose_name="Nome")
    description = models.TextField(blank=True, verbose_name="Descrição")
    type = models.CharField(max_length=20, choices=TYPE_CHOICES, verbose_name="Tipo")
    calculation_type = models.CharField(
        max_length=20,
        choices=CALCULATION_TYPE_CHOICES,
        verbose_name="Tipo de Cálculo"
    )
    default_value = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Valor Padrão"
    )
    formula = models.TextField(blank=True, verbose_name="Fórmula de Cálculo")
    is_active = models.BooleanField(default=True, verbose_name="Ativo")
    affects_inss = models.BooleanField(default=True, verbose_name="Afeta INSS")
    affects_irrf = models.BooleanField(default=True, verbose_name="Afeta IRRF")
    affects_fgts = models.BooleanField(default=True, verbose_name="Afeta FGTS")
    is_mandatory = models.BooleanField(default=False, verbose_name="Obrigatório")
    order = models.PositiveIntegerField(default=0, verbose_name="Ordem de Cálculo")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Atualizado em")

    class Meta:
        verbose_name = "Componente Salarial"
        verbose_name_plural = "Componentes Salariais"
        ordering = ['order', 'name']

    def __str__(self):
        return f"{self.code} - {self.name}"


class PayrollCalculation(models.Model):
    """Modelo para cálculos de folha de pagamento por funcionário"""
    STATUS_CHOICES = [
        ('calculando', 'Calculando'),
        ('calculado', 'Calculado'),
        ('aprovado', 'Aprovado'),
        ('pago', 'Pago'),
        ('erro', 'Erro'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    period = models.ForeignKey(
        PayrollPeriod,
        on_delete=models.CASCADE,
        related_name='calculations',
        verbose_name="Período"
    )
    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name='payroll_calculations',
        verbose_name="Funcionário"
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='calculando',
        verbose_name="Status"
    )
    
    # Valores base
    base_salary = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="Salário Base"
    )
    worked_hours = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Horas Trabalhadas"
    )
    overtime_hours = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Horas Extras"
    )
    
    # Totais calculados
    gross_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Valor Bruto"
    )
    total_earnings = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Total de Proventos"
    )
    total_deductions = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Total de Descontos"
    )
    net_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Valor Líquido"
    )
    
    # Impostos e contribuições
    inss_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="INSS"
    )
    irrf_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="IRRF"
    )
    fgts_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="FGTS"
    )
    
    # Metadados
    calculation_details = models.JSONField(
        default=dict,
        verbose_name="Detalhes do Cálculo"
    )
    error_message = models.TextField(blank=True, verbose_name="Mensagem de Erro")
    calculated_at = models.DateTimeField(null=True, blank=True, verbose_name="Calculado em")
    calculated_by = models.ForeignKey(
        'auth.User',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='calculated_payrolls',
        verbose_name="Calculado por"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Atualizado em")

    class Meta:
        verbose_name = "Cálculo de Folha"
        verbose_name_plural = "Cálculos de Folha"
        ordering = ['employee__full_name']
        unique_together = ['period', 'employee']

    def __str__(self):
        return f"{self.period} - {self.employee.full_name}"

    @property
    def is_calculated(self):
        """Verifica se o cálculo foi finalizado"""
        return self.status in ['calculado', 'aprovado', 'pago']


class PayrollCalculationItem(models.Model):
    """Modelo para itens individuais do cálculo de folha"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    calculation = models.ForeignKey(
        PayrollCalculation,
        on_delete=models.CASCADE,
        related_name='items',
        verbose_name="Cálculo"
    )
    component = models.ForeignKey(
        SalaryComponent,
        on_delete=models.CASCADE,
        verbose_name="Componente"
    )
    reference_value = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Valor de Referência"
    )
    calculated_value = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="Valor Calculado"
    )
    quantity = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=Decimal('1.00'),
        verbose_name="Quantidade"
    )
    rate = models.DecimalField(
        max_digits=8,
        decimal_places=4,
        default=Decimal('1.0000'),
        verbose_name="Taxa/Percentual"
    )
    calculation_formula = models.TextField(blank=True, verbose_name="Fórmula Aplicada")
    notes = models.TextField(blank=True, verbose_name="Observações")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")

    class Meta:
        verbose_name = "Item de Cálculo"
        verbose_name_plural = "Itens de Cálculo"
        ordering = ['component__order', 'component__name']
        unique_together = ['calculation', 'component']

    def __str__(self):
        return f"{self.calculation} - {self.component.name}"


class Payslip(models.Model):
    """Modelo para contracheques gerados"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    calculation = models.OneToOneField(
        PayrollCalculation,
        on_delete=models.CASCADE,
        related_name='payslip',
        verbose_name="Cálculo"
    )
    payslip_number = models.CharField(max_length=50, unique=True, verbose_name="Número do Contracheque")
    pdf_file = models.FileField(
        upload_to='payslips/%Y/%m/',
        null=True,
        blank=True,
        verbose_name="Arquivo PDF"
    )
    generated_at = models.DateTimeField(auto_now_add=True, verbose_name="Gerado em")
    generated_by = models.ForeignKey(
        'auth.User',
        on_delete=models.PROTECT,
        related_name='generated_payslips',
        verbose_name="Gerado por"
    )
    sent_to_employee = models.BooleanField(default=False, verbose_name="Enviado ao Funcionário")
    sent_at = models.DateTimeField(null=True, blank=True, verbose_name="Enviado em")

    class Meta:
        verbose_name = "Contracheque"
        verbose_name_plural = "Contracheques"
        ordering = ['-generated_at']

    def __str__(self):
        return f"Contracheque {self.payslip_number} - {self.calculation.employee.full_name}"

    def save(self, *args, **kwargs):
        if not self.payslip_number:
            # Gerar número do contracheque
            period = self.calculation.period
            employee_code = self.calculation.employee.employee_code
            self.payslip_number = f"{period.reference_year}{period.reference_month:02d}-{employee_code}"
        super().save(*args, **kwargs)


class RetryableTask(models.Model):
    """Modelo para armazenar tarefas que podem ser reexecutadas"""
    
    STATUS_CHOICES = [
        ('pending', 'Pendente'),
        ('running', 'Executando'),
        ('completed', 'Concluída'),
        ('failed', 'Falhou'),
        ('cancelled', 'Cancelada'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    task_name = models.CharField(max_length=100, verbose_name="Nome da Tarefa")
    task_type = models.CharField(max_length=50, verbose_name="Tipo da Tarefa")
    parameters = models.JSONField(default=dict, verbose_name="Parâmetros")
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        verbose_name="Status"
    )
    
    # Configuração de retry
    max_attempts = models.PositiveIntegerField(default=3, verbose_name="Máximo de Tentativas")
    current_attempt = models.PositiveIntegerField(default=0, verbose_name="Tentativa Atual")
    next_retry_at = models.DateTimeField(null=True, blank=True, verbose_name="Próxima Tentativa")
    
    # Resultados e erros
    result = models.JSONField(null=True, blank=True, verbose_name="Resultado")
    error_message = models.TextField(blank=True, verbose_name="Mensagem de Erro")
    error_details = models.JSONField(null=True, blank=True, verbose_name="Detalhes do Erro")
    execution_log = models.JSONField(default=list, verbose_name="Log de Execução")
    
    # Metadados
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Atualizado em")
    started_at = models.DateTimeField(null=True, blank=True, verbose_name="Iniciado em")
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name="Concluído em")
    created_by = models.ForeignKey(
        'auth.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Criado por"
    )
    
    class Meta:
        verbose_name = "Tarefa Reexecutável"
        verbose_name_plural = "Tarefas Reexecutáveis"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'next_retry_at']),
            models.Index(fields=['task_type', 'status']),
        ]
    
    def __str__(self):
        return f"{self.task_name} - {self.status}"
    
    def add_log_entry(self, message: str, level: str = 'info', details: Dict = None):
        """Adiciona entrada no log de execução"""
        log_entry = {
            'timestamp': timezone.now().isoformat(),
            'level': level,
            'message': message,
            'attempt': self.current_attempt,
            'details': details or {}
        }
        
        if not isinstance(self.execution_log, list):
            self.execution_log = []
        
        self.execution_log.append(log_entry)
        self.save(update_fields=['execution_log'])
    
    def can_retry(self) -> bool:
        """Verifica se a tarefa pode ser reexecutada"""
        return (
            self.status in ['pending', 'failed'] and
            self.current_attempt < self.max_attempts and
            (self.next_retry_at is None or self.next_retry_at <= timezone.now())
        )
    
    def mark_as_running(self):
        """Marca tarefa como em execução"""
        self.status = 'running'
        self.started_at = timezone.now()
        self.current_attempt += 1
        self.save(update_fields=['status', 'started_at', 'current_attempt'])
    
    def mark_as_completed(self, result: Any = None):
        """Marca tarefa como concluída"""
        self.status = 'completed'
        self.completed_at = timezone.now()
        self.result = result
        self.save(update_fields=['status', 'completed_at', 'result'])
    
    def mark_as_failed(self, error_message: str, error_details: Dict = None):
        """Marca tarefa como falhou"""
        from datetime import timedelta
        
        self.status = 'failed'
        self.error_message = error_message
        self.error_details = error_details or {}
        
        # Calcula próxima tentativa se ainda há tentativas disponíveis
        if self.current_attempt < self.max_attempts:
            delay = min(
                2 ** (self.current_attempt - 1),  # Exponential backoff
                300  # Máximo 5 minutos
            )
            self.next_retry_at = timezone.now() + timedelta(seconds=delay)
            self.status = 'pending'  # Volta para pendente para retry
        
        self.save(update_fields=['status', 'error_message', 'error_details', 'next_retry_at'])
