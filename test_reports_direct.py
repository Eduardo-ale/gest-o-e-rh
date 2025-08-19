#!/usr/bin/env python
"""
Teste direto para verificar se a página de relatórios carrega
"""
import os
import sys

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')

import django
django.setup()

def test_direct_access():
    """Testa acesso direto à página"""
    print("🔍 Testando acesso direto à página de relatórios...")
    
    try:
        from django.test import Client
        from django.contrib.auth.models import User
        
        # Criar cliente
        client = Client()
        
        # Criar usuário se não existir
        user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@example.com',
                'is_staff': True,
                'is_superuser': True
            }
        )
        
        if created:
            user.set_password('admin123')
            user.save()
            print("✅ Usuário admin criado")
        
        # Fazer login
        login_success = client.login(username='admin', password='admin123')
        
        if not login_success:
            print("❌ Falha no login")
            return False
        
        print("✅ Login realizado com sucesso")
        
        # Testar acesso à página
        response = client.get('/relatorios/')
        
        print(f"📊 Status da resposta: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ Página carregou com sucesso!")
            
            # Verificar se o conteúdo está presente
            content = response.content.decode('utf-8')
            
            if 'Dashboard Gerencial' in content:
                print("✅ Conteúdo do dashboard encontrado")
            else:
                print("⚠️  Conteúdo do dashboard não encontrado")
            
            if 'erro' in content.lower():
                print("⚠️  Possível erro no conteúdo")
            
            return True
            
        elif response.status_code == 302:
            print(f"🔄 Redirecionamento para: {response.get('Location', 'N/A')}")
            return False
            
        else:
            print(f"❌ Erro HTTP {response.status_code}")
            
            # Tentar obter detalhes do erro
            try:
                content = response.content.decode('utf-8')
                if content:
                    print("📄 Conteúdo da resposta:")
                    print(content[:500] + "..." if len(content) > 500 else content)
            except:
                pass
            
            return False
            
    except Exception as e:
        print(f"❌ Erro durante o teste: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_view_directly():
    """Testa a view diretamente"""
    print("\n🔍 Testando view diretamente...")
    
    try:
        from relatorios_gerenciais.views import dashboard_gerencial
        from django.test import RequestFactory
        from django.contrib.auth.models import User
        
        # Criar request factory
        factory = RequestFactory()
        
        # Criar usuário
        user = User.objects.get(username='admin')
        
        # Criar request
        request = factory.get('/relatorios/')
        request.user = user
        
        # Chamar view
        response = dashboard_gerencial(request)
        
        print(f"📊 Status da view: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ View executou com sucesso!")
            return True
        else:
            print(f"❌ View retornou status {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Erro na view: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_services_directly():
    """Testa os serviços diretamente"""
    print("\n🔍 Testando serviços diretamente...")
    
    try:
        from relatorios_gerenciais.services import GeradorRelatorios
        
        gerador = GeradorRelatorios()
        
        # Testar geração do dashboard
        dados = gerador.gerar_dashboard_executivo()
        
        print("✅ Gerador de relatórios funcionou")
        print(f"📊 Dados gerados: {type(dados)}")
        
        if isinstance(dados, dict):
            print(f"🔑 Chaves: {list(dados.keys())}")
        
        return True
        
    except Exception as e:
        print(f"❌ Erro nos serviços: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    print("🚀 Iniciando teste direto da página de relatórios...\n")
    
    # Executar testes
    test1 = test_services_directly()
    test2 = test_view_directly()
    test3 = test_direct_access()
    
    print("\n" + "="*50)
    print("📊 RESUMO DOS TESTES:")
    print(f"   Serviços: {'✅ OK' if test1 else '❌ FALHOU'}")
    print(f"   View: {'✅ OK' if test2 else '❌ FALHOU'}")
    print(f"   Acesso HTTP: {'✅ OK' if test3 else '❌ FALHOU'}")
    
    if test1 and test2 and test3:
        print("\n🎉 SUCESSO! Página deve funcionar corretamente!")
    else:
        print("\n⚠️  Há problemas que precisam ser investigados.")
    
    print("\n💡 Tente acessar: http://127.0.0.1:8000/relatorios/")
    print("   Se ainda houver erro, verifique o console do navegador.")