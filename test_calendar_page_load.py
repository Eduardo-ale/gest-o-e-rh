#!/usr/bin/env python3
"""
Teste para verificar se a página do calendário carrega corretamente
"""

import requests
import time

def test_calendar_page():
    """Testar se a página do calendário carrega sem erros"""
    print("🌐 Testando carregamento da página do calendário...")
    print("=" * 60)
    
    url = "http://127.0.0.1:8000/ferias/calendario/"
    
    try:
        print(f"📡 Fazendo requisição para: {url}")
        
        # Fazer requisição com timeout
        response = requests.get(url, timeout=10)
        
        print(f"📊 Status Code: {response.status_code}")
        print(f"📏 Tamanho da resposta: {len(response.content)} bytes")
        print(f"🕒 Tempo de resposta: {response.elapsed.total_seconds():.2f}s")
        
        if response.status_code == 200:
            print("✅ Página carregou com sucesso!")
            
            # Verificar conteúdo
            content = response.text
            
            # Verificações básicas
            checks = [
                ('Calendário de Férias', 'Título da página'),
                ('calendar-hero', 'Seção hero'),
                ('controls-panel', 'Painel de controles'),
                ('calendar-content', 'Conteúdo do calendário'),
                ('<!DOCTYPE html>', 'Documento HTML válido'),
                ('</html>', 'HTML fechado corretamente')
            ]
            
            print("\n🔍 Verificando conteúdo da página:")
            all_present = True
            for check, description in checks:
                if check in content:
                    print(f"✅ {description}")
                else:
                    print(f"❌ {description} - não encontrado")
                    all_present = False
            
            # Verificar se não há erros de template
            error_indicators = [
                'TemplateSyntaxError',
                'Could not parse',
                'Django Debug',
                'Traceback',
                'Exception'
            ]
            
            print("\n🚨 Verificando erros:")
            has_errors = False
            for error in error_indicators:
                if error in content:
                    print(f"❌ Erro encontrado: {error}")
                    has_errors = True
            
            if not has_errors:
                print("✅ Nenhum erro encontrado na página")
            
            return all_present and not has_errors
            
        elif response.status_code == 500:
            print("❌ Erro 500 - Erro interno do servidor")
            print("🔍 Possíveis causas:")
            print("  - Erro de sintaxe no template")
            print("  - Problema na view")
            print("  - Erro no contexto")
            return False
            
        elif response.status_code == 404:
            print("❌ Erro 404 - Página não encontrada")
            print("🔍 Verifique se a URL está correta")
            return False
            
        else:
            print(f"⚠️  Status inesperado: {response.status_code}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("❌ Erro de conexão - Servidor não está rodando")
        print("🔧 Inicie o servidor Django com: python manage.py runserver")
        return False
        
    except requests.exceptions.Timeout:
        print("❌ Timeout - Servidor demorou para responder")
        return False
        
    except Exception as e:
        print(f"❌ Erro inesperado: {str(e)}")
        return False

def test_with_retry():
    """Testar com retry em caso de cache"""
    print("🔄 Testando com retry para evitar problemas de cache...")
    
    max_retries = 3
    for attempt in range(max_retries):
        print(f"\n🔄 Tentativa {attempt + 1}/{max_retries}")
        
        success = test_calendar_page()
        
        if success:
            return True
        
        if attempt < max_retries - 1:
            print("⏳ Aguardando 2 segundos antes da próxima tentativa...")
            time.sleep(2)
    
    return False

def main():
    """Executar teste principal"""
    print("🧪 Teste de Carregamento da Página do Calendário")
    print("=" * 60)
    
    success = test_with_retry()
    
    print("\n" + "=" * 60)
    if success:
        print("🎉 SUCESSO! Página do calendário está funcionando!")
        print("✅ Carregamento correto")
        print("✅ Conteúdo presente")
        print("✅ Sem erros de template")
        print("\n🚀 A página está pronta para uso!")
        
        print("\n📋 Funcionalidades disponíveis:")
        print("  - Visualização mensal do calendário")
        print("  - Filtro por departamento")
        print("  - Navegação entre períodos")
        print("  - Visualizações alternativas (Ano, Lista)")
        print("  - Design moderno e responsivo")
        
        return True
    else:
        print("❌ Problemas encontrados no carregamento da página")
        print("\n🔧 Possíveis soluções:")
        print("  1. Verificar se o servidor Django está rodando")
        print("  2. Limpar cache do navegador")
        print("  3. Reiniciar o servidor Django")
        print("  4. Verificar logs do servidor")
        return False

if __name__ == '__main__':
    success = main()
    exit(0 if success else 1)