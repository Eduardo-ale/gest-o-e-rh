import uuid
from django.db import models
from django.utils import timezone
from django.core.validators import RegexValidator
from authentication.models import Employee


class Device(models.Model):
    """Modelo para dispositivos de ponto eletrônico"""
    DEVICE_TYPES = [
        ('biometric', 'Biométrico'),
        ('rfid', 'RFID/Cartão'),
        ('facial', 'Reconhecimento Facial'),
        ('pin', 'PIN/Senha'),
        ('mobile', 'Aplicativo Mobile'),
    ]
    
    STATUS_CHOICES = [
        ('active', 'Ativo'),
        ('inactive', 'Inativo'),
        ('maintenance', 'Manutenção'),
        ('offline', 'Offline'),
        ('error', 'Erro'),
    ]
    
    CONNECTION_TYPES = [
        ('tcp', 'TCP/IP'),
        ('serial', 'Serial'),
        ('usb', 'USB'),
        ('wifi', 'Wi-Fi'),
        ('ethernet', 'Ethernet'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device_id = models.CharField(
        max_length=50, 
        unique=True,
        validators=[RegexValidator(r'^[A-Za-z0-9_-]+$', 'ID deve conter apenas letras, números, _ e -')],
        verbose_name="ID do Dispositivo"
    )
    name = models.CharField(max_length=100, verbose_name="Nome do Dispositivo")
    description = models.TextField(blank=True, verbose_name="Descrição")
    device_type = models.CharField(
        max_length=20,
        choices=DEVICE_TYPES,
        verbose_name="Tipo de Dispositivo"
    )
    
    # Configurações de conexão
    connection_type = models.CharField(
        max_length=20,
        choices=CONNECTION_TYPES,
        default='tcp',
        verbose_name="Tipo de Conexão"
    )
    ip_address = models.GenericIPAddressField(
        null=True, 
        blank=True,
        verbose_name="Endereço IP"
    )
    port = models.PositiveIntegerField(
        null=True, 
        blank=True,
        verbose_name="Porta"
    )
    serial_port = models.CharField(
        max_length=20, 
        blank=True,
        verbose_name="Porta Serial"
    )
    
    # Configurações do dispositivo
    location = models.CharField(max_length=200, verbose_name="Localização")
    timezone_name = models.CharField(
        max_length=50,
        default='America/Sao_Paulo',
        verbose_name="Fuso Horário"
    )
    
    # Status e configurações
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='active',
        verbose_name="Status"
    )
    is_online = models.BooleanField(default=False, verbose_name="Online")
    last_sync = models.DateTimeField(null=True, blank=True, verbose_name="Última Sincronização")
    last_heartbeat = models.DateTimeField(null=True, blank=True, verbose_name="Último Heartbeat")
    
    # Configurações de sincronização
    sync_interval = models.PositiveIntegerField(
        default=300,  # 5 minutos
        verbose_name="Intervalo de Sincronização (segundos)"
    )
    auto_sync_enabled = models.BooleanField(default=True, verbose_name="Sincronização Automática")
    offline_storage_enabled = models.BooleanField(default=True, verbose_name="Armazenamento Offline")
    max_offline_records = models.PositiveIntegerField(
        default=10000,
        verbose_name="Máximo de Registros Offline"
    )
    
    # Configurações de autenticação
    auth_key = models.CharField(
        max_length=255,
        blank=True,
        verbose_name="Chave de Autenticação"
    )
    firmware_version = models.CharField(
        max_length=50,
        blank=True,
        verbose_name="Versão do Firmware"
    )
    
    # Metadados
    configuration = models.JSONField(
        default=dict,
        verbose_name="Configurações Específicas",
        help_text="Configurações específicas do tipo de dispositivo"
    )
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Atualizado em")

    class Meta:
        verbose_name = "Dispositivo"
        verbose_name_plural = "Dispositivos"
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.device_id})"

    def update_heartbeat(self):
        """Atualiza o timestamp do último heartbeat"""
        self.last_heartbeat = timezone.now()
        self.is_online = True
        self.save(update_fields=['last_heartbeat', 'is_online'])

    def mark_offline(self):
        """Marca o dispositivo como offline"""
        self.is_online = False
        self.save(update_fields=['is_online'])

    def get_connection_string(self):
        """Retorna string de conexão baseada no tipo"""
        if self.connection_type == 'tcp' and self.ip_address and self.port:
            return f"tcp://{self.ip_address}:{self.port}"
        elif self.connection_type == 'serial' and self.serial_port:
            return f"serial://{self.serial_port}"
        return None


