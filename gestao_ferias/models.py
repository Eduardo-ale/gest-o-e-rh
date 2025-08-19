import uuid
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from django.core.exceptions import ValidationError
from decimal import Decimal
from datetime import date, timedelta
from authentication.models import Employee, User


class VacationPeriod(models.Model):
    """Modelo para período aquisitivo de férias"""
    STATUS_CHOICES = [
        ('ativo', 'Ativo'),
        ('vencido', 'Vencido'),
        ('utilizado', 'Utilizado'),
        ('parcial', 'Parcialmente Utilizado'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    employee = models.ForeignKey(
        Employee, 
        on_delete=models.CASCADE, 
        related_name='vacation_periods',
        verbose_name="Funcionário"
    )
    reference_date = models.DateField(verbose_name="Data de Referência")
    start_date = models.DateField(verbose_name="Início do Período Aquisitivo")
    end_date = models.DateField(verbose_name="Fim do Período Aquisitivo")
    days_earned = models.IntegerField(
        default=30,
        validators=[MinValueValidator(0), MaxValueValidator(30)],
        verbose_name="Dias Adquiridos"
    )
    days_used = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name="Dias Utilizados"
    )
    days_remaining = models.IntegerField(
        default=30,
        validators=[MinValueValidator(0)],
        verbose_name="Dias Restantes"
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='ativo',
        verbose_name="Status"
    )
    expiry_date = models.DateField(verbose_name="Data de Vencimento")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Atualizado em")

    class Meta:
        verbose_name = "Período de Férias"
        verbose_name_plural = "Períodos de Férias"
        ordering = ['-reference_date']
        unique_together = ['employee', 'reference_date']

    def __str__(self):
        return f"{self.employee.full_name} - {self.reference_date.year}/{self.reference_date.year + 1}"

    def clean(self):
        """Validações customizadas"""
        if self.start_date and self.end_date and self.start_date >= self.end_date:
            raise ValidationError({'end_date': 'Data fim deve ser posterior à data início.'})
        
        if self.days_used > self.days_earned:
            raise ValidationError({'days_used': 'Dias utilizados não podem ser maiores que dias adquiridos.'})

    def save(self, *args, **kwargs):
        # Calcular dias restantes
        self.days_remaining = self.days_earned - self.days_used
        
        # Atualizar status baseado nos dias utilizados
        if self.days_used == 0:
            self.status = 'ativo'
        elif self.days_used == self.days_earned:
            self.status = 'utilizado'
        elif self.days_used > 0:
            self.status = 'parcial'
        
        # Verificar se está vencido
        if timezone.now().date() > self.expiry_date:
            self.status = 'vencido'
        
        super().save(*args, **kwargs)

    @property
    def is_expired(self):
        """Verifica se o período está vencido"""
        return timezone.now().date() > self.expiry_date

    @property
    def can_request_vacation(self):
        """Verifica se pode solicitar férias neste período"""
        return self.status in ['ativo', 'parcial'] and self.days_remaining > 0


class VacationRequest(models.Model):
    """Modelo para solicitação de férias"""
    STATUS_CHOICES = [
        ('pendente', 'Pendente'),
        ('aprovada', 'Aprovada'),
        ('rejeitada', 'Rejeitada'),
        ('cancelada', 'Cancelada'),
        ('em_andamento', 'Em Andamento'),
        ('finalizada', 'Finalizada'),
    ]

    TYPE_CHOICES = [
        ('individual', 'Individual'),
        ('coletiva', 'Coletiva'),
        ('parcelada', 'Parcelada'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name='vacation_requests',
        verbose_name="Funcionário"
    )
    vacation_period = models.ForeignKey(
        VacationPeriod,
        on_delete=models.CASCADE,
        related_name='requests',
        verbose_name="Período de Férias"
    )
    start_date = models.DateField(verbose_name="Data de Início")
    end_date = models.DateField(verbose_name="Data de Fim")
    days_requested = models.IntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(30)],
        verbose_name="Dias Solicitados"
    )
    request_type = models.CharField(
        max_length=20,
        choices=TYPE_CHOICES,
        default='individual',
        verbose_name="Tipo de Solicitação"
    )
    reason = models.TextField(blank=True, verbose_name="Motivo")
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pendente',
        verbose_name="Status"
    )
    advance_payment = models.BooleanField(
        default=False,
        verbose_name="Adiantamento de 13º"
    )
    advance_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Valor do Adiantamento"
    )
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_vacation_requests',
        verbose_name="Criado por"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Atualizado em")

    class Meta:
        verbose_name = "Solicitação de Férias"
        verbose_name_plural = "Solicitações de Férias"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.employee.full_name} - {self.start_date} a {self.end_date}"

    def clean(self):
        """Validações customizadas"""
        if self.start_date and self.end_date:
            if self.start_date >= self.end_date:
                raise ValidationError({'end_date': 'Data fim deve ser posterior à data início.'})
            
            # Calcular dias úteis
            calculated_days = self._calculate_business_days()
            if self.days_requested != calculated_days:
                raise ValidationError({
                    'days_requested': f'Dias solicitados ({self.days_requested}) não correspondem ao período ({calculated_days} dias úteis).'
                })

        # Validar se há dias suficientes no período
        if self.vacation_period and self.days_requested > self.vacation_period.days_remaining:
            raise ValidationError({
                'days_requested': f'Dias solicitados ({self.days_requested}) excedem dias disponíveis ({self.vacation_period.days_remaining}).'
            })

    def _calculate_business_days(self):
        """Calcula dias úteis entre as datas"""
        if not self.start_date or not self.end_date:
            return 0
        
        current_date = self.start_date
        business_days = 0
        
        while current_date <= self.end_date:
            # Segunda a sexta (0-4)
            if current_date.weekday() < 5:
                business_days += 1
            current_date += timedelta(days=1)
        
        return business_days

    @property
    def can_be_approved(self):
        """Verifica se a solicitação pode ser aprovada"""
        return (
            self.status == 'pendente' and
            self.vacation_period.can_request_vacation and
            self.days_requested <= self.vacation_period.days_remaining
        )

    @property
    def is_active(self):
        """Verifica se a solicitação está ativa"""
        return self.status in ['aprovada', 'em_andamento']


