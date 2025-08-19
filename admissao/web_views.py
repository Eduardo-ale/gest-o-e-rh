"""
Views web para o módulo de admissão
"""
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse


@login_required
def admissao_dashboard(request):
    """Dashboard simples do módulo de admissão"""
    context = {
        'stats': {
            'processos_ativos': 0,
            'documentos_pendentes': 0,
            'em_validacao': 0,
            'finalizados': 0
        }
    }
    
    return render(request, 'admissao/dashboard.html', context)


@login_required
def processos_list(request):
    """Lista de processos de contratação"""
    from .models import HiringProcess
    from django.db.models import Q
    from django.core.paginator import Paginator
    
    # Buscar todos os processos
    processos_queryset = HiringProcess.objects.all()
    
    # Aplicar filtros se fornecidos
    status_filter = request.GET.get('status')
    department_filter = request.GET.get('department')
    search_filter = request.GET.get('search')
    
    if status_filter:
        processos_queryset = processos_queryset.filter(status=status_filter)
    
    if department_filter:
        processos_queryset = processos_queryset.filter(department__icontains=department_filter)
    
    if search_filter:
        processos_queryset = processos_queryset.filter(
            Q(full_name__icontains=search_filter) |
            Q(employee_code__icontains=search_filter) |
            Q(cpf__icontains=search_filter)
        )
    
    # Paginação
    paginator = Paginator(processos_queryset, 12)  # 12 processos por página
    page_number = request.GET.get('page')
    processos_page = paginator.get_page(page_number)
    
    # Preparar dados dos processos para o template
    processos_data = []
    for processo in processos_page:
        # Mapear status para cores
        status_colors = {
            'iniciado': 'secondary',
            'documentos_pendentes': 'warning',
            'validacao': 'info',
            'contrato_gerado': 'primary',
            'assinado': 'success',
            'finalizado': 'success',
            'cancelado': 'danger'
        }
        
        # Mapear status para nomes amigáveis
        status_names = {
            'iniciado': 'Iniciado',
            'documentos_pendentes': 'Documentos Pendentes',
            'validacao': 'Em Validação',
            'contrato_gerado': 'Contrato Gerado',
            'assinado': 'Assinado',
            'finalizado': 'Finalizado',
            'cancelado': 'Cancelado'
        }
        
        # Calcular progresso baseado no status
        progress_map = {
            'iniciado': 10,
            'documentos_pendentes': 30,
            'validacao': 60,
            'contrato_gerado': 80,
            'assinado': 95,
            'finalizado': 100,
            'cancelado': 0
        }
        
        progresso = progress_map.get(processo.status, 0)
        
        # Cor do progresso baseada na porcentagem
        if progresso >= 80:
            cor_progresso = 'success'
        elif progresso >= 50:
            cor_progresso = 'info'
        elif progresso >= 30:
            cor_progresso = 'warning'
        else:
            cor_progresso = 'danger'
        
        processos_data.append({
            'id': processo.id,
            'nome': processo.full_name,
            'codigo': processo.employee_code,
            'cargo': processo.position,
            'departamento': processo.department,
            'data_admissao': processo.hire_date.strftime('%d/%m/%Y'),
            'status': status_names.get(processo.status, processo.status),
            'status_key': processo.status,
            'cor_status': status_colors.get(processo.status, 'secondary'),
            'progresso': progresso,
            'cor_progresso': cor_progresso,
            'created_at': processo.created_at,
            'cpf': processo.cpf,
            'email': processo.email,
            'phone': processo.phone
        })
    
    # Estatísticas gerais
    all_processes = HiringProcess.objects.all()
    stats = {
        'iniciados': all_processes.filter(status='iniciado').count(),
        'documentos_pendentes': all_processes.filter(status='documentos_pendentes').count(),
        'em_validacao': all_processes.filter(status='validacao').count(),
        'finalizados': all_processes.filter(status='finalizado').count(),
        'total': all_processes.count()
    }
    
    # Departamentos únicos para o filtro
    departamentos = list(all_processes.values_list('department', flat=True).distinct())
    
    context = {
        'processos': processos_data,
        'processos_page': processos_page,
        'stats': stats,
        'departamentos': departamentos,
        'current_filters': {
            'status': status_filter,
            'department': department_filter,
            'search': search_filter
        },
        'status_choices': HiringProcess.STATUS_CHOICES
    }
    
    return render(request, 'admissao/processos_list.html', context)


