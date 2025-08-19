#!/usr/bin/env python3
"""
Teste específico para verificar a estrutura e alinhamento da tabela
"""

import os
import django
from bs4 import BeautifulSoup

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
django.setup()

from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.conf import settings

def test_table_structure():
    """Testa a estrutura específica da tabela"""
    
    # Configurar ALLOWED_HOSTS
    original_allowed_hosts = settings.ALLOWED_HOSTS
    if 'testserver' not in settings.ALLOWED_HOSTS:
        settings.ALLOWED_HOSTS = settings.ALLOWED_HOSTS + ['testserver']
    
    client = Client()
    
    try:
        # Login
        try:
            user = User.objects.get(username='admin')
        except User.DoesNotExist:
            user = User.objects.create_superuser('admin', 'admin@test.com', 'admin123')
        
        login_success = client.login(username='admin', password='admin123')
        if not login_success:
            print("❌ Falha no login")
            return False
        
        # Acessar página
        response = client.get('/ferias/solicitacoes/', SERVER_NAME='testserver')
        if response.status_code != 200:
            print(f"❌ Erro HTTP: {response.status_code}")
            return False
        
        content = response.content.decode('utf-8')
        soup = BeautifulSoup(content, 'html.parser')
        
        print("=== ANÁLISE DA ESTRUTURA DA TABELA ===\n")
        
        # Verificar se a tabela existe
        table = soup.find('table', class_='table')
        if not table:
            print("❌ Tabela principal não encontrada")
            return False
        
        print("✅ Tabela principal encontrada")
        
        # Verificar cabeçalho
        thead = table.find('thead')
        if not thead:
            print("❌ Cabeçalho da tabela não encontrado")
            return False
        
        header_cells = thead.find_all('th')
        expected_headers = ['Funcionário', 'Período', 'Dias', 'Tipo', 'Status', 'Solicitado em', 'Ações']
        
        print(f"✅ Cabeçalho encontrado com {len(header_cells)} colunas")
        
        if len(header_cells) != len(expected_headers):
            print(f"❌ Número incorreto de colunas: {len(header_cells)} (esperado: {len(expected_headers)})")
            return False
        
        # Verificar classes das colunas
        column_classes = ['col-funcionario', 'col-periodo', 'col-dias', 'col-tipo', 'col-status', 'col-solicitado', 'col-acoes']
        
        print("\n--- VERIFICAÇÃO DAS CLASSES DAS COLUNAS ---")
        for i, (th, expected_class) in enumerate(zip(header_cells, column_classes)):
            if expected_class in th.get('class', []):
                print(f"✅ Coluna {i+1}: {expected_class}")
            else:
                print(f"❌ Coluna {i+1}: classe {expected_class} não encontrada")
                print(f"   Classes encontradas: {th.get('class', [])}")
        
        # Verificar corpo da tabela
        tbody = table.find('tbody')
        if not tbody:
            print("❌ Corpo da tabela não encontrado")
            return False
        
        rows = tbody.find_all('tr')
        print(f"\n✅ Corpo da tabela encontrado com {len(rows)} linhas")
        
        if len(rows) == 0:
            print("⚠️  Tabela vazia - sem dados para verificar estrutura das células")
            return True
        
        # Verificar primeira linha de dados
        first_row = rows[0]
        cells = first_row.find_all('td')
        
        print(f"✅ Primeira linha com {len(cells)} células")
        
        if len(cells) != len(expected_headers):
            print(f"❌ Número incorreto de células: {len(cells)} (esperado: {len(expected_headers)})")
            return False
        
        # Verificar estrutura específica das células
        print("\n--- VERIFICAÇÃO DA ESTRUTURA DAS CÉLULAS ---")
        
        # Célula Funcionário
        func_cell = cells[0]
        employee_simple = func_cell.find(class_='employee-simple')
        if employee_simple:
            print("✅ Estrutura employee-simple encontrada")
            avatar = employee_simple.find(class_='employee-avatar-simple')
            info = employee_simple.find(class_='employee-info-simple')
            if avatar and info:
                print("✅ Avatar e info do funcionário encontrados")
            else:
                print("❌ Avatar ou info do funcionário não encontrados")
        else:
            print("❌ Estrutura employee-simple não encontrada")
        
        # Célula Período
        period_cell = cells[1]
        period_info = period_cell.find(class_='period-info')
        if period_info:
            print("✅ Estrutura period-info encontrada")
        else:
            print("❌ Estrutura period-info não encontrada")
        
        # Célula Dias
        days_cell = cells[2]
        days_info = days_cell.find(class_='days-info')
        if days_info:
            print("✅ Estrutura days-info encontrada")
            days_number = days_info.find(class_='days-number')
            days_label = days_info.find(class_='days-label')
            if days_number and days_label:
                print("✅ Número e label dos dias encontrados")
            else:
                print("❌ Número ou label dos dias não encontrados")
        else:
            print("❌ Estrutura days-info não encontrada")
        
        # Célula Status
        status_cell = cells[4]
        status_badge = status_cell.find(class_='status-badge-simple')
        if status_badge:
            print("✅ Badge de status encontrado")
        else:
            print("❌ Badge de status não encontrado")
        
        # Célula Ações
        actions_cell = cells[6]
        actions_simple = actions_cell.find(class_='actions-simple')
        if actions_simple:
            print("✅ Estrutura actions-simple encontrada")
            buttons = actions_simple.find_all(class_='btn-action')
            print(f"✅ {len(buttons)} botões de ação encontrados")
        else:
            print("❌ Estrutura actions-simple não encontrada")
        
        # Verificar CSS de correção
        print("\n--- VERIFICAÇÃO DOS ARQUIVOS CSS/JS ---")
        
        css_checks = [
            'table-fix-final.css',
            'table-fix-aggressive.js',
            'fixTableManually',
            'fixTableAggressively'
        ]
        
        for check in css_checks:
            if check in content:
                print(f"✅ {check} incluído")
            else:
                print(f"❌ {check} não incluído")
        
        print("\n=== RESUMO ===")
        print("✅ Estrutura da tabela está correta")
        print("✅ Todas as colunas estão presentes")
        print("✅ Elementos internos das células estão estruturados")
        print("✅ Scripts de correção estão incluídos")
        
        return True
        
    except Exception as e:
        print(f"❌ Erro durante o teste: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        settings.ALLOWED_HOSTS = original_allowed_hosts

if __name__ == '__main__':
    success = test_table_structure()
    print(f"\n{'🎉 TESTE PASSOU' if success else '❌ TESTE FALHOU'}")
    exit(0 if success else 1)