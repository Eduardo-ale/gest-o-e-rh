#!/usr/bin/env python3
"""
Teste completo da funcionalidade de visualização de holerites
"""

import os
import sys
import django
import requests
from datetime import datetime

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
django.setup()

from folha_pagamento.models import PayrollCalculation, PayrollPeriod
from authentication.models import Employee

def test_payslip_functionality():
    """Testa a funcionalidade completa de visualização de holerites"""
    print("🔄 Testando funcionalidade completa de visualização de holerites...")
    
    try:
        # 1. Verificar se existem cálculos aprovados/pagos
        approved_calculations = PayrollCalculation.objects.filter(
            status__in=['aprovado', 'pago']
        ).select_related('employee', 'period')
        
        print(f"✅ Encontrados {approved_calculations.count()} cálculos aprovados/pagos")
        
        if approved_calculations.count() == 0:
            print("⚠️  Nenhum cálculo aprovado encontrado. Criando dados de teste...")
            create_test_data()
            approved_calculations = PayrollCalculation.objects.filter(
                status__in=['aprovado', 'pago']
            ).select_related('employee', 'period')
        
        # 2. Testar a página de listagem de holerites
        print("\n🌐 Testando página de holerites...")
        try:
            response = requests.get('http://127.0.0.1:8000/folha/holerites/', timeout=10)
            if response.status_code == 200:
                print("✅ Página de holerites carregada com sucesso")
                
                # Verificar se contém elementos essenciais
                content = response.text
                if 'Visualizar Holerite' in content:
                    print("✅ Botão 'Visualizar Holerite' encontrado na página")
                else:
                    print("❌ Botão 'Visualizar Holerite' não encontrado")
                
                if 'viewPayslip(' in content:
                    print("✅ Função JavaScript viewPayslip encontrada")
                else:
                    print("❌ Função JavaScript viewPayslip não encontrada")
                    
            else:
                print(f"❌ Erro ao carregar página: Status {response.status_code}")
                
        except requests.exceptions.RequestException as e:
            print(f"❌ Erro de conexão: {e}")
            print("💡 Certifique-se de que o servidor está rodando em http://127.0.0.1:8000")
        
        # 3. Testar API de visualização de holerite
        if approved_calculations.exists():
            test_calculation = approved_calculations.first()
            print(f"\n🔍 Testando API de visualização para cálculo ID: {test_calculation.id}")
            
            try:
                headers = {
                    'X-Requested-With': 'XMLHttpRequest',
                    'Content-Type': 'application/json'
                }
                
                response = requests.get(
                    f'http://127.0.0.1:8000/folha/holerites/{test_calculation.id}/',
                    headers=headers,
                    timeout=10
                )
                
                if response.status_code == 200:
                    print("✅ API de visualização funcionando")
                    
                    data = response.json()
                    required_fields = ['id', 'employee', 'period', 'values', 'status', 'dates']
                    
                    for field in required_fields:
                        if field in data:
                            print(f"✅ Campo '{field}' presente na resposta")
                        else:
                            print(f"❌ Campo '{field}' ausente na resposta")
                    
                    # Verificar dados do funcionário
                    if 'employee' in data:
                        employee_fields = ['name', 'code', 'department', 'position']
                        for field in employee_fields:
                            if field in data['employee']:
                                print(f"✅ Campo employee.{field} presente")
                            else:
                                print(f"❌ Campo employee.{field} ausente")
                    
                    # Verificar valores financeiros
                    if 'values' in data:
                        value_fields = ['base_salary', 'gross_amount', 'net_amount', 'total_deductions']
                        for field in value_fields:
                            if field in data['values']:
                                print(f"✅ Campo values.{field} presente")
                            else:
                                print(f"❌ Campo values.{field} ausente")
                
                elif response.status_code == 400:
                    error_data = response.json()
                    print(f"⚠️  Erro 400: {error_data.get('error', 'Erro desconhecido')}")
                    
                else:
                    print(f"❌ Erro na API: Status {response.status_code}")
                    
            except requests.exceptions.RequestException as e:
                print(f"❌ Erro de conexão na API: {e}")
            except ValueError as e:
                print(f"❌ Erro ao decodificar JSON: {e}")
        
        # 4. Verificar estrutura do banco de dados
        print(f"\n📊 Verificando estrutura do banco de dados...")
        
        # Verificar campos necessários no modelo PayrollCalculation
        calculation_fields = [
            'employee', 'period', 'base_salary', 'gross_amount', 'net_amount',
            'total_deductions', 'inss_amount', 'irrf_amount', 'fgts_amount',
            'worked_hours', 'overtime_hours', 'status'
        ]
        
        if approved_calculations.exists():
            calc = approved_calculations.first()
            for field in calculation_fields:
                if hasattr(calc, field):
                    value = getattr(calc, field)
                    print(f"✅ Campo {field}: {value}")
                else:
                    print(f"❌ Campo {field} não encontrado no modelo")
        
        print(f"\n🎯 Resumo do teste:")
        print(f"   • Cálculos aprovados/pagos: {approved_calculations.count()}")
        print(f"   • Funcionários com holerites: {Employee.objects.filter(payroll_calculations__status__in=['aprovado', 'pago']).distinct().count()}")
        print(f"   • Períodos com holerites: {PayrollPeriod.objects.filter(calculations__status__in=['aprovado', 'pago']).distinct().count()}")
        
        print(f"\n✅ Teste concluído! Para testar manualmente:")
        print(f"   1. Acesse: http://127.0.0.1:8000/folha/holerites/")
        print(f"   2. Clique no ícone de olho (👁️) na coluna 'Ações'")
        print(f"   3. O modal deve abrir com os dados do holerite")
        
    except Exception as e:
        print(f"❌ Erro durante o teste: {e}")
        import traceback
        traceback.print_exc()

