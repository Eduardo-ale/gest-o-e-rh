#!/usr/bin/env python3
"""
Teste com login para verificar o alinhamento da tabela
"""

import requests
from bs4 import BeautifulSoup
import re

def test_with_login():
    """Testa a página fazendo login primeiro"""
    
    # Criar sessão
    session = requests.Session()
    
    try:
        # 1. Pegar a página de login para obter o CSRF token
        login_page = session.get('http://127.0.0.1:8000/login/')
        soup = BeautifulSoup(login_page.text, 'html.parser')
        csrf_token = soup.find('input', {'name': 'csrftoken'})
        
        if not csrf_token:
            # Tentar pegar do meta tag
            csrf_meta = soup.find('meta', {'name': 'csrf-token'})
            if csrf_meta:
                csrf_token = csrf_meta.get('content')
            else:
                # Tentar pegar do cookie
                csrf_token = session.cookies.get('csrftoken')
        else:
            csrf_token = csrf_token.get('value')
        
        print(f"CSRF Token: {csrf_token}")
        
        # 2. Fazer login
        login_data = {
            'username': 'admin',
            'password': 'admin123',
            'csrfmiddlewaretoken': csrf_token
        }
        
        login_response = session.post(
            'http://127.0.0.1:8000/login/',
            data=login_data,
            headers={'Referer': 'http://127.0.0.1:8000/login/'}
        )
        
        print(f"Login Status: {login_response.status_code}")
        print(f"Login URL: {login_response.url}")
        
        # 3. Tentar acessar a página de solicitações
        vacation_response = session.get('http://127.0.0.1:8000/ferias/solicitacoes/')
        
        print(f"Vacation Page Status: {vacation_response.status_code}")
        print(f"Vacation Page URL: {vacation_response.url}")
        
        if vacation_response.status_code == 200:
            content = vacation_response.text
            
            # Verificar elementos da tabela
            elements_to_check = [
                ('custom-table', 'Tabela principal'),
                ('table-alignment.js', 'Script de alinhamento'),
                ('dataTables', 'DataTables'),
                ('col-funcionario', 'Classe de coluna funcionário'),
                ('col-periodo', 'Classe de coluna período'),
                ('col-dias', 'Classe de coluna dias'),
                ('col-status', 'Classe de coluna status'),
                ('col-acoes', 'Classe de coluna ações'),
                ('requests-table', 'Container da tabela'),
                ('Solicitações de Férias', 'Título da página'),
            ]
            
            print("\nElementos encontrados:")
            found_count = 0
            for element, description in elements_to_check:
                if element in content:
                    print(f"✓ {description}")
                    found_count += 1
                else:
                    print(f"✗ {description}")
            
            # Verificar CSS de alinhamento
            css_checks = [
                'width: 18% !important',
                'width: 22% !important', 
                'width: 12% !important',
                'width: 14% !important',
                'width: 16% !important',
                'width: 6% !important',
                'table-layout: fixed !important',
            ]
            
            print("\nCSS de alinhamento:")
            css_found = 0
            for css in css_checks:
                if css in content:
                    print(f"✓ {css}")
                    css_found += 1
                else:
                    print(f"✗ {css}")
            
            # Salvar conteúdo para debug
            with open('vacation_page_content.html', 'w', encoding='utf-8') as f:
                f.write(content)
            
            print(f"\nResumo:")
            print(f"Elementos encontrados: {found_count}/{len(elements_to_check)}")
            print(f"CSS encontrado: {css_found}/{len(css_checks)}")
            print(f"Conteúdo salvo em: vacation_page_content.html")
            
            # Verificar se há dados na tabela
            if 'Nenhuma solicitação encontrada' in content:
                print("\n⚠️  Tabela vazia - sem dados para mostrar")
            elif '<tbody>' in content:
                print("\n✓ Tabela com dados encontrada")
            
            return found_count > len(elements_to_check) // 2
        else:
            print("Falha ao acessar página de férias")
            return False
            
    except Exception as e:
        print(f"Erro: {e}")
        return False

if __name__ == '__main__':
    success = test_with_login()
    print(f"\nTeste {'PASSOU' if success else 'FALHOU'}")