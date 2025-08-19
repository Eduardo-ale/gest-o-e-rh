from django.db import transaction
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import date, timedelta
from typing import Dict, List, Optional
import logging
import uuid

from .models import HiringProcess, DocumentChecklist, Contract, OnboardingTask
from .validators import DocumentValidator

logger = logging.getLogger(__name__)


class HiringService:
    """Serviço para gerenciar o processo de contratação de colaboradores"""
    
    def __init__(self):
        self.document_validator = DocumentValidator()
    
    @transaction.atomic
    def create_hiring_process(self, employee_data: Dict, created_by: User) -> HiringProcess:
        """
        Cria um novo processo de contratação
        
        Args:
            employee_data: Dados do colaborador
            created_by: Usuário que está criando o processo
            
        Returns:
            HiringProcess: Processo de contratação criado
        """
        try:
            # Validar dados obrigatórios
            self._validate_employee_data(employee_data)
            
            # Gerar código do funcionário
            employee_code = self._generate_employee_code()
            
            # Criar processo de contratação
            hiring_process = HiringProcess.objects.create(
                employee_code=employee_code,
                full_name=employee_data['full_name'],
                cpf=employee_data['cpf'],
                pis=employee_data['pis'],
                birth_date=employee_data['birth_date'],
                email=employee_data['email'],
                phone=employee_data['phone'],
                address=employee_data.get('address', {}),
                hire_date=employee_data['hire_date'],
                base_salary=employee_data['base_salary'],
                department=employee_data['department'],
                position=employee_data['position'],
                work_schedule=employee_data.get('work_schedule', '8h'),
                bank_details=employee_data['bank_details'],
                created_by=created_by,
                notes=employee_data.get('notes', '')
            )
            
            # Criar checklist de documentos
            self._create_document_checklist(hiring_process)
            
            # Criar tarefas de integração padrão
            self._create_default_onboarding_tasks(hiring_process, created_by)
            
            logger.info(f"Processo de contratação criado: {hiring_process.id} - {hiring_process.full_name}")
            
            return hiring_process
            
        except Exception as e:
            logger.error(f"Erro ao criar processo de contratação: {e}")
            raise ValidationError(f"Erro ao criar processo de contratação: {str(e)}")
    
    def validate_documents(self, process: HiringProcess) -> Dict:
        """
        Valida documentos do processo de contratação
        
        Args:
            process: Processo de contratação
            
        Returns:
            Dict: Resultado da validação
        """
        validation_result = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'checklist_completion': 0
        }
        
        try:
            # Validar dados pessoais
            employee_data = {
                'cpf': process.cpf,
                'pis': process.pis,
                'email': process.email,
                'phone': process.phone,
                'birth_date': process.birth_date,
                'base_salary': process.base_salary,
                'position': process.position,
                'bank_details': process.bank_details
            }
            
            is_valid, errors = self.document_validator.validate_complete_data(employee_data)
            
            if not is_valid:
                validation_result['is_valid'] = False
                validation_result['errors'].extend(errors)
            
            # Verificar checklist de documentos
            checklist = process.document_checklist.first()
            if checklist:
                validation_result['checklist_completion'] = checklist.completion_percentage
                
                if checklist.completion_percentage < 100:
                    validation_result['warnings'].append(
                        f"Documentos faltantes: {', '.join(checklist.missing_documents)}"
                    )
            else:
                validation_result['errors'].append("Checklist de documentos não encontrado")
            
            # Atualizar status do processo baseado na validação
            if validation_result['is_valid'] and validation_result['checklist_completion'] == 100:
                if process.status == 'documentos_pendentes':
                    process.status = 'validacao'
                    process.save()
            
            return validation_result
            
        except Exception as e:
            logger.error(f"Erro ao validar documentos do processo {process.id}: {e}")
            validation_result['is_valid'] = False
            validation_result['errors'].append(f"Erro na validação: {str(e)}")
            return validation_result
    
    @transaction.atomic
    def generate_contract(self, process: HiringProcess, contract_data: Dict = None) -> Contract:
        """
        Gera contrato de trabalho
        
        Args:
            process: Processo de contratação
            contract_data: Dados específicos do contrato (opcional)
            
        Returns:
            Contract: Contrato gerado
        """
        try:
            # Verificar se processo está em estado válido
            if process.status not in ['validacao', 'contrato_gerado']:
                raise ValidationError("Processo deve estar validado para gerar contrato")
            
            # Verificar se já existe contrato
            if hasattr(process, 'contract'):
                logger.warning(f"Contrato já existe para o processo {process.id}")
                return process.contract
            
            # Dados padrão do contrato
            default_contract_data = {
                'contract_type': 'clt',
                'start_date': process.hire_date,
                'salary': process.base_salary,
                'benefits': {},
                'work_hours': process.work_schedule,
                'probation_period': 90
            }
            
            # Mesclar com dados fornecidos
            if contract_data:
                default_contract_data.update(contract_data)
            
            # Gerar número do contrato
            contract_number = self._generate_contract_number()
            
            # Criar contrato
            contract = Contract.objects.create(
                hiring_process=process,
                contract_number=contract_number,
                contract_type=default_contract_data['contract_type'],
                start_date=default_contract_data['start_date'],
                end_date=default_contract_data.get('end_date'),
                salary=default_contract_data['salary'],
                benefits=default_contract_data['benefits'],
                work_hours=default_contract_data['work_hours'],
                probation_period=default_contract_data['probation_period']
            )
            
            # Atualizar status do processo
            process.status = 'contrato_gerado'
            process.save()
            
            logger.info(f"Contrato gerado: {contract.contract_number} para {process.full_name}")
            
            return contract
            
        except Exception as e:
            logger.error(f"Erro ao gerar contrato para processo {process.id}: {e}")
            raise ValidationError(f"Erro ao gerar contrato: {str(e)}")
    
    @transaction.atomic
    def complete_onboarding(self, process: HiringProcess) -> bool:
        """
        Finaliza o processo de integração
        
        Args:
            process: Processo de contratação
            
        Returns:
            bool: True se finalizado com sucesso
        """
        try:
            # Verificar se contrato está assinado
            if not hasattr(process, 'contract') or not process.contract.is_fully_signed:
                raise ValidationError("Contrato deve estar totalmente assinado")
            
            # Verificar se todas as tarefas de integração estão concluídas
            pending_tasks = process.onboarding_tasks.filter(status__in=['pendente', 'em_andamento'])
            if pending_tasks.exists():
                raise ValidationError(f"Existem {pending_tasks.count()} tarefas de integração pendentes")
            
            # Integrar com outros módulos do sistema
            employee = self._integrate_with_modules(process)
            
            # Finalizar processo
            process.status = 'finalizado'
            process.completed_at = timezone.now()
            process.save()
            
            logger.info(f"Processo de contratação finalizado: {process.id} - {process.full_name}")
            
            return True
            
        except Exception as e:
            logger.error(f"Erro ao finalizar processo {process.id}: {e}")
            raise ValidationError(f"Erro ao finalizar processo: {str(e)}")
    
    def get_process_status(self, process: HiringProcess) -> Dict:
        """
        Retorna status detalhado do processo
        
        Args:
            process: Processo de contratação
            
        Returns:
            Dict: Status detalhado
        """
        status_info = {
            'process_id': str(process.id),
            'employee_name': process.full_name,
            'current_status': process.status,
            'completion_percentage': process.completion_percentage,
            'created_at': process.created_at,
            'days_since_creation': (timezone.now().date() - process.created_at.date()).days,
            'checklist': {},
            'contract': {},
            'onboarding_tasks': []
        }
        
        # Informações do checklist
        checklist = process.document_checklist.first()
        if checklist:
            status_info['checklist'] = {
                'completion_percentage': checklist.completion_percentage,
                'missing_documents': checklist.missing_documents
            }
        
        # Informações do contrato
        if hasattr(process, 'contract'):
            contract = process.contract
            status_info['contract'] = {
                'number': contract.contract_number,
                'status': contract.status,
                'is_fully_signed': contract.is_fully_signed,
                'probation_days_remaining': contract.days_until_probation_end
            }
        
        # Tarefas de integração
        for task in process.onboarding_tasks.all():
            status_info['onboarding_tasks'].append({
                'title': task.title,
                'status': task.status,
                'assigned_to': task.assigned_to.get_full_name() or task.assigned_to.username,
                'due_date': task.due_date,
                'is_overdue': task.is_overdue
            })
        
        return status_info
    
    def _validate_employee_data(self, employee_data: Dict) -> None:
        """Valida dados obrigatórios do colaborador"""
        required_fields = [
            'full_name', 'cpf', 'pis', 'birth_date', 'email', 'phone',
            'hire_date', 'base_salary', 'department', 'position', 'bank_details'
        ]
        
        missing_fields = [field for field in required_fields if field not in employee_data]
        if missing_fields:
            raise ValidationError(f"Campos obrigatórios ausentes: {', '.join(missing_fields)}")
        
        # Validação usando DocumentValidator
        is_valid, errors = self.document_validator.validate_complete_data(employee_data)
        if not is_valid:
            raise ValidationError(f"Dados inválidos: {'; '.join(errors)}")
    
    def _generate_employee_code(self) -> str:
        """Gera código único para o funcionário"""
        from datetime import datetime
        
        # Buscar último código gerado no ano atual
        current_year = datetime.now().year
        year_suffix = str(current_year)[-2:]  # Últimos 2 dígitos do ano
        
        # Buscar processos do ano atual
        existing_codes = HiringProcess.objects.filter(
            created_at__year=current_year,
            employee_code__startswith=f'EMP{year_suffix}'
        ).values_list('employee_code', flat=True)
        
        # Extrair números sequenciais
        sequence_numbers = []
        for code in existing_codes:
            try:
                # Formato: EMP24001, EMP24002, etc.
                seq_num = int(code[5:])  # Remove 'EMP24'
                sequence_numbers.append(seq_num)
            except (ValueError, IndexError):
                continue
        
        # Próximo número sequencial
        next_sequence = max(sequence_numbers, default=0) + 1
        
        return f'EMP{year_suffix}{next_sequence:03d}'
    
    def _create_document_checklist(self, hiring_process: HiringProcess) -> DocumentChecklist:
        """Cria checklist de documentos para o processo"""
        return DocumentChecklist.objects.create(hiring_process=hiring_process)
    
    def _create_default_onboarding_tasks(self, hiring_process: HiringProcess, created_by: User) -> None:
        """Cria tarefas padrão de integração"""
        default_tasks = [
            {
                'title': 'Configurar acesso ao sistema',
                'description': 'Criar usuário e configurar permissões no sistema',
                'task_type': 'sistema',
                'priority': 1,
                'days_offset': 0
            },
            {
                'title': 'Entregar equipamentos',
                'description': 'Fornecer computador, telefone e outros equipamentos necessários',
                'task_type': 'equipamento',
                'priority': 1,
                'days_offset': 0
            },
            {
                'title': 'Apresentar equipe e ambiente',
                'description': 'Apresentar novo colaborador à equipe e mostrar as instalações',
                'task_type': 'apresentacao',
                'priority': 2,
                'days_offset': 0
            },
            {
                'title': 'Treinamento de segurança',
                'description': 'Realizar treinamento sobre normas de segurança da empresa',
                'task_type': 'treinamento',
                'priority': 2,
                'days_offset': 1
            },
            {
                'title': 'Configurar controle de ponto',
                'description': 'Cadastrar no sistema de ponto eletrônico',
                'task_type': 'sistema',
                'priority': 1,
                'days_offset': 0
            },
            {
                'title': 'Entregar manual do colaborador',
                'description': 'Fornecer documentação sobre políticas e procedimentos',
                'task_type': 'documentacao',
                'priority': 3,
                'days_offset': 2
            }
        ]
        
        for task_data in default_tasks:
            due_date = hiring_process.hire_date + timedelta(days=task_data['days_offset'])
            
            OnboardingTask.objects.create(
                hiring_process=hiring_process,
                title=task_data['title'],
                description=task_data['description'],
                task_type=task_data['task_type'],
                assigned_to=created_by,
                due_date=due_date,
                priority=task_data['priority']
            )
    
    def _generate_contract_number(self) -> str:
        """Gera número único para o contrato"""
        from datetime import datetime
        
        current_year = datetime.now().year
        year_suffix = str(current_year)[-2:]
        
        # Buscar contratos do ano atual
        existing_numbers = Contract.objects.filter(
            created_at__year=current_year,
            contract_number__startswith=f'CONT{year_suffix}'
        ).values_list('contract_number', flat=True)
        
        # Extrair números sequenciais
        sequence_numbers = []
        for number in existing_numbers:
            try:
                seq_num = int(number[6:])  # Remove 'CONT24'
                sequence_numbers.append(seq_num)
            except (ValueError, IndexError):
                continue
        
        next_sequence = max(sequence_numbers, default=0) + 1
        
        return f'CONT{year_suffix}{next_sequence:04d}'
    
    def _integrate_with_modules(self, process: HiringProcess):
        """Integra o colaborador com outros módulos do sistema"""
        try:
            # Importar modelos de outros módulos
            from authentication.models import Employee, UserProfile
            from django.contrib.auth.models import User
            
            # Criar usuário Django se não existir
            user = None
            try:
                user = User.objects.get(email=process.email)
            except User.DoesNotExist:
                # Gerar username único baseado no email
                username = process.email.split('@')[0]
                counter = 1
                original_username = username
                while User.objects.filter(username=username).exists():
                    username = f"{original_username}{counter}"
                    counter += 1
                
                user = User.objects.create_user(
                    username=username,
                    email=process.email,
                    first_name=process.full_name.split()[0],
                    last_name=' '.join(process.full_name.split()[1:]) if len(process.full_name.split()) > 1 else '',
                    is_active=True
                )
            
            # Criar perfil de usuário
            user_profile, created = UserProfile.objects.get_or_create(
                user=user,
                defaults={
                    'employee_code': process.employee_code,
                    'profile_type': 'colaborador',
                    'phone': process.phone,
                    'is_active': True
                }
            )
            
            # Criar registro no módulo de autenticação
            employee = Employee.objects.create(
                user_profile=user_profile,
                employee_code=process.employee_code,
                full_name=process.full_name,
                cpf=process.cpf,
                pis=process.pis,
                birth_date=process.birth_date,
                gender='O',  # Padrão, pode ser atualizado depois
                marital_status='solteiro',  # Padrão, pode ser atualizado depois
                email=process.email,
                phone=process.phone,
                address=process.address,
                hire_date=process.hire_date,
                base_salary=process.base_salary,
                department=process.department,
                position=process.position,
                bank_details=process.bank_details,
                emergency_contact={},  # Pode ser preenchido depois
                status='ativo'
            )
            
            # Integrar com módulo de controle de ponto
            self._integrate_with_time_tracking(employee)
            
            # Integrar com módulo de folha de pagamento
            self._integrate_with_payroll(employee)
            
            # Integrar com módulo de férias
            self._integrate_with_vacation(employee)
            
            logger.info(f"Colaborador integrado aos módulos: {employee.id}")
            return employee
            
        except Exception as e:
            logger.error(f"Erro ao integrar colaborador com módulos: {e}")
            raise ValidationError(f"Erro na integração: {str(e)}")
    
    def _integrate_with_time_tracking(self, employee):
        """Integra colaborador com módulo de controle de ponto"""
        try:
            from controle_ponto.models import WorkSchedule
            
            # Criar jornada de trabalho padrão
            WorkSchedule.objects.get_or_create(
                employee=employee,
                defaults={
                    'name': f'Jornada {employee.full_name}',
                    'monday_start': '08:00',
                    'monday_end': '17:00',
                    'tuesday_start': '08:00',
                    'tuesday_end': '17:00',
                    'wednesday_start': '08:00',
                    'wednesday_end': '17:00',
                    'thursday_start': '08:00',
                    'thursday_end': '17:00',
                    'friday_start': '08:00',
                    'friday_end': '17:00',
                    'lunch_break_duration': 60,  # 1 hora de almoço
                    'is_active': True
                }
            )
            
            logger.info(f"Colaborador {employee.employee_code} integrado ao controle de ponto")
            
        except ImportError:
            logger.warning("Módulo de controle de ponto não disponível")
        except Exception as e:
            logger.error(f"Erro ao integrar com controle de ponto: {e}")
    
    def _integrate_with_payroll(self, employee):
        """Integra colaborador com módulo de folha de pagamento"""
        try:
            from folha_pagamento.models import PayrollEmployee
            
            # Criar registro na folha de pagamento
            PayrollEmployee.objects.get_or_create(
                employee=employee,
                defaults={
                    'base_salary': employee.base_salary,
                    'salary_type': 'monthly',
                    'is_active': True,
                    'benefits': {
                        'vale_transporte': True,
                        'vale_refeicao': True,
                        'plano_saude': False
                    }
                }
            )
            
            logger.info(f"Colaborador {employee.employee_code} integrado à folha de pagamento")
            
        except ImportError:
            logger.warning("Módulo de folha de pagamento não disponível")
        except Exception as e:
            logger.error(f"Erro ao integrar com folha de pagamento: {e}")
    
    def _integrate_with_vacation(self, employee):
        """Integra colaborador com módulo de férias"""
        try:
            from gestao_ferias.models import VacationPeriod
            from datetime import timedelta
            
            # Criar período aquisitivo de férias
            VacationPeriod.objects.get_or_create(
                employee=employee,
                start_date=employee.hire_date,
                defaults={
                    'end_date': employee.hire_date + timedelta(days=365),
                    'days_earned': 30,
                    'days_used': 0,
                    'status': 'active'
                }
            )
            
            logger.info(f"Colaborador {employee.employee_code} integrado à gestão de férias")
            
        except ImportError:
            logger.warning("Módulo de gestão de férias não disponível")
        except Exception as e:
            logger.error(f"Erro ao integrar com gestão de férias: {e}")


