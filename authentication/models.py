import uuid
from django.db import models
from django.contrib.auth.models import User
from django.core.validators import RegexValidator
from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.fields import GenericForeignKey
from django.utils import timezone


class Role(models.Model):
    """Modelo para definir papéis/funções no sistema"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=50, unique=True, verbose_name="Nome")
    description = models.TextField(blank=True, verbose_name="Descrição")
    is_active = models.BooleanField(default=True, verbose_name="Ativo")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Atualizado em")

    class Meta:
        verbose_name = "Papel"
        verbose_name_plural = "Papéis"
        ordering = ['name']

    def __str__(self):
        return self.name


class Permission(models.Model):
    """Modelo para definir permissões específicas"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, unique=True, verbose_name="Nome")
    codename = models.CharField(max_length=100, unique=True, verbose_name="Código")
    description = models.TextField(blank=True, verbose_name="Descrição")
    module = models.CharField(max_length=50, verbose_name="Módulo")
    is_active = models.BooleanField(default=True, verbose_name="Ativo")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Atualizado em")

    class Meta:
        verbose_name = "Permissão"
        verbose_name_plural = "Permissões"
        ordering = ['module', 'name']

    def __str__(self):
        return f"{self.module} - {self.name}"


class RolePermission(models.Model):
    """Modelo para relacionar papéis com permissões"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name='permissions')
    permission = models.ForeignKey(Permission, on_delete=models.CASCADE, related_name='roles')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")

    class Meta:
        verbose_name = "Papel-Permissão"
        verbose_name_plural = "Papéis-Permissões"
        unique_together = ['role', 'permission']

    def __str__(self):
        return f"{self.role.name} - {self.permission.name}"


class UserProfile(models.Model):
    """Extensão do modelo User do Django"""
    PROFILE_TYPES = [
        ('admin', 'Administrador'),
        ('rh', 'Recursos Humanos'),
        ('gestor', 'Gestor'),
        ('colaborador', 'Colaborador'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    employee_code = models.CharField(
        max_length=20, 
        unique=True, 
        null=True, 
        blank=True,
        verbose_name="Código do Funcionário"
    )
    profile_type = models.CharField(
        max_length=20, 
        choices=PROFILE_TYPES, 
        default='colaborador',
        verbose_name="Tipo de Perfil"
    )
    roles = models.ManyToManyField(Role, blank=True, related_name='user_profiles')
    phone = models.CharField(
        max_length=15, 
        blank=True,
        validators=[RegexValidator(r'^\+?1?\d{9,15}$', 'Número de telefone inválido.')],
        verbose_name="Telefone"
    )
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True, verbose_name="Avatar")
    is_active = models.BooleanField(default=True, verbose_name="Ativo")
    last_login_ip = models.GenericIPAddressField(null=True, blank=True, verbose_name="Último IP")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Atualizado em")

    class Meta:
        verbose_name = "Perfil de Usuário"
        verbose_name_plural = "Perfis de Usuários"
        ordering = ['user__first_name', 'user__last_name']

    def __str__(self):
        return f"{self.user.get_full_name()} ({self.get_profile_type_display()})"

    def get_permissions(self):
        """Retorna todas as permissões do usuário baseadas em seus papéis"""
        permissions = set()
        for role in self.roles.filter(is_active=True):
            role_permissions = role.permissions.filter(permission__is_active=True)
            permissions.update([rp.permission.codename for rp in role_permissions])
        return list(permissions)

    def has_permission(self, permission_codename):
        """Verifica se o usuário tem uma permissão específica"""
        return permission_codename in self.get_permissions()


class Employee(models.Model):
    """Modelo principal para dados dos colaboradores"""
    STATUS_CHOICES = [
        ('ativo', 'Ativo'),
        ('inativo', 'Inativo'),
        ('ferias', 'Em Férias'),
        ('licenca', 'Em Licença'),
        ('demitido', 'Demitido'),
    ]

    GENDER_CHOICES = [
        ('M', 'Masculino'),
        ('F', 'Feminino'),
        ('O', 'Outro'),
    ]

    MARITAL_STATUS_CHOICES = [
        ('solteiro', 'Solteiro(a)'),
        ('casado', 'Casado(a)'),
        ('divorciado', 'Divorciado(a)'),
        ('viuvo', 'Viúvo(a)'),
        ('uniao_estavel', 'União Estável'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_profile = models.OneToOneField(
        UserProfile, 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True,
        related_name='employee'
    )
    employee_code = models.CharField(
        max_length=20, 
        unique=True,
        verbose_name="Código do Funcionário"
    )
    full_name = models.CharField(max_length=200, verbose_name="Nome Completo")
    cpf = models.CharField(
        max_length=14,
        unique=True,
        validators=[RegexValidator(r'^\d{3}\.\d{3}\.\d{3}-\d{2}$', 'CPF deve estar no formato XXX.XXX.XXX-XX')],
        verbose_name="CPF"
    )
    pis = models.CharField(
        max_length=14,
        unique=True,
        validators=[RegexValidator(r'^\d{3}\.\d{5}\.\d{2}-\d{1}$', 'PIS deve estar no formato XXX.XXXXX.XX-X')],
        verbose_name="PIS"
    )
    birth_date = models.DateField(verbose_name="Data de Nascimento")
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES, verbose_name="Gênero")
    marital_status = models.CharField(
        max_length=20, 
        choices=MARITAL_STATUS_CHOICES,
        verbose_name="Estado Civil"
    )
    email = models.EmailField(unique=True, verbose_name="E-mail")
    phone = models.CharField(
        max_length=15,
        validators=[RegexValidator(r'^\+?1?\d{9,15}$', 'Número de telefone inválido.')],
        verbose_name="Telefone"
    )
    address = models.JSONField(default=dict, verbose_name="Endereço")
    hire_date = models.DateField(verbose_name="Data de Admissão")
    termination_date = models.DateField(null=True, blank=True, verbose_name="Data de Demissão")
    status = models.CharField(
        max_length=20, 
        choices=STATUS_CHOICES, 
        default='ativo',
        verbose_name="Status"
    )
    base_salary = models.DecimalField(
        max_digits=10, 
        decimal_places=2,
        verbose_name="Salário Base"
    )
    department = models.CharField(max_length=100, verbose_name="Departamento")
    position = models.CharField(max_length=100, verbose_name="Cargo")
    bank_details = models.JSONField(default=dict, verbose_name="Dados Bancários")
    emergency_contact = models.JSONField(default=dict, verbose_name="Contato de Emergência")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Atualizado em")

    class Meta:
        verbose_name = "Funcionário"
        verbose_name_plural = "Funcionários"
        ordering = ['full_name']

    def __str__(self):
        return f"{self.employee_code} - {self.full_name}"

    def clean(self):
        """Validações customizadas"""
        from django.core.exceptions import ValidationError
        
        # Validar CPF
        if not self._validate_cpf(self.cpf.replace('.', '').replace('-', '')):
            raise ValidationError({'cpf': 'CPF inválido.'})
        
        # Validar PIS
        if not self._validate_pis(self.pis.replace('.', '').replace('-', '')):
            raise ValidationError({'pis': 'PIS inválido.'})
        
        # Validar data de nascimento
        if self.birth_date and self.birth_date >= timezone.now().date():
            raise ValidationError({'birth_date': 'Data de nascimento deve ser anterior à data atual.'})
        
        # Validar data de admissão
        if self.hire_date and self.birth_date and self.hire_date <= self.birth_date:
            raise ValidationError({'hire_date': 'Data de admissão deve ser posterior à data de nascimento.'})

    def _validate_cpf(self, cpf):
        """Validação do dígito verificador do CPF"""
        if len(cpf) != 11 or cpf == cpf[0] * 11:
            return False
        
        # Primeiro dígito verificador
        sum1 = sum(int(cpf[i]) * (10 - i) for i in range(9))
        digit1 = 11 - (sum1 % 11)
        if digit1 >= 10:
            digit1 = 0
        
        # Segundo dígito verificador
        sum2 = sum(int(cpf[i]) * (11 - i) for i in range(10))
        digit2 = 11 - (sum2 % 11)
        if digit2 >= 10:
            digit2 = 0
        
        return cpf[-2:] == f"{digit1}{digit2}"

    def _validate_pis(self, pis):
        """Validação do dígito verificador do PIS"""
        if len(pis) != 11:
            return False
        
        weights = [3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        sum_result = sum(int(pis[i]) * weights[i] for i in range(10))
        remainder = sum_result % 11
        
        if remainder < 2:
            digit = 0
        else:
            digit = 11 - remainder
        
        return int(pis[10]) == digit

    @property
    def age(self):
        """Calcula a idade do funcionário"""
        today = timezone.now().date()
        return today.year - self.birth_date.year - ((today.month, today.day) < (self.birth_date.month, self.birth_date.day))

    @property
    def years_of_service(self):
        """Calcula os anos de serviço"""
        end_date = self.termination_date or timezone.now().date()
        return end_date.year - self.hire_date.year - ((end_date.month, end_date.day) < (self.hire_date.month, self.hire_date.day))


class AuditLog(models.Model):
    """Sistema de auditoria para rastrear ações no sistema"""
    ACTION_CHOICES = [
        ('create', 'Criação'),
        ('update', 'Atualização'),
        ('delete', 'Exclusão'),
        ('login', 'Login'),
        ('logout', 'Logout'),
        ('view', 'Visualização'),
        ('export', 'Exportação'),
        ('import', 'Importação'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, verbose_name="Usuário")
    action = models.CharField(max_length=20, choices=ACTION_CHOICES, verbose_name="Ação")
    model_name = models.CharField(max_length=100, verbose_name="Modelo")
    object_id = models.CharField(max_length=100, null=True, blank=True, verbose_name="ID do Objeto")
    object_repr = models.CharField(max_length=200, verbose_name="Representação do Objeto")
    changes = models.JSONField(default=dict, verbose_name="Alterações")
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name="Endereço IP")
    user_agent = models.TextField(blank=True, verbose_name="User Agent")
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name="Data/Hora")
    
    # Generic foreign key para referenciar qualquer modelo
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE, null=True, blank=True)
    content_object = GenericForeignKey('content_type', 'object_id')

    class Meta:
        verbose_name = "Log de Auditoria"
        verbose_name_plural = "Logs de Auditoria"
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['user', 'timestamp']),
            models.Index(fields=['model_name', 'timestamp']),
            models.Index(fields=['action', 'timestamp']),
        ]

    def __str__(self):
        return f"{self.user} - {self.get_action_display()} - {self.model_name} - {self.timestamp}"

    @classmethod
    def log_action(cls, user, action, obj, changes=None, request=None):
        """Método utilitário para criar logs de auditoria"""
        log_entry = cls(
            user=user,
            action=action,
            model_name=obj._meta.model_name,
            object_id=str(obj.pk),
            object_repr=str(obj),
            changes=changes or {},
            content_object=obj
        )
        
        if request:
            log_entry.ip_address = cls._get_client_ip(request)
            log_entry.user_agent = request.META.get('HTTP_USER_AGENT', '')
        
        log_entry.save()
        return log_entry

    @staticmethod
    def _get_client_ip(request):
        """Obtém o IP real do cliente"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