@login_required
def checklist_documentos(request):
    """Checklist de documentos para admissão"""
    # Dados de exemplo para demonstração
    checklists_exemplo = [
        {
            'funcionario': 'João Silva Santos',
            'codigo': 'ADM-2024-001',
            'cargo': 'Desenvolvedor Full Stack',
            'departamento': 'Tecnologia da Informação',
            'data_admissao': '15/01/2024',
            'progresso': 85,
            'status': 'Em Andamento',
            'cor_status': 'warning',
            'documentos': [
                {'nome': 'RG', 'obrigatório': True, 'status': 'completo', 'data_envio': '10/01/2024'},
                {'nome': 'CPF', 'obrigatório': True, 'status': 'completo', 'data_envio': '10/01/2024'},
                {'nome': 'Comprovante de Residência', 'obrigatório': True, 'status': 'completo', 'data_envio': '11/01/2024'},
                {'nome': 'Carteira de Trabalho', 'obrigatório': True, 'status': 'completo', 'data_envio': '12/01/2024'},
                {'nome': 'Título de Eleitor', 'obrigatório': True, 'status': 'pendente', 'data_envio': None},
                {'nome': 'Certificado de Reservista', 'obrigatório': True, 'status': 'completo', 'data_envio': '13/01/2024'},
                {'nome': 'Diploma/Certificado', 'obrigatório': False, 'status': 'pendente', 'data_envio': None},
                {'nome': 'Foto 3x4', 'obrigatório': True, 'status': 'completo', 'data_envio': '14/01/2024'},
            ]
        },
        {
            'funcionario': 'Maria Oliveira Costa',
            'codigo': 'ADM-2024-002',
            'cargo': 'Analista de RH',
            'departamento': 'Recursos Humanos',
            'data_admissao': '20/01/2024',
            'progresso': 60,
            'status': 'Pendente',
            'cor_status': 'danger',
            'documentos': [
                {'nome': 'RG', 'obrigatório': True, 'status': 'completo', 'data_envio': '15/01/2024'},
                {'nome': 'CPF', 'obrigatório': True, 'status': 'completo', 'data_envio': '15/01/2024'},
                {'nome': 'Comprovante de Residência', 'obrigatório': True, 'status': 'pendente', 'data_envio': None},
                {'nome': 'Carteira de Trabalho', 'obrigatório': True, 'status': 'pendente', 'data_envio': None},
                {'nome': 'Título de Eleitor', 'obrigatório': True, 'status': 'pendente', 'data_envio': None},
                {'nome': 'Certificado de Reservista', 'obrigatório': False, 'status': 'não_aplicavel', 'data_envio': None},
                {'nome': 'Diploma/Certificado', 'obrigatório': True, 'status': 'completo', 'data_envio': '16/01/2024'},
                {'nome': 'Foto 3x4', 'obrigatório': True, 'status': 'completo', 'data_envio': '17/01/2024'},
            ]
        },
        {
            'funcionario': 'Carlos Eduardo Lima',
            'codigo': 'ADM-2024-003',
            'cargo': 'Gerente de Vendas',
            'departamento': 'Vendas',
            'data_admissao': '25/01/2024',
            'progresso': 100,
            'status': 'Completo',
            'cor_status': 'success',
            'documentos': [
                {'nome': 'RG', 'obrigatório': True, 'status': 'completo', 'data_envio': '20/01/2024'},
                {'nome': 'CPF', 'obrigatório': True, 'status': 'completo', 'data_envio': '20/01/2024'},
                {'nome': 'Comprovante de Residência', 'obrigatório': True, 'status': 'completo', 'data_envio': '21/01/2024'},
                {'nome': 'Carteira de Trabalho', 'obrigatório': True, 'status': 'completo', 'data_envio': '21/01/2024'},
                {'nome': 'Título de Eleitor', 'obrigatório': True, 'status': 'completo', 'data_envio': '22/01/2024'},
                {'nome': 'Certificado de Reservista', 'obrigatório': True, 'status': 'completo', 'data_envio': '22/01/2024'},
                {'nome': 'Diploma/Certificado', 'obrigatório': True, 'status': 'completo', 'data_envio': '23/01/2024'},
                {'nome': 'Foto 3x4', 'obrigatório': True, 'status': 'completo', 'data_envio': '23/01/2024'},
            ]
        }
    ]
    
    # Aplicar filtros se fornecidos
    status_filter = request.GET.get('status')
    search_filter = request.GET.get('search')
    
    checklists_filtrados = checklists_exemplo
    
    if status_filter:
        checklists_filtrados = [c for c in checklists_filtrados if status_filter.lower() in c['status'].lower()]
    
    if search_filter:
        checklists_filtrados = [c for c in checklists_filtrados 
                              if search_filter.lower() in c['funcionario'].lower() or 
                                 search_filter.lower() in c['codigo'].lower()]
    
    # Estatísticas
    stats = {
        'total_checklists': len(checklists_exemplo),
        'completos': len([c for c in checklists_exemplo if c['status'] == 'Completo']),
        'em_andamento': len([c for c in checklists_exemplo if c['status'] == 'Em Andamento']),
        'pendentes': len([c for c in checklists_exemplo if c['status'] == 'Pendente'])
    }
    
    context = {
        'checklists': checklists_filtrados,
        'stats': stats,
        'current_filters': {
            'status': status_filter,
            'search': search_filter
        }
    }
    
    return render(request, 'admissao/checklist.html', context)


