#!/usr/bin/env python
"""
Script para testar a funcionalidade de Processos Ativos
"""
import os
import sys
import django
from datetime import date, timedelta

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
django.setup()

from django.contrib.auth.models import User
from admissao.models import HiringProcess, DocumentChecklist, OnboardingTask

def create_test_data():
    """Criar dados de teste para processos ativos"""
    
    # Criar usuário de teste se não existir
    user, created = User.objects.get_or_create(
        username='admin_test',
        defaults={
            'email': 'admin@test.com',
            'first_name': 'Admin',
            'last_name': 'Test',
            'is_staff': True,
            'is_superuser': True
        }
    )
    
    if created:
        user.set_password('admin123')
        user.save()
        print(f"✅ Usuário criado: {user.username}")
    
    # Criar processos de teste
    processos_data = [
        {
            'employee_code': 'EMP001',
            'full_name': 'João Silva Santos',
            'cpf': '123.456.789-01',
            'pis': '123.45678.90-1',
            'birth_date': date(1990, 5, 15),
            'email': 'joao.silva@empresa.com',
            'phone': '(11) 99999-1111',
            'address': {'rua': 'Rua A, 123', 'cidade': 'São Paulo', 'cep': '01234-567'},
            'hire_date': date.today() + timedelta(days=5),
            'base_salary': 5000.00,
            'department': 'Tecnologia',
            'position': 'Desenvolvedor Python',
            'work_schedule': '8h diárias',
            'bank_details': {'banco': '001', 'agencia': '1234', 'conta': '56789-0'},
            'status': 'documentos_pendentes',
            'created_by': user
        },
        {
            'employee_code': 'EMP002',
            'full_name': 'Maria Oliveira Costa',
            'cpf': '987.654.321-02',
            'pis': '987.65432.10-2',
            'birth_date': date(1985, 8, 22),
            'email': 'maria.oliveira@empresa.com',
            'phone': '(11) 99999-2222',
            'address': {'rua': 'Rua B, 456', 'cidade': 'São Paulo', 'cep': '01234-890'},
            'hire_date': date.today() + timedelta(days=2),
            'base_salary': 6500.00,
            'department': 'Recursos Humanos',
            'position': 'Analista de RH',
            'work_schedule': '8h diárias',
            'bank_details': {'banco': '341', 'agencia': '5678', 'conta': '12345-6'},
            'status': 'validacao',
            'created_by': user
        },
        {
            'employee_code': 'EMP003',
            'full_name': 'Carlos Pereira Lima',
            'cpf': '456.789.123-03',
            'pis': '456.78912.30-3',
            'birth_date': date(1992, 12, 10),
            'email': 'carlos.pereira@empresa.com',
            'phone': '(11) 99999-3333',
            'address': {'rua': 'Rua C, 789', 'cidade': 'São Paulo', 'cep': '01234-123'},
            'hire_date': date.today() - timedelta(days=1),  # Atrasado
            'base_salary': 4500.00,
            'department': 'Vendas',
            'position': 'Consultor de Vendas',
            'work_schedule': '8h diárias',
            'bank_details': {'banco': '237', 'agencia': '9012', 'conta': '34567-8'},
            'status': 'iniciado',
            'created_by': user
        }
    ]
    
    for processo_data in processos_data:
        processo, created = HiringProcess.objects.get_or_create(
            employee_code=processo_data['employee_code'],
            defaults=processo_data
        )
        
        if created:
            print(f"✅ Processo criado: {processo.full_name}")
            
            # Criar checklist de documentos
            checklist = DocumentChecklist.objects.create(
                hiring_process=processo,
                rg_copy=True,
                cpf_copy=True,
                birth_certificate=False,
                proof_of_address=True,
                photo_3x4=False,
                work_card=True,
                pis_card=False,
                voter_registration=True,
                military_certificate=False,
                bank_account_proof=True,
                medical_exam=False,
                education_certificate=True
            )
            print(f"  📋 Checklist criado com {checklist.completion_percentage}% de conclusão")
            
            # Criar tarefas de onboarding
            tarefas = [
                {
                    'title': 'Configurar email corporativo',
                    'description': 'Criar conta de email e configurar acesso',
                    'task_type': 'sistema',
                    'due_date': processo.hire_date + timedelta(days=1),
                    'status': 'pendente'
                },
                {
                    'title': 'Treinamento de segurança',
                    'description': 'Apresentar políticas de segurança da empresa',
                    'task_type': 'treinamento',
                    'due_date': processo.hire_date + timedelta(days=3),
                    'status': 'pendente'
                },
                {
                    'title': 'Entrega de equipamentos',
                    'description': 'Notebook, mouse, teclado e acessórios',
                    'task_type': 'equipamento',
                    'due_date': processo.hire_date,
                    'status': 'concluida' if processo.status != 'iniciado' else 'pendente'
                }
            ]
            
            for tarefa_data in tarefas:
                tarefa = OnboardingTask.objects.create(
                    hiring_process=processo,
                    assigned_to=user,
                    **tarefa_data
                )
                print(f"  📝 Tarefa criada: {tarefa.title}")
        else:
            print(f"⚠️  Processo já existe: {processo.full_name}")

def test_view():
    """Testar se a view funciona corretamente"""
    from django.test import Client
    from django.contrib.auth import authenticate
    
    client = Client()
    
    # Fazer login
    user = User.objects.get(username='admin_test')
    client.force_login(user)
    
    # Testar a view de processos ativos
    response = client.get('/admissao/processos-ativos/')
    
    if response.status_code == 200:
        print("✅ View de processos ativos funcionando corretamente")
        print(f"   Status: {response.status_code}")
        
        # Verificar se o template foi renderizado
        if 'processos' in response.context:
            processos = response.context['processos']
            print(f"   Processos encontrados: {len(processos)}")
            
            for processo in processos:
                print(f"   - {processo['nome']} ({processo['status']})")
        
        if 'stats' in response.context:
            stats = response.context['stats']
            print(f"   Estatísticas: {stats}")
            
    else:
        print(f"❌ Erro na view: Status {response.status_code}")
        print(f"   Conteúdo: {response.content.decode()[:500]}...")

if __name__ == '__main__':
    print("🚀 Testando funcionalidade de Processos Ativos...")
    print()
    
    try:
        print("1. Criando dados de teste...")
        create_test_data()
        print()
        
        print("2. Testando view...")
        test_view()
        print()
        
        print("✅ Teste concluído com sucesso!")
        print()
        print("🌐 Acesse: http://127.0.0.1:8000/admissao/processos-ativos/")
        print("👤 Login: admin_test / admin123")
        
    except Exception as e:
        print(f"❌ Erro durante o teste: {str(e)}")
        import traceback
        traceback.print_exc()