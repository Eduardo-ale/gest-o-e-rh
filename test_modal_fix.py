#!/usr/bin/env python3
"""
Teste para verificar se o modal foi corrigido
"""

import requests
import re

def test_modal_fix():
    """Testar se o modal foi corrigido"""
    print("🔧 Testando correção do modal...")
    print("=" * 50)
    
    url = "http://127.0.0.1:8000/ferias/calendario/"
    
    try:
        print("📡 Acessando página do calendário...")
        response = requests.get(url, timeout=10)
        
        if response.status_code != 200:
            print(f"❌ Erro ao acessar página: {response.status_code}")
            return False
        
        content = response.text
        print("✅ Página carregada com sucesso")
        
        # Verificar se as correções estão presentes
        checks = [
            ('checkVacationData', 'Função de verificação de dados'),
            ('error.message', 'Tratamento de erro melhorado'),
            ('Tentar novamente', 'Botão de retry'),
            ('Nenhum dado disponível', 'Mensagem para dados vazios'),
            ('response.ok', 'Verificação de status HTTP')
        ]
        
        print("\n🔍 Verificando correções aplicadas:")
        all_present = True
        
        for check, description in checks:
            if check in content:
                print(f"✅ {description}")
            else:
                print(f"❌ {description} - não encontrado")
                all_present = False
        
        # Verificar se há dados de férias
        vacation_events = len(re.findall(r'vacation-event', content))
        vacation_cards = len(re.findall(r'vacation-card', content))
        vacation_items = len(re.findall(r'vacation-item', content))
        
        print(f"\n📊 Dados encontrados na página:")
        print(f"   Eventos no calendário: {vacation_events}")
        print(f"   Cards de férias: {vacation_cards}")
        print(f"   Itens de lista: {vacation_items}")
        
        total_data = vacation_events + vacation_cards + vacation_items
        
        if total_data == 0:
            print("ℹ️  Nenhum dado de férias encontrado")
            print("   O modal mostrará mensagem informativa")
        else:
            print(f"✅ {total_data} elementos de férias encontrados")
            print("   O modal tentará carregar dados reais")
        
        return all_present
        
    except Exception as e:
        print(f"❌ Erro durante o teste: {str(e)}")
        return False

def create_simple_vacation_data():
    """Criar dados simples de férias para teste"""
    print("\n🔧 Tentando criar dados simples de férias...")
    
    try:
        import os
        import django
        
        # Configurar Django
        os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
        django.setup()
        
        from django.contrib.auth.models import User
        from gestao_ferias.models import VacationPeriod, VacationRequest
        from datetime import date, timedelta
        
        # Criar usuário de teste se não existir
        user, created = User.objects.get_or_create(
            username='funcionario_teste',
            defaults={
                'first_name': 'João',
                'last_name': 'Silva',
                'email': 'joao.silva@empresa.com'
            }
        )
        
        if created:
            print("✅ Usuário de teste criado")
        else:
            print("ℹ️  Usuário de teste já existe")
        
        # Criar período de férias se não existir
        vacation_period, created = VacationPeriod.objects.get_or_create(
            employee=user,
            reference_date=date(2024, 1, 1),
            defaults={
                'days_earned': 30,
                'days_used': 0,
                'expiry_date': date(2025, 12, 31)
            }
        )
        
        if created:
            print("✅ Período de férias criado")
        else:
            print("ℹ️  Período de férias já existe")
        
        # Criar solicitação de férias se não existir
        start_date = date.today() + timedelta(days=30)
        end_date = start_date + timedelta(days=14)
        
        vacation_request, created = VacationRequest.objects.get_or_create(
            employee=user,
            vacation_period=vacation_period,
            start_date=start_date,
            end_date=end_date,
            defaults={
                'days_requested': 15,
                'request_type': 'ferias',
                'reason': 'Férias anuais',
                'status': 'aprovada',
                'created_by': user
            }
        )
        
        if created:
            print("✅ Solicitação de férias criada")
            print(f"   Período: {start_date} a {end_date}")
            print(f"   Status: {vacation_request.status}")
            return True
        else:
            print("ℹ️  Solicitação de férias já existe")
            return True
            
    except Exception as e:
        print(f"❌ Erro ao criar dados: {str(e)}")
        return False

def main():
    """Executar teste principal"""
    print("🧪 Teste de Correção do Modal de Detalhes")
    print("=" * 60)
    
    # Testar correções
    corrections_ok = test_modal_fix()
    
    print("\n" + "-" * 40)
    
    # Tentar criar dados se necessário
    data_created = create_simple_vacation_data()
    
    print("\n" + "=" * 60)
    
    if corrections_ok:
        print("🎉 CORREÇÕES APLICADAS COM SUCESSO!")
        print("✅ Modal foi corrigido e melhorado")
        
        if data_created:
            print("✅ Dados de teste criados")
            print("\n📋 Próximos passos:")
            print("1. Acesse: http://127.0.0.1:8000/ferias/calendario/")
            print("2. Procure por eventos de férias no calendário")
            print("3. Clique em um evento para testar o modal")
            print("4. O modal deve carregar ou mostrar erro informativo")
        else:
            print("⚠️  Sem dados de férias")
            print("\n📋 Próximos passos:")
            print("1. Acesse: http://127.0.0.1:8000/ferias/calendario/")
            print("2. O modal mostrará mensagem informativa")
            print("3. Crie solicitações de férias no sistema")
        
        return True
    else:
        print("❌ Problemas encontrados nas correções")
        return False

if __name__ == '__main__':
    success = main()
    exit(0 if success else 1)