#!/usr/bin/env python3
"""
Teste simples para verificar se a funcionalidade de períodos aquisitivos está funcionando
"""
import os
import sys
import django

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
django.setup()

from authentication.models import Employee
from gestao_ferias.models import VacationPeriod
from datetime import date, timedelta

def test_periods_simple():
    """Teste básico da funcionalidade de períodos aquisitivos"""
    print("🧪 Testando funcionalidade de Períodos Aquisitivos (Simples)...")
    
    try:
        # Teste 1: Verificar se o modelo VacationPeriod existe e funciona
        print("\n📋 Teste 1: Verificando modelo VacationPeriod...")
        
        # Criar funcionário de teste
        employee = Employee.objects.create(
            employee_code='EMP999',
            full_name='Funcionário Teste Períodos',
            cpf='123.456.789-01',
            pis='123.45678.90-1',
            birth_date=date(1990, 1, 1),
            gender='M',
            marital_status='solteiro',
            department='T.I',
            position='Desenvolvedor',
            email='funcionario@teste.com',
            phone='11999999999',
            address={},
            hire_date=date(2020, 1, 1),
            status='ativo',
            base_salary=5000.00,
            bank_details={},
            emergency_contact={}
        )
        
        print("✅ Funcionário criado com sucesso")
        
        # Criar período aquisitivo
        ref_date = date(2024, 1, 1)
        period = VacationPeriod.objects.create(
            employee=employee,
            reference_date=ref_date,
            start_date=ref_date,
            end_date=date(2024, 12, 31),
            expiry_date=date(2025, 12, 31),
            days_earned=30,
            days_used=0,
            days_remaining=30,
            status='ativo'
        )
        
        print("✅ Período aquisitivo criado com sucesso")
        print(f"   - ID: {period.id}")
        print(f"   - Funcionário: {period.employee.full_name}")
        print(f"   - Dias adquiridos: {period.days_earned}")
        print(f"   - Status: {period.get_status_display()}")
        
        # Teste 2: Verificar propriedades do modelo
        print("\n📋 Teste 2: Verificando propriedades do modelo...")
        
        print(f"✅ is_expired: {period.is_expired}")
        print(f"✅ can_request_vacation: {period.can_request_vacation}")
        print(f"✅ days_remaining: {period.days_remaining}")
        
        # Teste 3: Verificar se as views existem
        print("\n📋 Teste 3: Verificando se as views existem...")
        
        from gestao_ferias import web_views
        
        # Verificar se as funções existem
        functions_to_check = [
            'vacation_periods',
            'vacation_period_detail', 
            'create_vacation_period',
            'edit_vacation_period'
        ]
        
        for func_name in functions_to_check:
            if hasattr(web_views, func_name):
                print(f"✅ View {func_name} existe")
            else:
                print(f"❌ View {func_name} não existe")
                return False
        
        # Teste 4: Verificar URLs
        print("\n📋 Teste 4: Verificando URLs...")
        
        from django.urls import reverse
        
        urls_to_check = [
            ('gestao_ferias:periods', []),
            ('gestao_ferias:period_detail', [str(period.id)]),
            ('gestao_ferias:create_period', []),
            ('gestao_ferias:edit_period', [str(period.id)])
        ]
        
        for url_name, args in urls_to_check:
            try:
                url = reverse(url_name, args=args)
                print(f"✅ URL {url_name} existe: {url}")
            except Exception as e:
                print(f"❌ URL {url_name} não existe: {str(e)}")
                return False
        
        # Teste 5: Verificar template
        print("\n📋 Teste 5: Verificando template...")
        
        import os
        template_path = 'templates/gestao_ferias/periods.html'
        if os.path.exists(template_path):
            print("✅ Template periods.html existe")
            
            # Verificar se não contém mais "Funcionalidade em desenvolvimento"
            with open(template_path, 'r', encoding='utf-8') as f:
                content = f.read()
                if "Funcionalidade em desenvolvimento" in content:
                    print("❌ Template ainda contém 'Funcionalidade em desenvolvimento'")
                    return False
                else:
                    print("✅ Template não contém mais 'Funcionalidade em desenvolvimento'")
        else:
            print("❌ Template periods.html não existe")
            return False
        
        print("\n🎉 Todos os testes passaram! A funcionalidade está implementada corretamente.")
        return True
        
    except Exception as e:
        print(f"❌ Erro durante os testes: {str(e)}")
        import traceback
        traceback.print_exc()
        return False
    
    finally:
        # Limpeza
        try:
            VacationPeriod.objects.filter(employee__employee_code='EMP999').delete()
            Employee.objects.filter(employee_code='EMP999').delete()
            print("\n🧹 Limpeza realizada")
        except:
            pass

if __name__ == '__main__':
    success = test_periods_simple()
    sys.exit(0 if success else 1)