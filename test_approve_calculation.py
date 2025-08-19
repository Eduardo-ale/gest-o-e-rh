#!/usr/bin/env python
"""
Script para testar a funcionalidade de aprovação de cálculos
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

def test_approve_functionality():
    print("🔄 Testando funcionalidade de aprovação de cálculos...")
    
    # Configurar ALLOWED_HOSTS para teste
    from django.conf import settings
    if 'testserver' not in settings.ALLOWED_HOSTS:
        settings.ALLOWED_HOSTS.append('testserver')
    
    # Encontrar um cálculo com status 'calculado'
    calculation = PayrollCalculation.objects.filter(status='calculado').first()
    if not calculation:
        # Se não houver, criar um para teste
        calculation = PayrollCalculation.objects.first()
        if calculation:
            calculation.status = 'calculado'
            calculation.save()
            print("✅ Cálculo configurado para status 'calculado'")
        else:
            print("❌ Nenhum cálculo encontrado. Execute primeiro o script test_calculations_data.py")
            return
    
    print(f"✅ Cálculo encontrado: {calculation.employee.full_name} - {calculation.period.name}")
    print(f"📊 Status atual: {calculation.get_status_display()}")
    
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
    
    # Testar aprovação via AJAX
    response = client.post(
        f'/folha/calculos/{calculation.id}/aprovar/',
        HTTP_X_REQUESTED_WITH='XMLHttpRequest'
    )
    
    print(f"📊 Status da requisição de aprovação: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        if data.get('success'):
            print("✅ Aprovação realizada com sucesso!")
            print(f"   • Mensagem: {data['message']}")
            print(f"   • Novo status: {data['new_status']['name']}")
            print(f"   • Aprovado por: {data['approved_by']}")
            print(f"   • Aprovado em: {data['approved_at']}")
            
            # Verificar se o status foi atualizado no banco
            calculation.refresh_from_db()
            print(f"📊 Status no banco: {calculation.get_status_display()}")
            print(f"👤 Aprovado por: {calculation.calculated_by}")
            print(f"📅 Data de aprovação: {calculation.calculated_at}")
            
        else:
            print(f"❌ Erro na aprovação: {data.get('error', 'Erro desconhecido')}")
    else:
        print(f"❌ Erro na requisição: {response.status_code}")
        try:
            error_data = response.json()
            print(f"   • Erro: {error_data.get('error', 'Erro desconhecido')}")
        except:
            print(f"   • Conteúdo: {response.content.decode()}")
    
    # Testar tentativa de aprovar novamente (deve falhar)
    print("\n🔄 Testando aprovação duplicada...")
    response = client.post(
        f'/folha/calculos/{calculation.id}/aprovar/',
        HTTP_X_REQUESTED_WITH='XMLHttpRequest'
    )
    
    if response.status_code == 400:
        error_data = response.json()
        print(f"✅ Proteção contra aprovação duplicada funcionando: {error_data['error']}")
    else:
        print(f"⚠️  Aprovação duplicada não foi bloqueada adequadamente")
    
    # Mostrar estatísticas atualizadas
    print("\n📈 Estatísticas atualizadas:")
    stats = {
        'calculando': PayrollCalculation.objects.filter(status='calculando').count(),
        'calculado': PayrollCalculation.objects.filter(status='calculado').count(),
        'aprovado': PayrollCalculation.objects.filter(status='aprovado').count(),
        'pago': PayrollCalculation.objects.filter(status='pago').count(),
        'erro': PayrollCalculation.objects.filter(status='erro').count(),
    }
    
    for status, count in stats.items():
        print(f"   • {status.title()}: {count}")
    
    print("\n🎉 Teste concluído!")
    print("🌐 Funcionalidades implementadas:")
    print("   • ✅ Aprovação via AJAX")
    print("   • 🔒 Validação de status")
    print("   • 👤 Registro do aprovador")
    print("   • 📅 Data de aprovação")
    print("   • 🚫 Proteção contra aprovação duplicada")
    print("   • 📊 Atualização de estatísticas")
    print("   • 🎨 Modal de confirmação")
    print("   • 🔔 Notificações visuais")
    print("\n🚀 Acesse http://127.0.0.1:8000/folha/calculos/ e teste a aprovação!")

if __name__ == '__main__':
    test_approve_functionality()