class DeviceEmployee(models.Model):
    """Modelo para associar funcionários aos dispositivos"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device = models.ForeignKey(
        Device,
        on_delete=models.CASCADE,
        related_name='employees',
        verbose_name="Dispositivo"
    )
    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name='devices',
        verbose_name="Funcionário"
    )
    
    # Dados específicos do dispositivo
    device_user_id = models.CharField(
        max_length=50,
        verbose_name="ID do Usuário no Dispositivo",
        help_text="ID interno do usuário no dispositivo"
    )
    biometric_template = models.BinaryField(
        null=True,
        blank=True,
        verbose_name="Template Biométrico"
    )
    rfid_card_number = models.CharField(
        max_length=50,
        blank=True,
        verbose_name="Número do Cartão RFID"
    )
    pin_code = models.CharField(
        max_length=10,
        blank=True,
        verbose_name="Código PIN"
    )
    
    # Status
    is_active = models.BooleanField(default=True, verbose_name="Ativo")
    enrolled_at = models.DateTimeField(auto_now_add=True, verbose_name="Cadastrado em")
    last_used = models.DateTimeField(null=True, blank=True, verbose_name="Último Uso")
    
    # Configurações específicas
    permissions = models.JSONField(
        default=dict,
        verbose_name="Permissões",
        help_text="Permissões específicas do usuário no dispositivo"
    )

    class Meta:
        verbose_name = "Funcionário do Dispositivo"
        verbose_name_plural = "Funcionários dos Dispositivos"
        unique_together = [['device', 'employee'], ['device', 'device_user_id']]

    def __str__(self):
        return f"{self.employee.full_name} - {self.device.name}"


class DeviceSyncLog(models.Model):
    """Modelo para log de sincronizações com dispositivos"""
    SYNC_TYPES = [
        ('manual', 'Manual'),
        ('automatic', 'Automática'),
        ('scheduled', 'Agendada'),
        ('recovery', 'Recuperação'),
    ]
    
    STATUS_CHOICES = [
        ('success', 'Sucesso'),
        ('partial', 'Parcial'),
        ('failed', 'Falha'),
        ('timeout', 'Timeout'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device = models.ForeignKey(
        Device,
        on_delete=models.CASCADE,
        related_name='sync_logs',
        verbose_name="Dispositivo"
    )
    
    sync_type = models.CharField(
        max_length=20,
        choices=SYNC_TYPES,
        verbose_name="Tipo de Sincronização"
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        verbose_name="Status"
    )
    
    # Estatísticas da sincronização
    records_sent = models.PositiveIntegerField(default=0, verbose_name="Registros Enviados")
    records_received = models.PositiveIntegerField(default=0, verbose_name="Registros Recebidos")
    records_processed = models.PositiveIntegerField(default=0, verbose_name="Registros Processados")
    records_failed = models.PositiveIntegerField(default=0, verbose_name="Registros com Falha")
    
    # Tempos
    started_at = models.DateTimeField(verbose_name="Iniciado em")
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name="Concluído em")
    duration_seconds = models.PositiveIntegerField(null=True, blank=True, verbose_name="Duração (segundos)")
    
    # Detalhes
    error_message = models.TextField(blank=True, verbose_name="Mensagem de Erro")
    details = models.JSONField(
        default=dict,
        verbose_name="Detalhes",
        help_text="Detalhes específicos da sincronização"
    )
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")

    class Meta:
        verbose_name = "Log de Sincronização"
        verbose_name_plural = "Logs de Sincronização"
        ordering = ['-started_at']

    def __str__(self):
        return f"{self.device.name} - {self.get_sync_type_display()} - {self.status}"

    def calculate_duration(self):
        """Calcula e salva a duração da sincronização"""
        if self.started_at and self.completed_at:
            duration = self.completed_at - self.started_at
            self.duration_seconds = int(duration.total_seconds())
            self.save(update_fields=['duration_seconds'])


class OfflineRecord(models.Model):
    """Modelo para armazenar registros offline dos dispositivos"""
    STATUS_CHOICES = [
        ('pending', 'Pendente'),
        ('processed', 'Processado'),
        ('failed', 'Falha'),
        ('duplicate', 'Duplicado'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device = models.ForeignKey(
        Device,
        on_delete=models.CASCADE,
        related_name='offline_records',
        verbose_name="Dispositivo"
    )
    
    # Dados do registro original
    device_user_id = models.CharField(max_length=50, verbose_name="ID do Usuário no Dispositivo")
    device_timestamp = models.DateTimeField(verbose_name="Timestamp do Dispositivo")
    record_type = models.CharField(max_length=20, verbose_name="Tipo de Registro")
    
    # Dados adicionais do dispositivo
    device_record_id = models.CharField(
        max_length=100,
        verbose_name="ID do Registro no Dispositivo"
    )
    raw_data = models.JSONField(
        default=dict,
        verbose_name="Dados Brutos",
        help_text="Dados brutos recebidos do dispositivo"
    )
    
    # Status de processamento
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        verbose_name="Status"
    )
    processed_at = models.DateTimeField(null=True, blank=True, verbose_name="Processado em")
    error_message = models.TextField(blank=True, verbose_name="Mensagem de Erro")
    
    # Referência ao registro processado
    time_record = models.ForeignKey(
        'TimeRecord',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Registro de Ponto"
    )
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Atualizado em")

    class Meta:
        verbose_name = "Registro Offline"
        verbose_name_plural = "Registros Offline"
        ordering = ['-device_timestamp']
        unique_together = ['device', 'device_record_id']

    def __str__(self):
        return f"{self.device.name} - {self.device_user_id} - {self.device_timestamp}"