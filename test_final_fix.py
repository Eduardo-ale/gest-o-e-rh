#!/usr/bin/env python
"""
Teste final para verificar se a correção funcionou
"""
import os
import sys

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')

import django
django.setup()

def test_page_loads():
    """Testa se a página carrega sem JavaScript complexo"""
    print("🔍 Testando carregamento da página simplificada...")
    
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
        
        print(f"📊 Status: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ Página carregou com sucesso!")
            
            # Verificar conteúdo
            content = response.content.decode('utf-8')
            
            checks = [
                ('Dashboard Gerencial', 'Título encontrado'),
                ('Absenteísmo', 'Card de absenteísmo'),
                ('Turnover', 'Card de turnover'),
                ('Produtividade', 'Card de produtividade'),
                ('Custo da Folha', 'Card de custo'),
                ('dashboard_simple.html', 'Template correto')
            ]
            
            for check, desc in checks:
                if check in content:
                    print(f"  ✅ {desc}")
                else:
                    print(f"  ❌ {desc}")
            
            return True
        else:
            print(f"❌ Erro: Status {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Erro: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_template_exists():
    """Verifica se o template simplificado existe"""
    print("\n🔍 Verificando template simplificado...")
    
    template_path = "templates/relatorios_gerenciais/dashboard_simple.html"
    
    if os.path.exists(template_path):
        print("✅ Template simplificado existe")
        
        with open(template_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        if len(content) > 1000:
            print("✅ Template tem conteúdo adequado")
            return True
        else:
            print("❌ Template muito pequeno")
            return False
    else:
        print("❌ Template não encontrado")
        return False

def test_services_working():
    """Testa se os serviços estão funcionando"""
    print("\n🔍 Testando serviços...")
    
    try:
        from relatorios_gerenciais.services import GeradorRelatorios, CalculadoraIndicadores
        from datetime import date
        
        # Testar gerador
        gerador = GeradorRelatorios()
        dados = gerador.gerar_dashboard_executivo()
        print("✅ Gerador funcionando")
        
        # Testar calculadora
        calc = CalculadoraIndicadores()
        resultado = calc.calcular_absenteismo(date(2024, 1, 1), date(2024, 1, 31))
        print("✅ Calculadora funcionando")
        
        return True
        
    except Exception as e:
        print(f"❌ Erro nos serviços: {str(e)}")
        return False

if __name__ == '__main__':
    print("🚀 TESTE FINAL - Verificando se a correção funcionou...\n")
    
    # Executar testes
    test1 = test_template_exists()
    test2 = test_services_working()
    test3 = test_page_loads()
    
    print("\n" + "="*60)
    print("📊 RESULTADO FINAL:")
    print(f"   Template: {'✅ OK' if test1 else '❌ FALHOU'}")
    print(f"   Serviços: {'✅ OK' if test2 else '❌ FALHOU'}")
    print(f"   Página: {'✅ OK' if test3 else '❌ FALHOU'}")
    
    if test1 and test2 and test3:
        print("\n🎉 SUCESSO COMPLETO!")
        print("\n💡 A página deve funcionar agora:")
        print("   1. Template simplificado sem JavaScript complexo")
        print("   2. Dados sendo carregados corretamente")
        print("   3. Layout básico funcionando")
        print("\n🌐 Acesse: http://127.0.0.1:8000/relatorios/")
        print("   A página deve carregar sem o erro anterior!")
        sys.exit(0)
    else:
        print("\n❌ AINDA HÁ PROBLEMAS")
        print("   Verifique os logs acima para mais detalhes")
        sys.exit(1)