#!/usr/bin/env python
"""
Teste simples para verificar se a página carrega sem código fonte
"""
import os
import sys

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')

import django
django.setup()

def test_page_loads_clean():
    """Testa se a página carrega sem mostrar código fonte"""
    print("🔍 Testando se a página carrega limpa...")
    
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
            print("✅ Página carregou com sucesso")
            
            # Verificar conteúdo
            content = response.content.decode('utf-8')
            
            # Verificar se há código fonte exposto
            codigo_fonte_problemas = [
                'datetime.date(',
                'Decimal(',
                "'percentual':",
                "'indicadores':",
                "'periodo_atual':",
                'pprint',
                '{{',
                '}}'
            ]
            
            problemas_encontrados = []
            for problema in codigo_fonte_problemas:
                if problema in content:
                    problemas_encontrados.append(problema)
            
            if problemas_encontrados:
                print("❌ Código fonte ainda sendo exibido:")
                for problema in problemas_encontrados:
                    print(f"  - {problema}")
                    
                # Mostrar trecho problemático
                for problema in problemas_encontrados[:2]:  # Mostrar apenas os 2 primeiros
                    index = content.find(problema)
                    if index != -1:
                        start = max(0, index - 50)
                        end = min(len(content), index + 100)
                        trecho = content[start:end].replace('\n', ' ')
                        print(f"    Trecho: ...{trecho}...")
                        break
                
                return False
            else:
                print("✅ Nenhum código fonte exposto")
                
                # Verificar se elementos básicos estão presentes
                elementos_basicos = [
                    'Dashboard Gerencial',
                    'Absenteísmo',
                    'Turnover',
                    'Produtividade',
                    'Custo da Folha'
                ]
                
                elementos_ok = 0
                for elemento in elementos_basicos:
                    if elemento in content:
                        elementos_ok += 1
                        print(f"  ✅ {elemento}")
                    else:
                        print(f"  ❌ {elemento}")
                
                if elementos_ok >= 4:  # Pelo menos 4 dos 5 elementos
                    print("✅ Elementos básicos presentes")
                    return True
                else:
                    print("❌ Elementos básicos faltando")
                    return False
        else:
            print(f"❌ Página retornou status {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Erro: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    print("🚀 Testando se a página carrega sem código fonte...\n")
    
    resultado = test_page_loads_clean()
    
    print("\n" + "="*50)
    if resultado:
        print("🎉 SUCESSO! Página carrega limpa!")
        print("\n💡 A página agora deve exibir:")
        print("   ✅ Dashboard com layout limpo")
        print("   ✅ Cards KPI organizados")
        print("   ✅ Sem código fonte exposto")
        print("   ✅ Informações de debug organizadas")
        print("\n🌐 Acesse: http://127.0.0.1:8000/relatorios/")
        print("   A página deve estar funcionando perfeitamente!")
    else:
        print("❌ AINDA HÁ PROBLEMAS")
        print("   Verifique os detalhes acima")
    
    sys.exit(0 if resultado else 1)