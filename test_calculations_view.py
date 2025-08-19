#!/usr/bin/env python
"""
Script para testar a view de cálculos de folha de pagamento
"""
import os
import sys
import django

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
django.setup()

from django.test import RequestFactory
from django.contrib.auth.models import AnonymousUser

from authentication.models import User
from folha_pagamento.web_views import payroll_calculations
from folha_pagamento.models import PayrollCalculation

def test_calculations_view():
    print("🔄 Testando a view de cálculos de folha...")
    
    # Criar um usuário de teste
    user = User.objects.filter(is_superuser=True).first()
    if not user:
        user = User.objects.first()
    
    if not user:
        print("❌ Nenhum usuário encontrado")
        return
    
    # Criar uma requisição fake
    factory = RequestFactory()
    request = factory.get('/folha/calculos/')
    request.user = user
    
    try:
        # Chamar a view
        response = payroll_calculations(request)
        
        print(f"✅ View executada com sucesso!")
        print(f"📊 Status code: {response.status_code}")
        print(f"🧮 Total de cálculos no banco: {PayrollCalculation.objects.count()}")
        
        # Verificar se há dados no contexto
        if hasattr(response, 'context_data'):
            context = response.context_data
            if 'calculations' in context:
                print(f"📋 Cálculos no contexto: {len(context['calculations'])}")
            if 'stats' in context:
                stats = context['stats']
                print(f"📈 Estatísticas:")
                for key, value in stats.items():
                    print(f"   • {key}: {value}")
        
        print("🎉 Teste concluído com sucesso!")
        
    except Exception as e:
        print(f"❌ Erro ao executar a view: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    test_calculations_view()