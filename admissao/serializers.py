"""
Serializers para o módulo de admissão
"""
from rest_framework import serializers
from django.contrib.auth.models import User
from .models import HiringProcess, DocumentChecklist, Contract, OnboardingTask


class UserSerializer(serializers.ModelSerializer):
    """Serializer para usuário"""
    
    class Meta:
        model = User
        fields = ['id', 'username', 'first_name', 'last_name', 'email']


class DocumentChecklistSerializer(serializers.ModelSerializer):
    """Serializer para checklist de documentos"""
    
    completion_percentage = serializers.ReadOnlyField()
    missing_documents = serializers.ReadOnlyField()
    
    class Meta:
        model = DocumentChecklist
        fields = [
            'id', 'hiring_process', 'rg_copy', 'cpf_copy', 'birth_certificate',
            'proof_of_address', 'photo_3x4', 'work_card', 'pis_card',
            'voter_registration', 'military_certificate', 'bank_account_proof',
            'medical_exam', 'education_certificate', 'marriage_certificate',
            'children_birth_certificates', 'completion_percentage', 'missing_documents',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']


class ContractSerializer(serializers.ModelSerializer):
    """Serializer para contratos"""
    
    is_fully_signed = serializers.ReadOnlyField()
    days_until_probation_end = serializers.ReadOnlyField()
    signed_by_company_name = serializers.CharField(
        source='signed_by_company.get_full_name', 
        read_only=True
    )
    
    class Meta:
        model = Contract
        fields = [
            'id', 'hiring_process', 'contract_number', 'contract_type',
            'start_date', 'end_date', 'salary', 'benefits', 'work_hours',
            'probation_period', 'status', 'employee_signature_date',
            'company_signature_date', 'signed_by_company', 'signed_by_company_name',
            'contract_file', 'is_fully_signed', 'days_until_probation_end',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at', 'contract_number']


class OnboardingTaskSerializer(serializers.ModelSerializer):
    """Serializer para tarefas de integração"""
    
    assigned_to_name = serializers.CharField(
        source='assigned_to.get_full_name', 
        read_only=True
    )
    is_overdue = serializers.ReadOnlyField()
    
    class Meta:
        model = OnboardingTask
        fields = [
            'id', 'hiring_process', 'title', 'description', 'task_type',
            'assigned_to', 'assigned_to_name', 'due_date', 'completed_date',
            'status', 'priority', 'is_overdue', 'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']


class HiringProcessSerializer(serializers.ModelSerializer):
    """Serializer para processos de contratação"""
    
    created_by_name = serializers.CharField(
        source='created_by.get_full_name', 
        read_only=True
    )
    completion_percentage = serializers.ReadOnlyField()
    is_completed = serializers.ReadOnlyField()
    document_checklist = DocumentChecklistSerializer(many=True, read_only=True)
    contract = ContractSerializer(read_only=True)
    onboarding_tasks = OnboardingTaskSerializer(many=True, read_only=True)
    
    class Meta:
        model = HiringProcess
        fields = [
            'id', 'employee_code', 'full_name', 'cpf', 'pis', 'birth_date',
            'email', 'phone', 'address', 'hire_date', 'base_salary',
            'department', 'position', 'work_schedule', 'bank_details',
            'status', 'created_by', 'created_by_name', 'notes',
            'completion_percentage', 'is_completed', 'document_checklist',
            'contract', 'onboarding_tasks', 'created_at', 'updated_at',
            'completed_at'
        ]
        read_only_fields = [
            'created_at', 'updated_at', 'employee_code', 'completion_percentage',
            'is_completed'
        ]
    
    def validate_cpf(self, value):
        """Valida formato do CPF"""
        from .validators import DocumentValidator
        
        validator = DocumentValidator()
        if not validator.validate_cpf(value):
            raise serializers.ValidationError("CPF inválido")
        return value
    
    def validate_pis(self, value):
        """Valida formato do PIS"""
        from .validators import DocumentValidator
        
        validator = DocumentValidator()
        if not validator.validate_pis(value):
            raise serializers.ValidationError("PIS inválido")
        return value
    
    def validate_email(self, value):
        """Valida formato do email"""
        from .validators import DocumentValidator
        
        validator = DocumentValidator()
        if not validator.validate_email_format(value):
            raise serializers.ValidationError("Email inválido")
        return value
    
    def validate_phone(self, value):
        """Valida formato do telefone"""
        from .validators import DocumentValidator
        
        validator = DocumentValidator()
        if not validator.validate_phone(value):
            raise serializers.ValidationError("Telefone inválido")
        return value
    
    def validate_bank_details(self, value):
        """Valida dados bancários"""
        from .validators import DocumentValidator
        
        validator = DocumentValidator()
        is_valid, error_msg = validator.validate_bank_account(value)
        if not is_valid:
            raise serializers.ValidationError(error_msg)
        return value
    
    def validate_base_salary(self, value):
        """Valida salário base"""
        from .validators import DocumentValidator
        
        validator = DocumentValidator()
        is_valid, error_msg = validator.validate_salary(float(value))
        if not is_valid:
            raise serializers.ValidationError(error_msg)
        return value


class HiringProcessCreateSerializer(serializers.ModelSerializer):
    """Serializer simplificado para criação de processos"""
    
    class Meta:
        model = HiringProcess
        fields = [
            'full_name', 'cpf', 'pis', 'birth_date', 'email', 'phone',
            'address', 'hire_date', 'base_salary', 'department', 'position',
            'work_schedule', 'bank_details', 'notes'
        ]
    
    def validate_cpf(self, value):
        """Valida CPF único"""
        if HiringProcess.objects.filter(cpf=value).exists():
            raise serializers.ValidationError("CPF já cadastrado")
        
        from .validators import DocumentValidator
        validator = DocumentValidator()
        if not validator.validate_cpf(value):
            raise serializers.ValidationError("CPF inválido")
        return value
    
    def validate_pis(self, value):
        """Valida PIS único"""
        if HiringProcess.objects.filter(pis=value).exists():
            raise serializers.ValidationError("PIS já cadastrado")
        
        from .validators import DocumentValidator
        validator = DocumentValidator()
        if not validator.validate_pis(value):
            raise serializers.ValidationError("PIS inválido")
        return value


class HiringProcessStatusSerializer(serializers.Serializer):
    """Serializer para status detalhado do processo"""
    
    process_id = serializers.UUIDField()
    employee_name = serializers.CharField()
    current_status = serializers.CharField()
    completion_percentage = serializers.IntegerField()
    created_at = serializers.DateTimeField()
    days_since_creation = serializers.IntegerField()
    checklist = serializers.DictField()
    contract = serializers.DictField()
    onboarding_tasks = serializers.ListField()


class DocumentReportSerializer(serializers.Serializer):
    """Serializer para relatório de documentos"""
    
    total_processes = serializers.IntegerField()
    processes_with_missing_docs = serializers.IntegerField()
    most_missing_documents = serializers.DictField()
    processes_details = serializers.ListField()