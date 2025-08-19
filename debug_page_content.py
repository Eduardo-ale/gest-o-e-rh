#!/usr/bin/env python3
"""
Script para debugar o conteúdo da página de solicitações de férias
"""

import requests
import os

def debug_page_content():
    """Debug do conteúdo da página"""
    try:
        response = requests.get('http://127.0.0.1:8000/ferias/solicitacoes/', timeout=10)
        
        print(f"Status Code: {response.status_code}")
        print(f"URL Final: {response.url}")
        print(f"Headers: {dict(response.headers)}")
        print("\n" + "="*50)
        print("CONTEÚDO DA PÁGINA:")
        print("="*50)
        
        content = response.text
        
        # Salvar conteúdo em arquivo para análise
        with open('debug_page_content.html', 'w', encoding='utf-8') as f:
            f.write(content)
        
        print(f"Tamanho do conteúdo: {len(content)} caracteres")
        
        # Verificar se é uma página de login
        if 'login' in content.lower() or 'password' in content.lower():
            print("\n⚠️  PÁGINA DE LOGIN DETECTADA!")
            print("A página está redirecionando para login.")
            return False
        
        # Verificar elementos específicos
        elements_to_check = [
            'custom-table',
            'table-alignment.js',
            'dataTables',
            'col-funcionario',
            'requests-table',
            'Solicitações de Férias',
            'Funcionário',
            'Período',
            'Status'
        ]
        
        print("\nElementos encontrados:")
        for element in elements_to_check:
            if element in content:
                print(f"✓ {element}")
            else:
                print(f"✗ {element}")
        
        # Mostrar primeiros 1000 caracteres
        print("\nPrimeiros 1000 caracteres:")
        print("-" * 50)
        print(content[:1000])
        print("-" * 50)
        
        # Mostrar últimos 500 caracteres
        print("\nÚltimos 500 caracteres:")
        print("-" * 50)
        print(content[-500:])
        print("-" * 50)
        
        return True
        
    except Exception as e:
        print(f"Erro: {e}")
        return False

if __name__ == '__main__':
    debug_page_content()