class DocumentChecklistService:
    """Serviço para gerenciar checklist de documentos"""
    
    def __init__(self):
        self.document_validator = DocumentValidator()
    
    @transaction.atomic
    def update_document_status(self, checklist: DocumentChecklist, document_field: str, status: bool, user: User = None) -> DocumentChecklist:
        """
        Atualiza status de um documento no checklist
        
        Args:
            checklist: Checklist de documentos
            document_field: Campo do documento
            status: Status do documento (True = coletado)
            user: Usuário que está fazendo a alteração
            
        Returns:
            DocumentChecklist: Checklist atualizado
        """
        if hasattr(checklist, document_field):
            old_status = getattr(checklist, document_field)
            setattr(checklist, document_field, status)
            checklist.save()
            
            # Log da alteração
            if user:
                try:
                    from authentication.models import AuditLog
                    AuditLog.log_action(
                        user=user,
                        action='update',
                        obj=checklist,
                        changes={
                            'document_field': document_field,
                            'old_status': old_status,
                            'new_status': status
                        }
                    )
                except ImportError:
                    logger.warning("Módulo de auditoria não disponível")
            
            # Atualizar status do processo se necessário
            hiring_process = checklist.hiring_process
            if checklist.completion_percentage == 100:
                if hiring_process.status in ['iniciado', 'documentos_pendentes']:
                    hiring_process.status = 'validacao'
                    hiring_process.save()
            elif checklist.completion_percentage < 100:
                if hiring_process.status == 'validacao':
                    hiring_process.status = 'documentos_pendentes'
                    hiring_process.save()
            
            logger.info(f"Documento {document_field} atualizado para {status} no checklist {checklist.id}")
        
        return checklist
    
    def get_interactive_checklist(self, checklist: DocumentChecklist) -> Dict:
        """
        Retorna checklist interativo com informações detalhadas
        
        Args:
            checklist: Checklist de documentos
            
        Returns:
            Dict: Checklist interativo
        """
        document_categories = {
            'pessoais': {
                'title': 'Documentos Pessoais',
                'icon': 'fas fa-user',
                'documents': {
                    'rg_copy': {
                        'label': 'Cópia do RG',
                        'description': 'Cópia legível do documento de identidade',
                        'required': True,
                        'status': checklist.rg_copy,
                        'tips': 'Aceitar RG, CNH ou passaporte'
                    },
                    'cpf_copy': {
                        'label': 'Cópia do CPF',
                        'description': 'Cópia do Cadastro de Pessoa Física',
                        'required': True,
                        'status': checklist.cpf_copy,
                        'tips': 'Verificar se CPF está válido'
                    },
                    'birth_certificate': {
                        'label': 'Certidão de Nascimento',
                        'description': 'Certidão de nascimento atualizada',
                        'required': True,
                        'status': checklist.birth_certificate,
                        'tips': 'Aceitar certidão original ou cópia autenticada'
                    },
                    'proof_of_address': {
                        'label': 'Comprovante de Residência',
                        'description': 'Comprovante de endereço atualizado',
                        'required': True,
                        'status': checklist.proof_of_address,
                        'tips': 'Máximo 3 meses de emissão'
                    },
                    'photo_3x4': {
                        'label': 'Foto 3x4',
                        'description': 'Foto recente 3x4',
                        'required': True,
                        'status': checklist.photo_3x4,
                        'tips': '2 fotos coloridas recentes'
                    }
                }
            },
            'trabalhistas': {
                'title': 'Documentos Trabalhistas',
                'icon': 'fas fa-briefcase',
                'documents': {
                    'work_card': {
                        'label': 'Carteira de Trabalho',
                        'description': 'CTPS física ou digital',
                        'required': True,
                        'status': checklist.work_card,
                        'tips': 'Aceitar CTPS física ou digital'
                    },
                    'pis_card': {
                        'label': 'Cartão PIS',
                        'description': 'Documento do PIS/PASEP',
                        'required': True,
                        'status': checklist.pis_card,
                        'tips': 'Verificar se PIS está válido'
                    },
                    'voter_registration': {
                        'label': 'Título de Eleitor',
                        'description': 'Título de eleitor com situação regular',
                        'required': True,
                        'status': checklist.voter_registration,
                        'tips': 'Verificar se está em dia com a Justiça Eleitoral'
                    },
                    'military_certificate': {
                        'label': 'Certificado Militar',
                        'description': 'Certificado de reservista (homens)',
                        'required': True,
                        'status': checklist.military_certificate,
                        'tips': 'Obrigatório para homens entre 18 e 45 anos'
                    }
                }
            },
            'outros': {
                'title': 'Outros Documentos',
                'icon': 'fas fa-file-alt',
                'documents': {
                    'bank_account_proof': {
                        'label': 'Comprovante de Conta Bancária',
                        'description': 'Comprovante de conta corrente ou poupança',
                        'required': True,
                        'status': checklist.bank_account_proof,
                        'tips': 'Extrato ou declaração do banco'
                    },
                    'medical_exam': {
                        'label': 'Exame Médico Admissional',
                        'description': 'Exame médico ocupacional',
                        'required': True,
                        'status': checklist.medical_exam,
                        'tips': 'Deve ser realizado antes da admissão'
                    },
                    'education_certificate': {
                        'label': 'Certificado de Escolaridade',
                        'description': 'Diploma ou certificado de conclusão',
                        'required': True,
                        'status': checklist.education_certificate,
                        'tips': 'Conforme exigência do cargo'
                    }
                }
            },
            'familiares': {
                'title': 'Documentos Familiares',
                'icon': 'fas fa-users',
                'documents': {
                    'marriage_certificate': {
                        'label': 'Certidão de Casamento',
                        'description': 'Certidão de casamento (se aplicável)',
                        'required': False,
                        'status': checklist.marriage_certificate,
                        'tips': 'Apenas para colaboradores casados'
                    },
                    'children_birth_certificates': {
                        'label': 'Certidões de Nascimento dos Filhos',
                        'description': 'Certidões dos filhos menores de 21 anos',
                        'required': False,
                        'status': checklist.children_birth_certificates,
                        'tips': 'Para dependentes no IR e plano de saúde'
                    }
                }
            }
        }
        
        # Calcular estatísticas por categoria
        for category_key, category in document_categories.items():
            total_docs = len(category['documents'])
            completed_docs = sum(1 for doc in category['documents'].values() if doc['status'])
            required_docs = sum(1 for doc in category['documents'].values() if doc['required'])
            completed_required = sum(1 for doc in category['documents'].values() if doc['required'] and doc['status'])
            
            category['stats'] = {
                'total': total_docs,
                'completed': completed_docs,
                'required': required_docs,
                'completed_required': completed_required,
                'completion_percentage': int((completed_docs / total_docs) * 100) if total_docs > 0 else 0
            }
        
        return {
            'checklist_id': str(checklist.id),
            'hiring_process': {
                'id': str(checklist.hiring_process.id),
                'employee_name': checklist.hiring_process.full_name,
                'employee_code': checklist.hiring_process.employee_code,
                'status': checklist.hiring_process.status
            },
            'overall_completion': checklist.completion_percentage,
            'missing_documents': checklist.missing_documents,
            'last_updated': checklist.updated_at,
            'categories': document_categories
        }
    
    def get_missing_documents_report(self, department: str = None) -> Dict:
        """
        Gera relatório de documentos faltantes
        
        Args:
            department: Filtrar por departamento (opcional)
            
        Returns:
            Dict: Relatório de documentos faltantes
        """
        # Filtrar processos
        processes_query = HiringProcess.objects.exclude(status__in=['finalizado', 'cancelado'])
        
        if department:
            processes_query = processes_query.filter(department=department)
        
        processes = processes_query.prefetch_related('document_checklist')
        
        # Estatísticas gerais
        total_processes = processes.count()
        processes_with_missing_docs = 0
        document_missing_count = {}
        processes_details = []
        
        for process in processes:
            checklist = process.document_checklist.first()
            if checklist:
                missing_docs = checklist.missing_documents
                if missing_docs:
                    processes_with_missing_docs += 1
                    
                    # Contar documentos faltantes
                    for doc in missing_docs:
                        document_missing_count[doc] = document_missing_count.get(doc, 0) + 1
                    
                    # Detalhes do processo
                    processes_details.append({
                        'process_id': str(process.id),
                        'employee_name': process.full_name,
                        'employee_code': process.employee_code,
                        'department': process.department,
                        'status': process.status,
                        'completion_percentage': checklist.completion_percentage,
                        'missing_documents': missing_docs,
                        'days_since_creation': (timezone.now().date() - process.created_at.date()).days
                    })
        
        # Documentos mais faltantes (top 10)
        most_missing_documents = dict(
            sorted(document_missing_count.items(), key=lambda x: x[1], reverse=True)[:10]
        )
        
        return {
            'total_processes': total_processes,
            'processes_with_missing_docs': processes_with_missing_docs,
            'completion_rate': int(((total_processes - processes_with_missing_docs) / total_processes) * 100) if total_processes > 0 else 0,
            'most_missing_documents': most_missing_documents,
            'processes_details': sorted(processes_details, key=lambda x: x['completion_percentage'])
        }