def create_test_data():
    """Cria dados de teste se necessário"""
    from decimal import Decimal
    from django.utils import timezone
    from django.contrib.auth import get_user_model
    
    User = get_user_model()
    
    # Criar usuário admin se não existir
    admin_user, created = User.objects.get_or_create(
        username='admin',
        defaults={
            'email': 'admin@empresa.com',
            'is_staff': True,
            'is_superuser': True
        }
    )
    if created:
        admin_user.set_password('admin123')
        admin_user.save()
    
    # Criar funcionário de teste se não existir
    employee, created = Employee.objects.get_or_create(
        employee_code='EMP001',
        defaults={
            'full_name': 'João Silva',
            'email': 'joao.silva@empresa.com',
            'department': 'Tecnologia',
            'position': 'Desenvolvedor',
            'hire_date': timezone.now().date(),
            'base_salary': Decimal('5000.00'),
            'user': admin_user
        }
    )
    
    # Criar período de teste se não existir
    period, created = PayrollPeriod.objects.get_or_create(
        reference_month=datetime.now().month,
        reference_year=datetime.now().year,
        defaults={
            'name': f'Folha {datetime.now().strftime("%m/%Y")}',
            'start_date': timezone.now().date().replace(day=1),
            'end_date': timezone.now().date(),
            'payment_date': timezone.now().date(),
            'status': 'fechado',
            'created_by': admin_user
        }
    )
    
    # Criar cálculo de teste se não existir
    calculation, created = PayrollCalculation.objects.get_or_create(
        employee=employee,
        period=period,
        defaults={
            'base_salary': Decimal('5000.00'),
            'worked_hours': Decimal('160.00'),
            'overtime_hours': Decimal('10.00'),
            'gross_amount': Decimal('5500.00'),
            'total_earnings': Decimal('5500.00'),
            'inss_amount': Decimal('550.00'),
            'irrf_amount': Decimal('200.00'),
            'fgts_amount': Decimal('440.00'),
            'total_deductions': Decimal('750.00'),
            'net_amount': Decimal('4750.00'),
            'status': 'aprovado',
            'calculated_by': admin_user,
            'calculated_at': timezone.now()
        }
    )
    
    if created:
        print("✅ Dados de teste criados com sucesso")
    else:
        print("✅ Dados de teste já existem")

if __name__ == '__main__':
    test_payslip_functionality()