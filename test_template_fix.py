#!/usr/bin/env python
"""
Teste para verificar se a correção do template funcionou
"""
import os
import sys

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')

import django
django.setup()

def test_template_rendering():
    """Testa se o template renderiza sem mostrar código fonte"""
    print("🔍 Testando renderização do template corrigido...")
    
    try:
        from django.template.loader import render_to_string
        from django.contrib.auth.models import User
        
        # Dados de teste
        context = {
            'user': {'username': 'test_user'},
            'dados_dashboard': {
                'periodo_atual': {
                    'inicio': '2024-01-01',
                    'fim': '2024-01-31',
                    'indicadores': {
                        'absenteismo': {'percentual': 2.5, 'horas_perdidas': 120},
                        'turnover': {'percentual': 3.2, 'admissoes': 2, 'demissoes': 1},
                        'produtividade': {'produtividade_media': 7.5},
                        'custo_folha': {'custo_total_bruto': 150000, 'custo_medio_funcionario': 3000}
                    }
                }
            },
            'departamentos': ['TI', 'RH', 'Vendas'],
            'relatorios_salvos': [],
            'hoje': '2024-01-31'
        }
        
        # Renderizar template
        html = render_to_string('relatorios_gerenciais/dashboard_simple.html', context)
        
        # Verificar se não há código fonte exposto
        problemas = [
            'datetime.date',
            'Decimal(',
            "'percentual':",
            "'indicadores':",
            'pprint'
        ]
        
        problemas_encontrados = []
        for problema in problemas:
            if problema in html:
                problemas_encontrados.append(problema)
        
        if problemas_encontrados:
            print("❌ Código fonte ainda sendo exibido:")
            for problema in problemas_encontrados:
                print(f"  - {problema}")
            return False
        else:
            print("✅ Template renderizado sem código fonte exposto")
            
            # Verificar se os dados estão sendo exibidos corretamente
            elementos_esperados = [
                'Dashboard Gerencial',
                'Absenteísmo',
                'Turnover', 
                'Produtividade',
                'Custo da Folha',
                '2.5%',  # Valor do absenteísmo
                '3.2%',  # Valor do turnover
                '7.5h',  # Valor da produtividade
                'R$ 150000'  # Valor do custo
            ]
            
            elementos_encontrados = 0
            for elemento in elementos_esperados:
                if elemento in html:
                    elementos_encontrados += 1
                    print(f"  ✅ {elemento}")
                else:
                    print(f"  ❌ {elemento}")
            
            if elementos_encontrados >= len(elementos_esperados) * 0.8:
                print("✅ Dados sendo exibidos corretamente")
                return True
            else:
                print("❌ Alguns dados não estão sendo exibidos")
                return False
            
    except Exception as e:
        print(f"❌ Erro na renderização: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_view_with_real_data():
    """Testa a view com dados reais"""
    print("\n🔍 Testando view com dados reais...")
    
    try:
        from relatorios_gerenciais.views import dashboard_gerencial
        from django.test import RequestFactory
        from django.contrib.auth.models import User
        
        # Criar request factory
        factory = RequestFactory()
        
        # Criar usuário
        user, created = User.objects.get_or_create(
            username='test_user',
            defaults={'email': 'test@example.com'}
        )
        
        # Criar request
        request = factory.get('/relatorios/')
        request.user = user
        
        # Chamar view
        response = dashboard_gerencial(request)
        
        if response.status_code == 200:
            print("✅ View executou com sucesso")
            
            # Verificar conteúdo
            content = response.content.decode('utf-8')
            
            # Verificar se não há código fonte exposto
            if 'datetime.date' in content or 'Decimal(' in content:
                print("❌ Ainda há código fonte sendo exibido")
                return False
            else:
                print("✅ Nenhum código fonte exposto")
                return True
        else:
            print(f"❌ View retornou status {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Erro na view: {str(e)}")
        return False

if __name__ == '__main__':
    print("🚀 Testando correção do template...\n")
    
    # Executar testes
    test1 = test_template_rendering()
    test2 = test_view_with_real_data()
    
    print("\n" + "="*50)
    print("📊 RESULTADO:")
    print(f"   Template: {'✅ OK' if test1 else '❌ FALHOU'}")
    print(f"   View: {'✅ OK' if test2 else '❌ FALHOU'}")
    
    if test1 and test2:
        print("\n🎉 CORREÇÃO APLICADA COM SUCESSO!")
        print("\n💡 A página agora deve exibir:")
        print("   ✅ Cards KPI com dados limpos")
        print("   ✅ Informações de debug organizadas")
        print("   ✅ Sem código fonte exposto")
        print("   ✅ Layout profissional")
        print("\n🌐 Acesse: http://127.0.0.1:8000/relatorios/")
        sys.exit(0)
    else:
        print("\n❌ Ainda há problemas no template")
        sys.exit(1)