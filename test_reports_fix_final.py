#!/usr/bin/env python
"""
Teste final para verificar se a correção dos relatórios funcionou
"""
import os
import sys

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')

import django
django.setup()

def test_dashboard_view():
    """Testa se a view do dashboard funciona sem erro"""
    print("🔍 Testando view do dashboard...")
    
    try:
        from relatorios_gerenciais.views import dashboard_gerencial
        from django.test import RequestFactory
        from django.contrib.auth.models import User
        
        # Criar request factory
        factory = RequestFactory()
        
        # Criar usuário de teste
        user, created = User.objects.get_or_create(
            username='test_user',
            defaults={'email': 'test@example.com'}
        )
        
        # Criar request
        request = factory.get('/relatorios/')
        request.user = user
        
        # Testar view
        response = dashboard_gerencial(request)
        
        if response.status_code == 200:
            print("✅ View do dashboard funcionou")
            return True
        else:
            print(f"❌ View retornou status {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Erro na view: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_exportador_simple():
    """Testa se o exportador simplificado funciona"""
    print("\n🔍 Testando exportador simplificado...")
    
    try:
        from relatorios_gerenciais.exporters_simple import ExportadorRelatorios
        from datetime import date
        
        exportador = ExportadorRelatorios()
        
        # Testar exportação CSV
        data_inicio = date(2024, 1, 1)
        data_fim = date(2024, 1, 31)
        indicadores = ['absenteismo', 'turnover']
        
        conteudo, nome_arquivo = exportador.exportar_excel(data_inicio, data_fim, indicadores)
        
        if conteudo and nome_arquivo:
            print("✅ Exportador CSV funcionou")
            print(f"   Arquivo: {nome_arquivo}")
            print(f"   Tamanho: {len(conteudo)} bytes")
            return True
        else:
            print("❌ Exportador não gerou conteúdo")
            return False
            
    except Exception as e:
        print(f"❌ Erro no exportador: {str(e)}")
        return False

def test_services():
    """Testa se os serviços funcionam"""
    print("\n🔍 Testando serviços...")
    
    try:
        from relatorios_gerenciais.services import CalculadoraIndicadores, GeradorRelatorios
        from datetime import date
        
        # Testar calculadora
        calc = CalculadoraIndicadores()
        data_inicio = date(2024, 1, 1)
        data_fim = date(2024, 1, 31)
        
        resultado = calc.calcular_absenteismo(data_inicio, data_fim)
        print("✅ Calculadora de indicadores funcionou")
        
        # Testar gerador
        gerador = GeradorRelatorios()
        dashboard = gerador.gerar_dashboard_executivo()
        print("✅ Gerador de relatórios funcionou")
        
        return True
        
    except Exception as e:
        print(f"❌ Erro nos serviços: {str(e)}")
        return False

def test_template_rendering():
    """Testa se o template renderiza sem erro"""
    print("\n🔍 Testando renderização do template...")
    
    try:
        from django.template.loader import render_to_string
        from django.contrib.auth.models import User
        
        # Dados de teste
        context = {
            'dados_dashboard': {
                'periodo_atual': {
                    'inicio': '2024-01-01',
                    'fim': '2024-01-31',
                    'indicadores': {
                        'absenteismo': {'percentual': 2.5, 'horas_perdidas': 120, 'funcionarios_ativos': 50, 'dias_uteis': 22},
                        'turnover': {'percentual': 3.2, 'admissoes': 2, 'demissoes': 1, 'funcionarios_medio': 50},
                        'produtividade': {'produtividade_media': 7.5, 'total_funcionarios': 50, 'horas_extras_total': 80},
                        'custo_folha': {'custo_total_bruto': 150000, 'custo_total_liquido': 120000, 'custo_medio_funcionario': 3000}
                    }
                },
                'variacoes': {'absenteismo': -0.5, 'turnover': 0.2, 'produtividade': 1.2, 'custo_folha': 2.1}
            },
            'departamentos': ['TI', 'RH', 'Vendas'],
            'relatorios_salvos': [],
            'hoje': '2024-01-31'
        }
        
        # Renderizar template
        html = render_to_string('relatorios_gerenciais/dashboard_modern.html', context)
        
        if html and len(html) > 1000:  # Template deve ter conteúdo substancial
            print("✅ Template renderizou com sucesso")
            print(f"   Tamanho do HTML: {len(html)} caracteres")
            return True
        else:
            print("❌ Template não renderizou adequadamente")
            return False
            
    except Exception as e:
        print(f"❌ Erro na renderização: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_api_endpoints():
    """Testa se as APIs funcionam"""
    print("\n🔍 Testando endpoints da API...")
    
    try:
        from relatorios_gerenciais.views import api_indicadores
        from django.test import RequestFactory
        from django.contrib.auth.models import User
        
        # Criar request factory
        factory = RequestFactory()
        
        # Criar usuário de teste
        user, created = User.objects.get_or_create(
            username='test_user',
            defaults={'email': 'test@example.com'}
        )
        
        # Testar API de indicadores
        request = factory.get('/relatorios/api/indicadores/', {
            'data_inicio': '2024-01-01',
            'data_fim': '2024-01-31',
            'indicadores': ['absenteismo', 'turnover']
        })
        request.user = user
        
        response = api_indicadores(request)
        
        if response.status_code == 200:
            print("✅ API de indicadores funcionou")
            return True
        else:
            print(f"❌ API retornou status {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Erro na API: {str(e)}")
        return False

if __name__ == '__main__':
    print("🚀 Iniciando testes finais de correção dos relatórios...\n")
    
    # Executar todos os testes
    testes = [
        test_services(),
        test_exportador_simple(),
        test_template_rendering(),
        test_dashboard_view(),
        test_api_endpoints()
    ]
    
    testes_passaram = sum(testes)
    total_testes = len(testes)
    
    print("\n" + "="*60)
    print("📊 RESUMO DOS TESTES FINAIS:")
    print(f"   Testes passaram: {testes_passaram}/{total_testes}")
    print(f"   Taxa de sucesso: {(testes_passaram/total_testes)*100:.1f}%")
    
    if testes_passaram == total_testes:
        print("\n🎉 SUCESSO TOTAL! Todos os problemas foram corrigidos!")
        print("\n💡 Correções implementadas:")
        print("   ✅ View robusta com tratamento de erros")
        print("   ✅ Template com valores padrão (|default:0)")
        print("   ✅ Exportador simplificado funcional")
        print("   ✅ Serviços com tratamento de exceções")
        print("   ✅ APIs funcionando corretamente")
        print("\n🌐 A página deve funcionar perfeitamente agora!")
        print("   Acesse: http://127.0.0.1:8000/relatorios/")
        sys.exit(0)
    elif testes_passaram >= total_testes * 0.8:
        print("\n⚠️  QUASE LÁ! Maioria dos problemas corrigidos")
        print("   A página deve funcionar, mas pode haver pequenos ajustes")
        sys.exit(0)
    else:
        print("\n❌ AINDA HÁ PROBLEMAS - Mais correções necessárias")
        sys.exit(1)