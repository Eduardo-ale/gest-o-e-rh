#!/usr/bin/env python3
"""
Teste da API de visualização de holerites com autenticação
"""

import os
import sys
import django
import requests
import json

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
django.setup()

from folha_pagamento.models import PayrollCalculation
from django.contrib.auth import get_user_model

def test_payslip_with_auth():
    """Testa a API de visualização de holerites com autenticação"""
    print("🔄 Testando API de visualização de holerites com autenticação...")
    
    # Criar sessão para manter cookies
    session = requests.Session()
    
    try:
        # 1. Fazer login
        print("🔐 Fazendo login...")
        
        # Primeiro, pegar o token CSRF
        login_page = session.get('http://127.0.0.1:8000/login/')
        if login_page.status_code != 200:
            print(f"❌ Erro ao acessar página de login: {login_page.status_code}")
            return
        
        # Extrair CSRF token
        csrf_token = None
        for line in login_page.text.split('\n'):
            if 'csrfmiddlewaretoken' in line and 'value=' in line:
                csrf_token = line.split('value="')[1].split('"')[0]
                break
        
        if not csrf_token:
            print("❌ Token CSRF não encontrado")
            return
        
        print(f"✅ Token CSRF obtido: {csrf_token[:20]}...")
        
        # Fazer login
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
        
        if login_response.status_code == 200 and 'login' not in login_response.url:
            print("✅ Login realizado com sucesso")
        else:
            print(f"❌ Erro no login: {login_response.status_code}")
            print(f"URL final: {login_response.url}")
            return
        
        # 2. Testar a API de holerites
        calculation = PayrollCalculation.objects.filter(
            status__in=['aprovado', 'pago']
        ).first()
        
        if not calculation:
            print("❌ Nenhum cálculo aprovado encontrado")
            return
        
        print(f"✅ Testando com cálculo ID: {calculation.id}")
        
        headers = {
            'X-Requested-With': 'XMLHttpRequest',
            'Content-Type': 'application/json'
        }
        
        url = f'http://127.0.0.1:8000/folha/holerites/{calculation.id}/'
        print(f"🌐 Fazendo requisição para: {url}")
        
        response = session.get(url, headers=headers, timeout=10)
        
        print(f"📊 Status da resposta: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ Resposta HTTP 200 - OK")
            
            try:
                data = response.json()
                print("✅ JSON válido retornado")
                
                # Mostrar dados principais
                print(f"\n📋 Dados do holerite:")
                if 'employee' in data:
                    print(f"   👤 Funcionário: {data['employee'].get('name', 'N/A')}")
                    print(f"   🏢 Departamento: {data['employee'].get('department', 'N/A')}")
                
                if 'period' in data:
                    print(f"   📅 Período: {data['period'].get('name', 'N/A')}")
                
                if 'values' in data:
                    values = data['values']
                    print(f"   💰 Salário Base: R$ {values.get('base_salary', 0):.2f}")
                    print(f"   💰 Valor Bruto: R$ {values.get('gross_amount', 0):.2f}")
                    print(f"   💰 Valor Líquido: R$ {values.get('net_amount', 0):.2f}")
                    print(f"   📉 Descontos: R$ {values.get('total_deductions', 0):.2f}")
                
                print("\n🎉 API funcionando perfeitamente!")
                
            except json.JSONDecodeError as e:
                print(f"❌ Erro ao decodificar JSON: {e}")
                print(f"📄 Conteúdo: {response.text[:200]}...")
                
        else:
            print(f"❌ Erro HTTP {response.status_code}")
            print(f"📄 Conteúdo: {response.text[:200]}...")
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Erro de conexão: {e}")
        print("💡 Certifique-se de que o servidor está rodando")

if __name__ == '__main__':
    test_payslip_with_auth()