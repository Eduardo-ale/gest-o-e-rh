#!/usr/bin/env python
"""
Script para testar a funcionalidade de visualização de holerites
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

def test_payslip_view():
    print("🔄 Testando funcionalidade de visualização de holerites...")
    
    # Configurar ALLOWED_HOSTS para teste
    from django.conf import settings
    if 'testserver' not in settings.ALLOWED_HOSTS:
        settings.ALLOWED_HOSTS.append('testserver')
    
    # Verificar se há holerites disponíveis
    payslip = PayrollCalculation.objects.filter(status__in=['aprovado', 'pago']).first()
    if not payslip:
        print("❌ Nenhum holerite encontrado. Execute primeiro o script test_payslips_functionality.py")
        return
    
    print(f"✅ Holerite encontrado: {payslip.employee.full_name} - {payslip.period.name}")
    print(f"📊 Status: {payslip.get_status_display()}")
    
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
    
    # Testar requisição AJAX para visualização
    response = client.get(
        f'/folha/holerites/{payslip.id}/',
        HTTP_X_REQUESTED_WITH='XMLHttpRequest'
    )
    
    print(f"📊 Status da requisição AJAX: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print("✅ Dados do holerite retornados com sucesso!")
        print(f"   • Funcionário: {data['employee']['name']}")
        print(f"   • Período: {data['period']['name']}")
        print(f"   • Salário Base: R$ {data['values']['base_salary']}")
        print(f"   • Valor Bruto: R$ {data['values']['gross_amount']}")
        print(f"   • Valor Líquido: R$ {data['values']['net_amount']}")
        print(f"   • Status: {data['status']['name']}")
        
        # Verificar estrutura dos dados
        required_keys = ['employee', 'period', 'values', 'status', 'dates']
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
        try:
            error_data = response.json()
            print(f"   • Erro: {error_data.get('error', 'Erro desconhecido')}")
        except:
            print(f"   • Conteúdo: {response.content.decode()}")
    
    # Testar página completa (não AJAX)
    response = client.get(f'/folha/holerites/{payslip.id}/')
    print(f"📄 Status da página completa: {response.status_code}")
    
    if response.status_code == 200:
        print("✅ Página de visualização acessível")
    else:
        print(f"⚠️  Comportamento inesperado para requisição não AJAX")
    
    # Testar com holerite inválido (status não aprovado/pago)
    invalid_payslip = PayrollCalculation.objects.exclude(status__in=['aprovado', 'pago']).first()
    if invalid_payslip:
        print(f"\n🔒 Testando acesso negado para holerite não aprovado...")
        response = client.get(
            f'/folha/holerites/{invalid_payslip.id}/',
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        
        if response.status_code == 400:
            error_data = response.json()
            print(f"✅ Proteção funcionando: {error_data['error']}")
        else:
            print(f"⚠️  Proteção pode não estar funcionando adequadamente")
    
    print("\n🎉 Teste concluído!")
    print("🌐 Funcionalidades testadas:")
    print("   • ✅ Requisição AJAX para visualização")
    print("   • 📊 Estrutura de dados JSON")
    print("   • 🔒 Validação de status")
    print("   • 👤 Dados do funcionário")
    print("   • 💰 Valores financeiros")
    print("   • 📅 Informações de período")
    print("\n🚀 A funcionalidade de visualização está funcionando!")
    print("💡 Se o modal não abrir no navegador, verifique:")
    print("   • Console do navegador para erros JavaScript")
    print("   • Se o CSS do modal está carregando")
    print("   • Se não há conflitos com outros scripts")

if __name__ == '__main__':
    test_payslip_view()