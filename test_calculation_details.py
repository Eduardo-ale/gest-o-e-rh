#!/usr/bin/env python
"""
Script para testar a funcionalidade de detalhes do cálculo
"""
import os
import sys
import django

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
django.setup()

from django.test import Client
from django.contrib.auth.models import User
from folha_pagamento.models import PayrollCalculation
from django.urls import reverse

def test_calculation_details():
    print("🔄 Testando funcionalidade de detalhes do cálculo...")
    
    # Configurar ALLOWED_HOSTS para teste
    from django.conf import settings
    if 'testserver' not in settings.ALLOWED_HOSTS:
        settings.ALLOWED_HOSTS.append('testserver')
    
    # Verificar se há cálculos no banco
    calculation = PayrollCalculation.objects.first()
    if not calculation:
        print("❌ Nenhum cálculo encontrado. Execute primeiro o script test_calculations_data.py")
        return
    
    print(f"✅ Cálculo encontrado: {calculation.employee.full_name} - {calculation.period.name}")
    
    # Criar cliente de teste
    client = Client()
    
    # Fazer login
    admin_user = User.objects.filter(is_superuser=True).first()
    if not admin_user:
        admin_user = User.objects.first()
    
    if not admin_user:
        print("❌ Nenhum usuário encontrado")
        return
    
    client.force_login(admin_user)
    print("✅ Login realizado")
    
    # Testar requisição AJAX para detalhes
    response = client.get(
        f'/folha/calculos/{calculation.id}/',
        HTTP_X_REQUESTED_WITH='XMLHttpRequest'
    )
    
    print(f"📊 Status da requisição AJAX: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print("✅ Dados retornados com sucesso!")
        print(f"   • Funcionário: {data['employee']['name']}")
        print(f"   • Período: {data['period']['name']}")
        print(f"   • Salário Base: R$ {data['values']['base_salary']}")
        print(f"   • Valor Líquido: R$ {data['values']['net_amount']}")
        print(f"   • Status: {data['status']['name']}")
    else:
        print(f"❌ Erro na requisição: {response.status_code}")
        print(response.content.decode())
    
    # Testar página completa (não AJAX)
    response = client.get(f'/folha/calculos/{calculation.id}/')
    print(f"📄 Status da página completa: {response.status_code}")
    
    if response.status_code == 200:
        print("✅ Página de detalhes acessível")
    else:
        print(f"❌ Erro ao acessar página: {response.status_code}")
    
    print("\n🎉 Teste concluído!")
    print("🌐 Agora você pode clicar em 'Ver Detalhes' na tabela de cálculos")

if __name__ == '__main__':
    test_calculation_details()