@login_required
def processo_detail(request, processo_id):
    """Detalhes de um processo específico"""
    from .models import HiringProcess, DocumentChecklist, OnboardingTask
    
    processo = get_object_or_404(HiringProcess, id=processo_id)
    
    # Buscar ou criar checklist de documentos
    checklist, created = DocumentChecklist.objects.get_or_create(hiring_process=processo)
    
    # Buscar tarefas de onboarding
    tasks = OnboardingTask.objects.filter(hiring_process=processo).order_by('priority', 'due_date')
    
    # Mapear status para cores e nomes amigáveis
    status_colors = {
        'iniciado': 'secondary',
        'documentos_pendentes': 'warning',
        'validacao': 'info',
        'contrato_gerado': 'primary',
        'assinado': 'success',
        'finalizado': 'success',
        'cancelado': 'danger'
    }
    
    status_names = {
        'iniciado': 'Iniciado',
        'documentos_pendentes': 'Documentos Pendentes',
        'validacao': 'Em Validação',
        'contrato_gerado': 'Contrato Gerado',
        'assinado': 'Assinado',
        'finalizado': 'Finalizado',
        'cancelado': 'Cancelado'
    }
    
    # Calcular progresso geral
    progress_map = {
        'iniciado': 10,
        'documentos_pendentes': 30,
        'validacao': 60,
        'contrato_gerado': 80,
        'assinado': 95,
        'finalizado': 100,
        'cancelado': 0
    }
    
    progresso_geral = progress_map.get(processo.status, 0)
    
    # Preparar dados dos documentos
    documentos_info = [
        {'field': 'rg_copy', 'nome': 'Cópia do RG', 'obrigatorio': True, 'status': checklist.rg_copy},
        {'field': 'cpf_copy', 'nome': 'Cópia do CPF', 'obrigatorio': True, 'status': checklist.cpf_copy},
        {'field': 'birth_certificate', 'nome': 'Certidão de Nascimento', 'obrigatorio': True, 'status': checklist.birth_certificate},
        {'field': 'proof_of_address', 'nome': 'Comprovante de Residência', 'obrigatorio': True, 'status': checklist.proof_of_address},
        {'field': 'photo_3x4', 'nome': 'Foto 3x4', 'obrigatorio': True, 'status': checklist.photo_3x4},
        {'field': 'work_card', 'nome': 'Carteira de Trabalho', 'obrigatorio': True, 'status': checklist.work_card},
        {'field': 'pis_card', 'nome': 'Cartão PIS', 'obrigatorio': True, 'status': checklist.pis_card},
        {'field': 'voter_registration', 'nome': 'Título de Eleitor', 'obrigatorio': True, 'status': checklist.voter_registration},
        {'field': 'military_certificate', 'nome': 'Certificado Militar', 'obrigatorio': False, 'status': checklist.military_certificate},
        {'field': 'bank_account_proof', 'nome': 'Comprovante de Conta Bancária', 'obrigatorio': True, 'status': checklist.bank_account_proof},
        {'field': 'medical_exam', 'nome': 'Exame Médico Admissional', 'obrigatorio': True, 'status': checklist.medical_exam},
        {'field': 'education_certificate', 'nome': 'Certificado de Escolaridade', 'obrigatorio': True, 'status': checklist.education_certificate},
    ]
    
    context = {
        'processo': processo,
        'checklist': checklist,
        'documentos': documentos_info,
        'tasks': tasks,
        'status_color': status_colors.get(processo.status, 'secondary'),
        'status_name': status_names.get(processo.status, processo.status),
        'progresso_geral': progresso_geral,
        'progresso_documentos': checklist.completion_percentage,
        'documentos_faltantes': checklist.missing_documents,
    }
    
    return render(request, 'admissao/processo_detail.html', context)


