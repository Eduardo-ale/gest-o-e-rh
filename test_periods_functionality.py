#!/usr/bin/env python3
"""
Teste para verificar se a funcionalidade de períodos aquisitivos está funcionando
"""
import os
import sys
import django
from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
import json

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
django.setup()

from authentication.models import Employee
from gestao_ferias.models import VacationPeriod
from datetime import date, timedelta

def test_periods_functionality():
    """Teste básico da funcionalidade de períodos aquisitivos"""
    print("🧪 Testando funcionalidade de Períodos Aquisitivos...")
    
    client = Client()
    User = get_user_model()
    
    try:
        # Criar usuário de teste
        user = User.objects.create_user(
            username='test_periods',
            email='test@periods.com',
            password='testpass123'
        )
        
        # Criar funcionário de teste
        from datetime import date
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
        
        # Login
        client.login(username='test_periods', password='testpass123')
        
        print("✅ Usuário e funcionário criados com sucesso")
        
        # Teste 1: Acessar página de períodos
        print("\n📋 Teste 1: Acessando página de períodos...")
        response = client.get('/ferias/periodos/')
        
        if response.status_code == 200:
            print("✅ Página de períodos carregada com sucesso")
            
            # Verificar se não mostra mais "Funcionalidade em desenvolvimento"
            content = response.content.decode('utf-8')
            if "Funcionalidade em desenvolvimento" in content:
                print("❌ Ainda mostra 'Funcionalidade em desenvolvimento'")
                return False
            else:
                print("✅ Não mostra mais 'Funcionalidade em desenvolvimento'")
        else:
            print(f"❌ Erro ao carregar página: {response.status_code}")
            return False
        
        # Teste 2: Criar período aquisitivo
        print("\n📋 Teste 2: Criando período aquisitivo...")
        
        # Primeiro, obter lista de funcionários
        response = client.get('/ferias/periodos/criar/')
        if response.status_code == 200:
            data = json.loads(response.content)
            if data['success'] and len(data['employees']) > 0:
                print("✅ Lista de funcionários obtida com sucesso")
            else:
                print("❌ Erro ao obter lista de funcionários")
                return False
        
        # Criar período
        period_data = {
            'employee_id': str(employee.id),
            'reference_date': '2024-01-01',
            'days_earned': 30
        }
        
        response = client.post(
            '/ferias/periodos/criar/',
            data=json.dumps(period_data),
            content_type='application/json'
        )
        
        if response.status_code == 200:
            data = json.loads(response.content)
            if data['success']:
                print("✅ Período aquisitivo criado com sucesso")
                period_id = data['data']['id']
            else:
                print(f"❌ Erro ao criar período: {data['message']}")
                return False
        else:
            print(f"❌ Erro HTTP ao criar período: {response.status_code}")
            return False
        
        # Teste 3: Visualizar detalhes do período
        print("\n📋 Teste 3: Visualizando detalhes do período...")
        response = client.get(f'/ferias/periodos/{period_id}/')
        
        if response.status_code == 200:
            data = json.loads(response.content)
            if data['success']:
                print("✅ Detalhes do período obtidos com sucesso")
                print(f"   - Funcionário: {data['data']['employee']['name']}")
                print(f"   - Dias adquiridos: {data['data']['period']['days_earned']}")
                print(f"   - Status: {data['data']['period']['status']}")
            else:
                print(f"❌ Erro ao obter detalhes: {data['message']}")
                return False
        else:
            print(f"❌ Erro HTTP ao obter detalhes: {response.status_code}")
            return False
        
        # Teste 4: Editar período
        print("\n📋 Teste 4: Editando período...")
        edit_data = {
            'days_earned': 25,
            'status': 'ativo'
        }
        
        response = client.post(
            f'/ferias/periodos/{period_id}/editar/',
            data=json.dumps(edit_data),
            content_type='application/json'
        )
        
        if response.status_code == 200:
            data = json.loads(response.content)
            if data['success']:
                print("✅ Período editado com sucesso")
                print(f"   - Novos dias adquiridos: {data['data']['days_earned']}")
            else:
                print(f"❌ Erro ao editar período: {data['message']}")
                return False
        else:
            print(f"❌ Erro HTTP ao editar período: {response.status_code}")
            return False
        
        # Teste 5: Verificar se período aparece na listagem
        print("\n📋 Teste 5: Verificando listagem...")
        response = client.get('/ferias/periodos/')
        
        if response.status_code == 200:
            content = response.content.decode('utf-8')
            if employee.full_name in content:
                print("✅ Período aparece na listagem")
            else:
                print("❌ Período não aparece na listagem")
                return False
        
        print("\n🎉 Todos os testes passaram! A funcionalidade está funcionando corretamente.")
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
            User.objects.filter(username='test_periods').delete()
            print("\n🧹 Limpeza realizada")
        except:
            pass

if __name__ == '__main__':
    success = test_periods_functionality()
    sys.exit(0 if success else 1)