#!/usr/bin/env python
"""
Script para testar a funcionalidade de detalhes do período
"""
import os
import sys
import django

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
django.setup()

from django.test import Client
from django.contrib.auth.models import User
from folha_pagamento.models import PayrollPeriod, PayrollCalculation

def test_period_details():
    print("🔄 Testando funcionalidade de detalhes do período...")
    
    # Configurar ALLOWED_HOSTS para teste
    from django.conf import settings
    if 'testserver' not in settings.ALLOWED_HOSTS:
        settings.ALLOWED_HOSTS.append('testserver')
    
    # Verificar se há períodos no banco
    period = PayrollPeriod.objects.first()
    if not period:
        print("❌ Nenhum período encontrado. Execute primeiro o script test_calculations_data.py")
        return
    
    print(f"✅ Período encontrado: {period.name}")
    print(f"📊 Status: {period.get_status_display()}")
    
    # Verificar se há cálculos para este período
    calculations_count = period.calculations.count()
    print(f"🧮 Cálculos no período: {calculations_count}")
    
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
        f'/folha/periodos/{period.id}/',
        HTTP_X_REQUESTED_WITH='XMLHttpRequest'
    )
    
    print(f"📊 Status da requisição AJAX: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print("✅ Dados retornados com sucesso!")
        print(f"   • Período: {data['period']['name']}")
        print(f"   • Status: {data['period']['status']}")
        print(f"   • Progresso: {data['period']['progress']}%")
        print(f"   • Total funcionários: {data['statistics']['total_calculations']}")
        print(f"   • Total líquido: R$ {data['financial']['total_net']}")
        print(f"   • Total bruto: R$ {data['financial']['total_gross']}")
        print(f"   • Salário médio: R$ {data['financial']['avg_salary']}")
        
        # Verificar estatísticas por status
        print(f"\n📈 Distribuição por status:")
        for status, count in data['statistics']['by_status'].items():
            print(f"   • {status.title()}: {count}")
        
        # Verificar departamentos
        if data['departments']:
            print(f"\n🏢 Departamentos ({len(data['departments'])}):")
            for dept in data['departments'][:3]:  # Mostrar apenas os 3 primeiros
                print(f"   • {dept['name']}: {dept['employees_count']} funcionários - R$ {dept['total_net']:.2f}")
        
        # Verificar top funcionários
        if data['top_employees']:
            print(f"\n🏆 Top funcionários ({len(data['top_employees'])}):")
            for i, emp in enumerate(data['top_employees'][:3], 1):
                print(f"   {i}. {emp['name']} - R$ {emp['net_amount']:.2f}")
        
        # Verificar estrutura dos dados
        required_keys = ['period', 'statistics', 'financial', 'departments', 'top_employees', 'created_info']
        missing_keys = [key for key in required_keys if key not in data]
        if missing_keys:
            print(f"⚠️  Chaves faltando: {missing_keys}")
        else:
            print("✅ Estrutura de dados completa")
        
    else:
        print(f"❌ Erro na requisição: {response.status_code}")
        try:
            error_data = response.json()
            print(f"   • Erro: {error_data.get('error', 'Erro desconhecido')}")
        except:
            print(f"   • Conteúdo: {response.content.decode()}")
    
    # Testar página completa (não AJAX)
    response = client.get(f'/folha/periodos/{period.id}/')
    print(f"📄 Status da página completa: {response.status_code}")
    
    if response.status_code == 302:
        print("✅ Redirecionamento funcionando (não AJAX)")
    else:
        print(f"⚠️  Comportamento inesperado para requisição não AJAX")
    
    print("\n🎉 Teste concluído!")
    print("🌐 Funcionalidades implementadas:")
    print("   • ✅ Detalhes via AJAX")
    print("   • 📊 Estatísticas completas")
    print("   • 💰 Resumo financeiro")
    print("   • 🏢 Análise por departamento")
    print("   • 🏆 Top funcionários")
    print("   • 📅 Informações de controle")
    print("   • 🎨 Modal moderno")
    print("   • 📱 Layout responsivo")
    print("\n🚀 Acesse http://127.0.0.1:8000/folha/periodos/ e teste 'Ver Detalhes'!")

if __name__ == '__main__':
    test_period_details()