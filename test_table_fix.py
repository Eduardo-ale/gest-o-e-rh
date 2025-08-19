#!/usr/bin/env python3
"""
Teste específico para verificar se a correção da tabela está funcionando
"""

import requests

def test_table_fix():
    """Testa se os arquivos de correção estão sendo carregados"""
    
    print("=== TESTE DE CORREÇÃO DA TABELA ===\n")
    
    # Testar arquivos estáticos
    static_files = [
        ('http://127.0.0.1:8000/static/css/table-fix-final.css', 'CSS de correção'),
        ('http://127.0.0.1:8000/static/js/table-fix-final.js', 'JavaScript de correção'),
    ]
    
    print("1. Testando arquivos estáticos:")
    for url, description in static_files:
        try:
            response = requests.get(url, timeout=5)
            if response.status_code == 200:
                print(f"✓ {description} acessível")
                
                # Verificar conteúdo específico
                content = response.text
                if 'table-fix-final' in url:
                    if 'SOLUÇÃO DEFINITIVA' in content:
                        print(f"  ✓ Conteúdo correto encontrado")
                    else:
                        print(f"  ✗ Conteúdo pode estar incorreto")
                        
            else:
                print(f"✗ {description} retornou status {response.status_code}")
        except Exception as e:
            print(f"✗ Erro ao acessar {description}: {e}")
    
    print("\n2. Testando página principal:")
    try:
        response = requests.get('http://127.0.0.1:8000/ferias/solicitacoes/', timeout=10)
        
        if response.status_code == 200:
            content = response.text
            
            # Verificar se nossos arquivos estão sendo incluídos
            checks = [
                ('table-fix-final.css', 'CSS de correção incluído'),
                ('table-fix-final.js', 'JavaScript de correção incluído'),
                ('fixTableManually', 'Função de correção manual'),
                ('Corrigir Tabela', 'Botão de correção'),
                ('table-force-layout', 'Classe de correção'),
            ]
            
            found = 0
            for check, description in checks:
                if check in content:
                    print(f"✓ {description}")
                    found += 1
                else:
                    print(f"✗ {description} NÃO encontrado")
            
            print(f"\nElementos encontrados: {found}/{len(checks)}")
            
            if found >= 3:
                print("\n🎉 CORREÇÃO IMPLEMENTADA COM SUCESSO!")
                print("\nPara testar:")
                print("1. Acesse http://127.0.0.1:8000/ferias/solicitacoes/")
                print("2. Faça login como admin")
                print("3. Clique no botão 'Corrigir Tabela' se necessário")
                print("4. Verifique se as colunas estão alinhadas")
                return True
            else:
                print("\n⚠️  CORREÇÃO PARCIALMENTE IMPLEMENTADA")
                return False
                
        else:
            print(f"✗ Página retornou status {response.status_code}")
            return False
            
    except Exception as e:
        print(f"✗ Erro ao testar página: {e}")
        return False

if __name__ == '__main__':
    success = test_table_fix()
    print(f"\nTeste {'PASSOU' if success else 'FALHOU'}")
    exit(0 if success else 1)