@login_required
def update_documento_status(request, processo_id):
    """Atualiza o status de um documento via AJAX"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Método não permitido'}, status=405)
    
    from .models import HiringProcess, DocumentChecklist
    import json
    
    try:
        processo = get_object_or_404(HiringProcess, id=processo_id)
        checklist, created = DocumentChecklist.objects.get_or_create(hiring_process=processo)
        
        data = json.loads(request.body)
        field_name = data.get('field')
        new_status = data.get('status', False)
        
        # Verificar se o campo existe
        if hasattr(checklist, field_name):
            setattr(checklist, field_name, new_status)
            checklist.save()
            
            return JsonResponse({
                'success': True,
                'completion_percentage': checklist.completion_percentage,
                'missing_documents': checklist.missing_documents
            })
        else:
            return JsonResponse({'error': 'Campo inválido'}, status=400)
            
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def update_processo_status(request, processo_id):
    """Atualiza o status de um processo"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Método não permitido'}, status=405)
    
    from .models import HiringProcess
    import json
    
    try:
        processo = get_object_or_404(HiringProcess, id=processo_id)
        
        data = json.loads(request.body)
        new_status = data.get('status')
        
        # Verificar se o status é válido
        valid_statuses = [choice[0] for choice in HiringProcess.STATUS_CHOICES]
        if new_status not in valid_statuses:
            return JsonResponse({'error': 'Status inválido'}, status=400)
        
        processo.status = new_status
        processo.save()
        
        messages.success(request, f'Status do processo atualizado para {new_status}')
        
        return JsonResponse({
            'success': True,
            'new_status': new_status
        })
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def processos_ativos(request):
    """Lista detalhada de processos ativos de admissão"""
    from .models import HiringProcess, DocumentChecklist, OnboardingTask
    from django.db.models import Q, Count, Prefetch
    from django.core.paginator import Paginator
    from django.utils import timezone
    from datetime import datetime, timedelta
    
    # Buscar processos ativos (não finalizados nem cancelados)
    processos_ativos = HiringProcess.objects.filter(
        ~Q(status__in=['finalizado', 'cancelado'])
    ).select_related().prefetch_related(
        Prefetch('document_checklist', queryset=DocumentChecklist.objects.all()),
        Prefetch('onboarding_tasks', queryset=OnboardingTask.objects.all())
    ).order_by('-created_at')
    
    # Aplicar filtros
    status_filter = request.GET.get('status')
    department_filter = request.GET.get('department')
    search_filter = request.GET.get('search')
    priority_filter = request.GET.get('priority')
    
    if status_filter:
        processos_ativos = processos_ativos.filter(status=status_filter)
    
    if department_filter:
        processos_ativos = processos_ativos.filter(department__icontains=department_filter)
    
    if search_filter:
        processos_ativos = processos_ativos.filter(
            Q(full_name__icontains=search_filter) |
            Q(employee_code__icontains=search_filter) |
            Q(cpf__icontains=search_filter) |
            Q(position__icontains=search_filter)
        )
    
    # Filtro por prioridade (baseado na data de admissão)
    if priority_filter == 'urgente':
        # Processos com admissão em até 7 dias
        urgente_date = timezone.now().date() + timedelta(days=7)
        processos_ativos = processos_ativos.filter(hire_date__lte=urgente_date)
    elif priority_filter == 'atrasado':
        # Processos com admissão já passou
        processos_ativos = processos_ativos.filter(hire_date__lt=timezone.now().date())
    
    # Paginação
    paginator = Paginator(processos_ativos, 10)  # 10 processos por página
    page_number = request.GET.get('page')
    processos_page = paginator.get_page(page_number)
    
    # Preparar dados detalhados dos processos
    processos_data = []
    for processo in processos_page:
        # Calcular estatísticas do processo
        checklist = processo.document_checklist.first()
        if checklist:
            # Contar documentos baseado nos campos booleanos
            total_docs = 12  # Total de campos de documentos no checklist
            docs_completos = sum([
                checklist.rg_copy, checklist.cpf_copy, checklist.birth_certificate, 
                checklist.proof_of_address, checklist.photo_3x4, checklist.work_card, 
                checklist.pis_card, checklist.voter_registration, checklist.military_certificate, 
                checklist.bank_account_proof, checklist.medical_exam, checklist.education_certificate
            ])
            docs_pendentes = total_docs - docs_completos
        else:
            total_docs = 0
            docs_completos = 0
            docs_pendentes = 0
        
        total_tasks = processo.onboarding_tasks.count()
        tasks_completas = processo.onboarding_tasks.filter(status='concluida').count()
        tasks_pendentes = total_tasks - tasks_completas
        
        # Calcular progresso geral
        if total_docs > 0 or total_tasks > 0:
            progresso_docs = (docs_completos / total_docs * 100) if total_docs > 0 else 100
            progresso_tasks = (tasks_completas / total_tasks * 100) if total_tasks > 0 else 100
            progresso_geral = (progresso_docs + progresso_tasks) / 2
        else:
            progresso_geral = 0
        
        # Determinar prioridade
        dias_para_admissao = (processo.hire_date - timezone.now().date()).days
        dias_para_admissao_abs = abs(dias_para_admissao)
        if dias_para_admissao < 0:
            prioridade = 'atrasado'
            prioridade_label = 'Atrasado'
            prioridade_color = 'danger'
        elif dias_para_admissao <= 3:
            prioridade = 'urgente'
            prioridade_label = 'Urgente'
            prioridade_color = 'warning'
        elif dias_para_admissao <= 7:
            prioridade = 'alta'
            prioridade_label = 'Alta'
            prioridade_color = 'info'
        else:
            prioridade = 'normal'
            prioridade_label = 'Normal'
            prioridade_color = 'secondary'
        
        # Status amigável
        status_names = {
            'iniciado': 'Iniciado',
            'documentos_pendentes': 'Documentos Pendentes',
            'validacao': 'Em Validação',
            'contrato_gerado': 'Contrato Gerado',
            'assinado': 'Assinado'
        }
        
        # Próximas ações
        proximas_acoes = []
        if docs_pendentes > 0:
            proximas_acoes.append(f'Coletar {docs_pendentes} documento(s)')
        if tasks_pendentes > 0:
            proximas_acoes.append(f'Completar {tasks_pendentes} tarefa(s)')
        if processo.status == 'validacao':
            proximas_acoes.append('Validar documentos')
        if not proximas_acoes:
            proximas_acoes.append('Aguardando próxima etapa')
        
        processos_data.append({
            'id': processo.id,
            'nome': processo.full_name,
            'codigo': processo.employee_code,
            'cargo': processo.position,
            'departamento': processo.department,
            'data_admissao': processo.hire_date,
            'dias_para_admissao': dias_para_admissao,
            'dias_para_admissao_abs': dias_para_admissao_abs,
            'status': status_names.get(processo.status, processo.status),
            'status_key': processo.status,
            'progresso_geral': round(progresso_geral, 1),
            'total_docs': total_docs,
            'docs_completos': docs_completos,
            'docs_pendentes': docs_pendentes,
            'total_tasks': total_tasks,
            'tasks_completas': tasks_completas,
            'tasks_pendentes': tasks_pendentes,
            'prioridade': prioridade,
            'prioridade_label': prioridade_label,
            'prioridade_color': prioridade_color,
            'proximas_acoes': proximas_acoes,
            'created_at': processo.created_at,
            'cpf': processo.cpf,
            'email': processo.email,
            'phone': processo.phone,
            'salary': processo.base_salary
        })
    
    # Estatísticas gerais dos processos ativos
    all_active = HiringProcess.objects.filter(~Q(status__in=['finalizado', 'cancelado']))
    stats = {
        'total_ativos': all_active.count(),
        'iniciados': all_active.filter(status='iniciado').count(),
        'documentos_pendentes': all_active.filter(status='documentos_pendentes').count(),
        'em_validacao': all_active.filter(status='validacao').count(),
        'contratos_gerados': all_active.filter(status='contrato_gerado').count(),
        'assinados': all_active.filter(status='assinado').count(),
        'urgentes': all_active.filter(hire_date__lte=timezone.now().date() + timedelta(days=7)).count(),
        'atrasados': all_active.filter(hire_date__lt=timezone.now().date()).count()
    }
    
    # Departamentos únicos para filtro
    departamentos = list(all_active.values_list('department', flat=True).distinct())
    
    # Status ativos para filtro
    status_ativos = [
        ('iniciado', 'Iniciado'),
        ('documentos_pendentes', 'Documentos Pendentes'),
        ('validacao', 'Em Validação'),
        ('contrato_gerado', 'Contrato Gerado'),
        ('assinado', 'Assinado')
    ]
    
    context = {
        'processos': processos_data,
        'processos_page': processos_page,
        'stats': stats,
        'departamentos': departamentos,
        'status_choices': status_ativos,
        'current_filters': {
            'status': status_filter,
            'department': department_filter,
            'search': search_filter,
            'priority': priority_filter
        },
        'priority_choices': [
            ('urgente', 'Urgente (até 7 dias)'),
            ('atrasado', 'Atrasado'),
            ('alta', 'Alta prioridade'),
            ('normal', 'Normal')
        ]
    }
    
    return render(request, 'admissao/processos_ativos.html', context)