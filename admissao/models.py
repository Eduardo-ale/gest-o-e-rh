from django.db import models
from django.contrib.auth.models import User
from django.core.validators import RegexValidator
import uuid
from decimal import Decimal


class HiringProcess(models.Model):
    """Modelo para gerenciar o processo de contratação de novos colaboradores"""
    
    STATUS_CHOICES = [
        ('iniciado', 'Iniciado'),
        ('documentos_pendentes', 'Documentos Pendentes'),
        ('validacao', 'Em Validação'),
        ('contrato_gerado', 'Contrato Gerado'),
        ('assinado', 'Assinado'),
        ('finalizado', 'Finalizado'),
        ('cancelado', 'Cancelado'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    employee_code = models.CharField(max_length=20, unique=True, verbose_name="Código do Funcionário")
    
    # Dados pessoais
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
    email = models.EmailField(verbose_name="Email")
    phone = models.CharField(max_length=20, verbose_name="Telefone")
    address = models.JSONField(verbose_name="Endereço")
    
    # Dados contratuais
    hire_date = models.DateField(verbose_name="Data de Admissão")
    base_salary = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Salário Base")
    department = models.CharField(max_length=100, verbose_name="Departamento")
    position = models.CharField(max_length=100, verbose_name="Cargo")
    work_schedule = models.CharField(max_length=50, verbose_name="Jornada de Trabalho")
    
    # Dados bancários
    bank_details = models.JSONField(verbose_name="Dados Bancários")
    
    # Controle do processo
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='iniciado', verbose_name="Status")
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, verbose_name="Criado por")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Atualizado em")
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name="Finalizado em")
    
    # Observações
    notes = models.TextField(blank=True, verbose_name="Observações")
    
    class Meta:
        verbose_name = "Processo de Contratação"
        verbose_name_plural = "Processos de Contratação"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.full_name} - {self.employee_code}"
    
    @property
    def is_completed(self):
        return self.status == 'finalizado'
    
    @property
    def completion_percentage(self):
        """Calcula a porcentagem de conclusão baseada no checklist"""
        checklist = self.document_checklist.first()
        if not checklist:
            return 0
        return checklist.completion_percentage


class DocumentChecklist(models.Model):
    """Checklist de documentos necessários para admissão"""
    
    hiring_process = models.ForeignKey(
        HiringProcess, 
        on_delete=models.CASCADE, 
        related_name='document_checklist',
        verbose_name="Processo de Contratação"
    )
    
    # Documentos pessoais
    rg_copy = models.BooleanField(default=False, verbose_name="Cópia do RG")
    cpf_copy = models.BooleanField(default=False, verbose_name="Cópia do CPF")
    birth_certificate = models.BooleanField(default=False, verbose_name="Certidão de Nascimento")
    proof_of_address = models.BooleanField(default=False, verbose_name="Comprovante de Residência")
    photo_3x4 = models.BooleanField(default=False, verbose_name="Foto 3x4")
    
    # Documentos trabalhistas
    work_card = models.BooleanField(default=False, verbose_name="Carteira de Trabalho")
    pis_card = models.BooleanField(default=False, verbose_name="Cartão PIS")
    voter_registration = models.BooleanField(default=False, verbose_name="Título de Eleitor")
    military_certificate = models.BooleanField(default=False, verbose_name="Certificado Militar")
    
    # Documentos bancários
    bank_account_proof = models.BooleanField(default=False, verbose_name="Comprovante de Conta Bancária")
    
    # Documentos de saúde
    medical_exam = models.BooleanField(default=False, verbose_name="Exame Médico Admissional")
    
    # Documentos educacionais
    education_certificate = models.BooleanField(default=False, verbose_name="Certificado de Escolaridade")
    
    # Documentos familiares (se aplicável)
    marriage_certificate = models.BooleanField(default=False, verbose_name="Certidão de Casamento")
    children_birth_certificates = models.BooleanField(default=False, verbose_name="Certidões de Nascimento dos Filhos")
    
    # Controle
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Atualizado em")
    
    class Meta:
        verbose_name = "Checklist de Documentos"
        verbose_name_plural = "Checklists de Documentos"
    
    def __str__(self):
        return f"Checklist - {self.hiring_process.full_name}"
    
    @property
    def completion_percentage(self):
        """Calcula a porcentagem de documentos coletados"""
        total_fields = 12  # Total de campos de documentos
        completed_fields = sum([
            self.rg_copy, self.cpf_copy, self.birth_certificate, self.proof_of_address,
            self.photo_3x4, self.work_card, self.pis_card, self.voter_registration,
            self.military_certificate, self.bank_account_proof, self.medical_exam,
            self.education_certificate
        ])
        return int((completed_fields / total_fields) * 100)
    
    @property
    def missing_documents(self):
        """Retorna lista de documentos faltantes"""
        missing = []
        document_fields = {
            'rg_copy': 'Cópia do RG',
            'cpf_copy': 'Cópia do CPF',
            'birth_certificate': 'Certidão de Nascimento',
            'proof_of_address': 'Comprovante de Residência',
            'photo_3x4': 'Foto 3x4',
            'work_card': 'Carteira de Trabalho',
            'pis_card': 'Cartão PIS',
            'voter_registration': 'Título de Eleitor',
            'military_certificate': 'Certificado Militar',
            'bank_account_proof': 'Comprovante de Conta Bancária',
            'medical_exam': 'Exame Médico Admissional',
            'education_certificate': 'Certificado de Escolaridade'
        }
        
        for field, label in document_fields.items():
            if not getattr(self, field):
                missing.append(label)
        
        return missing


