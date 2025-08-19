from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class AuditLog(models.Model):
    """Modelo para armazenar logs de auditoria das ações do usuário."""
    
    ACTION_CHOICES = [
        ('CREATE', 'Criar'),
        ('UPDATE', 'Atualizar'),
        ('DELETE', 'Excluir'),
        ('VIEW', 'Visualizar'),
        ('LOGIN', 'Login'),
        ('LOGOUT', 'Logout'),
        ('EXPORT', 'Exportar'),
        ('IMPORT', 'Importar'),
        ('PASSWORD_CHANGE', 'Alterar Senha'),
        ('UNKNOWN', 'Desconhecido'),
    ]
    
    RESOURCE_CHOICES = [
        ('EMPLOYEE', 'Funcionário'),
        ('PAYROLL', 'Folha de Pagamento'),
        ('TIMECARD', 'Controle de Ponto'),
        ('VACATION', 'Férias'),
        ('HIRING', 'Admissão'),
        ('REPORT', 'Relatório'),
        ('USER', 'Usuário'),
        ('ADMIN', 'Administração'),
        ('SYSTEM', 'Sistema'),
    ]
    
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='sistema_audit_logs',
        verbose_name='Usuário'
    )
    action = models.CharField(
        max_length=20, 
        choices=ACTION_CHOICES,
        verbose_name='Ação'
    )
    resource = models.CharField(
        max_length=20, 
        choices=RESOURCE_CHOICES,
        verbose_name='Recurso'
    )
    ip_address = models.GenericIPAddressField(
        null=True, 
        blank=True,
        verbose_name='Endereço IP'
    )
    user_agent = models.CharField(
        max_length=500, 
        blank=True,
        verbose_name='User Agent'
    )
    request_path = models.CharField(
        max_length=500,
        verbose_name='Caminho da Requisição'
    )
    request_method = models.CharField(
        max_length=10,
        verbose_name='Método HTTP'
    )
    response_status = models.IntegerField(
        verbose_name='Status da Resposta'
    )
    success = models.BooleanField(
        default=True,
        verbose_name='Sucesso'
    )
    request_id = models.CharField(
        max_length=36,
        unique=True,
        verbose_name='ID da Requisição'
    )
    timestamp = models.DateTimeField(
        default=timezone.now,
        verbose_name='Data/Hora'
    )
    
    class Meta:
        verbose_name = 'Log de Auditoria'
        verbose_name_plural = 'Logs de Auditoria'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['user', 'timestamp']),
            models.Index(fields=['action', 'timestamp']),
            models.Index(fields=['resource', 'timestamp']),
            models.Index(fields=['ip_address', 'timestamp']),
            models.Index(fields=['success', 'timestamp']),
        ]
    
    def __str__(self):
        user_str = self.user.username if self.user else 'Anônimo'
        return f"{user_str} - {self.get_action_display()} - {self.get_resource_display()} - {self.timestamp}"


class SecurityAlert(models.Model):
    """Modelo para armazenar alertas de segurança."""
    
    SEVERITY_CHOICES = [
        ('LOW', 'Baixa'),
        ('MEDIUM', 'Média'),
        ('HIGH', 'Alta'),
        ('CRITICAL', 'Crítica'),
    ]
    
    STATUS_CHOICES = [
        ('OPEN', 'Aberto'),
        ('INVESTIGATING', 'Investigando'),
        ('RESOLVED', 'Resolvido'),
        ('FALSE_POSITIVE', 'Falso Positivo'),
    ]
    
    id = models.AutoField(primary_key=True)
    alert_type = models.CharField(
        max_length=50,
        verbose_name='Tipo de Alerta'
    )
    severity = models.CharField(
        max_length=10,
        choices=SEVERITY_CHOICES,
        default='MEDIUM',
        verbose_name='Severidade'
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='OPEN',
        verbose_name='Status'
    )
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='security_alerts',
        verbose_name='Usuário Relacionado'
    )
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        verbose_name='Endereço IP'
    )
    description = models.TextField(
        verbose_name='Descrição'
    )
    details = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Detalhes'
    )
    created_at = models.DateTimeField(
        default=timezone.now,
        verbose_name='Criado em'
    )
    resolved_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Resolvido em'
    )
    resolved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='resolved_security_alerts',
        verbose_name='Resolvido por'
    )
    
    class Meta:
        verbose_name = 'Alerta de Segurança'
        verbose_name_plural = 'Alertas de Segurança'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['severity', 'status']),
            models.Index(fields=['user', 'created_at']),
            models.Index(fields=['ip_address', 'created_at']),
        ]
    
    def __str__(self):
        return f"{self.alert_type} - {self.get_severity_display()} - {self.created_at}"