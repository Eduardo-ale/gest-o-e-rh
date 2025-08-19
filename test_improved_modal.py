#!/usr/bin/env python
"""
Script para testar o modal melhorado de detalhes do cálculo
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

def test_improved_modal():
    print("🔄 Testando modal melhorado de detalhes do cálculo...")
    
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
        print(f"   • Horas Trabalhadas: {data['values']['worked_hours']}h")
        print(f"   • Horas Extras: {data['values']['overtime_hours']}h")
        print(f"   • INSS: R$ {data['values']['inss_amount']}")
        print(f"   • IRRF: R$ {data['values']['irrf_amount']}")
        print(f"   • FGTS: R$ {data['values']['fgts_amount']}")
        print(f"   • % Desconto: {data['values']['discount_percentage']}%")
        
        # Verificar estrutura dos dados
        required_keys = [
            'employee', 'period', 'values', 'status', 'dates'
        ]
        
        missing_keys = [key for key in required_keys if key not in data]
        if missing_keys:
            print(f"⚠️  Chaves faltando: {missing_keys}")
        else:
            print("✅ Estrutura de dados completa")
        
        # Verificar dados do funcionário
        employee_keys = ['name', 'code', 'department', 'position', 'email', 'hire_date']
        missing_employee = [key for key in employee_keys if key not in data['employee']]
        if missing_employee:
            print(f"⚠️  Dados do funcionário faltando: {missing_employee}")
        else:
            print("✅ Dados do funcionário completos")
        
        # Verificar valores financeiros
        value_keys = [
            'base_salary', 'worked_hours', 'overtime_hours', 'hourly_rate',
            'overtime_rate', 'overtime_value', 'gross_amount', 'total_earnings',
            'total_deductions', 'net_amount', 'discount_percentage',
            'inss_amount', 'irrf_amount', 'fgts_amount'
        ]
        missing_values = [key for key in value_keys if key not in data['values']]
        if missing_values:
            print(f"⚠️  Valores financeiros faltando: {missing_values}")
        else:
            print("✅ Valores financeiros completos")
        
    else:
        print(f"❌ Erro na requisição: {response.status_code}")
        print(response.content.decode())
    
    print("\n🎉 Teste concluído!")
    print("🌐 Melhorias implementadas no modal:")
    print("   • ✨ Design moderno com glassmorphism")
    print("   • 📊 Cards de resumo no topo")
    print("   • 🎨 Animações suaves de entrada")
    print("   • 🖨️  Botão de impressão funcional")
    print("   • 📄 Botão de download PDF")
    print("   • 📱 Layout responsivo melhorado")
    print("   • 🎯 Melhor organização das informações")
    print("   • 🔄 Loading spinner animado")
    print("   • ⚡ Transições fluidas")
    print("\n🚀 Acesse http://127.0.0.1:8000/folha/calculos/ e teste o modal!")

if __name__ == '__main__':
    test_improved_modal()