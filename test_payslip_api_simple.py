#!/usr/bin/env python3
"""
Teste simples da API de visualização de holerites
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

def test_payslip_api():
    """Testa a API de visualização de holerites"""
    print("🔄 Testando API de visualização de holerites...")
    
    # Pegar um cálculo aprovado
    calculation = PayrollCalculation.objects.filter(
        status__in=['aprovado', 'pago']
    ).first()
    
    if not calculation:
        print("❌ Nenhum cálculo aprovado encontrado")
        return
    
    print(f"✅ Testando com cálculo ID: {calculation.id}")
    print(f"   Funcionário: {calculation.employee.full_name}")
    print(f"   Status: {calculation.status}")
    
    try:
        headers = {
            'X-Requested-With': 'XMLHttpRequest',
            'Content-Type': 'application/json'
        }
        
        url = f'http://127.0.0.1:8000/folha/holerites/{calculation.id}/'
        print(f"🌐 Fazendo requisição para: {url}")
        
        response = requests.get(url, headers=headers, timeout=10)
        
        print(f"📊 Status da resposta: {response.status_code}")
        print(f"📊 Headers da resposta: {dict(response.headers)}")
        
        if response.status_code == 200:
            print("✅ Resposta HTTP 200 - OK")
            
            try:
                data = response.json()
                print("✅ JSON válido retornado")
                
                # Mostrar estrutura dos dados
                print("\n📋 Estrutura dos dados retornados:")
                for key in data.keys():
                    print(f"   • {key}: {type(data[key])}")
                
                # Verificar campos essenciais
                if 'employee' in data and 'name' in data['employee']:
                    print(f"✅ Nome do funcionário: {data['employee']['name']}")
                
                if 'values' in data and 'net_amount' in data['values']:
                    print(f"✅ Valor líquido: R$ {data['values']['net_amount']:.2f}")
                
                print("\n🎉 API funcionando corretamente!")
                
            except json.JSONDecodeError as e:
                print(f"❌ Erro ao decodificar JSON: {e}")
                print(f"📄 Conteúdo da resposta: {response.text[:500]}...")
                
        else:
            print(f"❌ Erro HTTP {response.status_code}")
            print(f"📄 Conteúdo: {response.text}")
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Erro de conexão: {e}")
        print("💡 Certifique-se de que o servidor está rodando")

if __name__ == '__main__':
    test_payslip_api()