class VacationApproval(models.Model):
    """Modelo para aprovação de férias"""
    ACTION_CHOICES = [
        ('aprovada', 'Aprovada'),
        ('rejeitada', 'Rejeitada'),
        ('cancelada', 'Cancelada'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    vacation_request = models.OneToOneField(
        VacationRequest,
        on_delete=models.CASCADE,
        related_name='approval',
        verbose_name="Solicitação de Férias"
    )
    approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='vacation_approvals',
        verbose_name="Aprovado por"
    )
    action = models.CharField(
        max_length=20,
        choices=ACTION_CHOICES,
        verbose_name="Ação"
    )
    comments = models.TextField(blank=True, verbose_name="Comentários")
    approved_start_date = models.DateField(
        null=True,
        blank=True,
        verbose_name="Data de Início Aprovada"
    )
    approved_end_date = models.DateField(
        null=True,
        blank=True,
        verbose_name="Data de Fim Aprovada"
    )
    approved_days = models.IntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
        verbose_name="Dias Aprovados"
    )
    vacation_pay = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Valor das Férias"
    )
    one_third_bonus = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="1/3 Constitucional"
    )
    total_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Valor Total"
    )
    approved_at = models.DateTimeField(auto_now_add=True, verbose_name="Aprovado em")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Atualizado em")

    class Meta:
        verbose_name = "Aprovação de Férias"
        verbose_name_plural = "Aprovações de Férias"
        ordering = ['-approved_at']

    def __str__(self):
        return f"{self.vacation_request.employee.full_name} - {self.get_action_display()}"

    def clean(self):
        """Validações customizadas"""
        if self.approved_start_date and self.approved_end_date:
            if self.approved_start_date >= self.approved_end_date:
                raise ValidationError({
                    'approved_end_date': 'Data fim aprovada deve ser posterior à data início aprovada.'
                })

    def save(self, *args, **kwargs):
        # Calcular valor total
        self.total_amount = self.vacation_pay + self.one_third_bonus
        
        # Atualizar status da solicitação
        if self.action == 'aprovada':
            self.vacation_request.status = 'aprovada'
        elif self.action == 'rejeitada':
            self.vacation_request.status = 'rejeitada'
        elif self.action == 'cancelada':
            self.vacation_request.status = 'cancelada'
        
        self.vacation_request.save()
        
        super().save(*args, **kwargs)


class CollectiveVacation(models.Model):
    """Modelo para férias coletivas"""
    STATUS_CHOICES = [
        ('planejada', 'Planejada'),
        ('ativa', 'Ativa'),
        ('finalizada', 'Finalizada'),
        ('cancelada', 'Cancelada'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name="Nome")
    description = models.TextField(blank=True, verbose_name="Descrição")
    start_date = models.DateField(verbose_name="Data de Início")
    end_date = models.DateField(verbose_name="Data de Fim")
    days_count = models.IntegerField(
        validators=[MinValueValidator(1)],
        verbose_name="Quantidade de Dias"
    )
    department = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Departamento"
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='planejada',
        verbose_name="Status"
    )
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_collective_vacations',
        verbose_name="Criado por"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Atualizado em")

    class Meta:
        verbose_name = "Férias Coletivas"
        verbose_name_plural = "Férias Coletivas"
        ordering = ['-start_date']

    def __str__(self):
        return f"{self.name} - {self.start_date} a {self.end_date}"

    def clean(self):
        """Validações customizadas"""
        if self.start_date and self.end_date and self.start_date >= self.end_date:
            raise ValidationError({'end_date': 'Data fim deve ser posterior à data início.'})

    @property
    def affected_employees_count(self):
        """Conta funcionários afetados pelas férias coletivas"""
        if self.department:
            return Employee.objects.filter(
                department=self.department,
                status='ativo'
            ).count()
        return Employee.objects.filter(status='ativo').count()