class Contract(models.Model):
    """Modelo para contratos de trabalho"""
    
    CONTRACT_TYPES = [
        ('clt', 'CLT'),
        ('temporario', 'Temporário'),
        ('estagio', 'Estágio'),
        ('terceirizado', 'Terceirizado'),
        ('pj', 'Pessoa Jurídica'),
    ]
    
    STATUS_CHOICES = [
        ('rascunho', 'Rascunho'),
        ('gerado', 'Gerado'),
        ('enviado', 'Enviado para Assinatura'),
        ('assinado_funcionario', 'Assinado pelo Funcionário'),
        ('assinado_empresa', 'Assinado pela Empresa'),
        ('finalizado', 'Finalizado'),
        ('cancelado', 'Cancelado'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hiring_process = models.OneToOneField(
        HiringProcess, 
        on_delete=models.CASCADE, 
        related_name='contract',
        verbose_name="Processo de Contratação"
    )
    
    # Dados do contrato
    contract_number = models.CharField(max_length=50, unique=True, verbose_name="Número do Contrato")
    contract_type = models.CharField(max_length=20, choices=CONTRACT_TYPES, verbose_name="Tipo de Contrato")
    start_date = models.DateField(verbose_name="Data de Início")
    end_date = models.DateField(null=True, blank=True, verbose_name="Data de Término")
    
    # Termos contratuais
    salary = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Salário")
    benefits = models.JSONField(default=dict, verbose_name="Benefícios")
    work_hours = models.CharField(max_length=100, verbose_name="Jornada de Trabalho")
    probation_period = models.IntegerField(default=90, verbose_name="Período de Experiência (dias)")
    
    # Controle de assinaturas
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='rascunho', verbose_name="Status")
    employee_signature_date = models.DateTimeField(null=True, blank=True, verbose_name="Data Assinatura Funcionário")
    company_signature_date = models.DateTimeField(null=True, blank=True, verbose_name="Data Assinatura Empresa")
    signed_by_company = models.ForeignKey(
        User, 
        on_delete=models.PROTECT, 
        null=True, 
        blank=True,
        verbose_name="Assinado pela Empresa por"
    )
    
    # Arquivos
    contract_file = models.FileField(upload_to='contracts/', null=True, blank=True, verbose_name="Arquivo do Contrato")
    
    # Controle
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Atualizado em")
    
    class Meta:
        verbose_name = "Contrato"
        verbose_name_plural = "Contratos"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Contrato {self.contract_number} - {self.hiring_process.full_name}"
    
    @property
    def is_fully_signed(self):
        return (self.employee_signature_date is not None and 
                self.company_signature_date is not None)
    
    @property
    def days_until_probation_end(self):
        """Calcula quantos dias faltam para o fim da experiência"""
        if not self.start_date:
            return None
        
        from datetime import date, timedelta
        probation_end = self.start_date + timedelta(days=self.probation_period)
        today = date.today()
        
        if today > probation_end:
            return 0
        
        return (probation_end - today).days


class OnboardingTask(models.Model):
    """Tarefas de integração para novos colaboradores"""
    
    TASK_TYPES = [
        ('sistema', 'Configuração de Sistema'),
        ('treinamento', 'Treinamento'),
        ('documentacao', 'Documentação'),
        ('equipamento', 'Equipamento'),
        ('acesso', 'Controle de Acesso'),
        ('apresentacao', 'Apresentação'),
    ]
    
    STATUS_CHOICES = [
        ('pendente', 'Pendente'),
        ('em_andamento', 'Em Andamento'),
        ('concluida', 'Concluída'),
        ('cancelada', 'Cancelada'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hiring_process = models.ForeignKey(
        HiringProcess, 
        on_delete=models.CASCADE, 
        related_name='onboarding_tasks',
        verbose_name="Processo de Contratação"
    )
    
    title = models.CharField(max_length=200, verbose_name="Título da Tarefa")
    description = models.TextField(verbose_name="Descrição")
    task_type = models.CharField(max_length=20, choices=TASK_TYPES, verbose_name="Tipo de Tarefa")
    
    # Responsabilidade
    assigned_to = models.ForeignKey(
        User, 
        on_delete=models.PROTECT, 
        related_name='assigned_onboarding_tasks',
        verbose_name="Responsável"
    )
    
    # Prazos
    due_date = models.DateField(verbose_name="Data Limite")
    completed_date = models.DateTimeField(null=True, blank=True, verbose_name="Data de Conclusão")
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pendente', verbose_name="Status")
    priority = models.IntegerField(default=1, verbose_name="Prioridade")
    
    # Controle
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Atualizado em")
    
    class Meta:
        verbose_name = "Tarefa de Integração"
        verbose_name_plural = "Tarefas de Integração"
        ordering = ['priority', 'due_date']
    
    def __str__(self):
        return f"{self.title} - {self.hiring_process.full_name}"
    
    @property
    def is_overdue(self):
        """Verifica se a tarefa está atrasada"""
        from datetime import date
        return self.due_date < date.today() and self.status != 'concluida'