class VacationNotification(models.Model):
    """Modelo para notificações de férias"""
    TYPE_CHOICES = [
        ('solicitacao', 'Nova Solicitação'),
        ('aprovacao', 'Aprovação'),
        ('rejeicao', 'Rejeição'),
        ('cancelamento', 'Cancelamento'),
        ('lembrete', 'Lembrete'),
        ('vencimento', 'Vencimento'),
    ]

    STATUS_CHOICES = [
        ('pendente', 'Pendente'),
        ('enviada', 'Enviada'),
        ('lida', 'Lida'),
        ('erro', 'Erro'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    vacation_request = models.ForeignKey(
        VacationRequest,
        on_delete=models.CASCADE,
        related_name='notifications',
        null=True,
        blank=True,
        verbose_name="Solicitação de Férias"
    )
    recipient = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='vacation_notifications',
        verbose_name="Destinatário"
    )
    notification_type = models.CharField(
        max_length=20,
        choices=TYPE_CHOICES,
        verbose_name="Tipo de Notificação"
    )
    title = models.CharField(max_length=200, verbose_name="Título")
    message = models.TextField(verbose_name="Mensagem")
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pendente',
        verbose_name="Status"
    )
    sent_at = models.DateTimeField(null=True, blank=True, verbose_name="Enviado em")
    read_at = models.DateTimeField(null=True, blank=True, verbose_name="Lido em")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")

    class Meta:
        verbose_name = "Notificação de Férias"
        verbose_name_plural = "Notificações de Férias"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.recipient.get_full_name()} - {self.title}"

    def mark_as_read(self):
        """Marca notificação como lida"""
        if self.status != 'lida':
            self.status = 'lida'
            self.read_at = timezone.now()
            self.save()

    def mark_as_sent(self):
        """Marca notificação como enviada"""
        if self.status == 'pendente':
            self.status = 'enviada'
            self.sent_at = timezone.now()
            self.save()


class VacationDocument(models.Model):
    """Modelo para armazenamento de documentos de férias"""
    DOCUMENT_TYPES = [
        ('aviso', 'Aviso de Férias'),
        ('recibo', 'Recibo de Férias'),
        ('comunicacao', 'Comunicação Oficial'),
        ('bundle', 'Pacote Completo'),
    ]

    STATUS_CHOICES = [
        ('gerado', 'Gerado'),
        ('assinado', 'Assinado'),
        ('arquivado', 'Arquivado'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    vacation_approval = models.ForeignKey(
        VacationApproval,
        on_delete=models.CASCADE,
        related_name='documents',
        verbose_name="Aprovação de Férias"
    )
    document_type = models.CharField(
        max_length=20,
        choices=DOCUMENT_TYPES,
        verbose_name="Tipo de Documento"
    )
    file_name = models.CharField(max_length=255, verbose_name="Nome do Arquivo")
    file_path = models.CharField(max_length=500, verbose_name="Caminho do Arquivo")
    file_size = models.PositiveIntegerField(verbose_name="Tamanho do Arquivo (bytes)")
    file_hash = models.CharField(
        max_length=64,
        verbose_name="Hash SHA-256 do Arquivo",
        help_text="Para verificação de integridade"
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='gerado',
        verbose_name="Status"
    )
    generated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='generated_vacation_documents',
        verbose_name="Gerado por"
    )
    signed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='signed_vacation_documents',
        verbose_name="Assinado por"
    )
    signature_date = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Data da Assinatura"
    )
    digital_signature = models.TextField(
        blank=True,
        verbose_name="Assinatura Digital",
        help_text="Hash da assinatura digital"
    )
    access_count = models.PositiveIntegerField(
        default=0,
        verbose_name="Contador de Acessos"
    )
    last_accessed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Último Acesso"
    )
    last_accessed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='accessed_vacation_documents',
        verbose_name="Último Acesso por"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Atualizado em")

    class Meta:
        verbose_name = "Documento de Férias"
        verbose_name_plural = "Documentos de Férias"
        ordering = ['-created_at']
        unique_together = ['vacation_approval', 'document_type']

    def __str__(self):
        return f"{self.get_document_type_display()} - {self.vacation_approval.vacation_request.employee.full_name}"

    def record_access(self, user: User):
        """Registra acesso ao documento"""
        self.access_count += 1
        self.last_accessed_at = timezone.now()
        self.last_accessed_by = user
        self.save(update_fields=['access_count', 'last_accessed_at', 'last_accessed_by'])

    def sign_document(self, user: User, signature_hash: str):
        """Assina o documento digitalmente"""
        self.signed_by = user
        self.signature_date = timezone.now()
        self.digital_signature = signature_hash
        self.status = 'assinado'
        self.save()

    @property
    def is_signed(self):
        """Verifica se o documento está assinado"""
        return self.status == 'assinado' and self.digital_signature

    @property
    def file_size_mb(self):
        """Retorna tamanho do arquivo em MB"""
        return round(self.file_size / (1024 * 1024), 2)
