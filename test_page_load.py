#!/usr/bin/env python3
"""
Teste simples para verificar se a página carrega sem erros
"""

import subprocess
import time
import requests
import sys

def test_server_start():
    """Testa se o servidor Django inicia corretamente"""
    
    print("🚀 Testando inicialização do servidor Django...")
    
    try:
        # Tentar iniciar o servidor em background
        process = subprocess.Popen(
            ['python', 'manage.py', 'runserver', '127.0.0.1:8001', '--noreload'],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        # Aguardar o servidor inicializar
        print("⏳ Aguardando servidor inicializar...")
        time.sleep(5)
        
        # Verificar se o processo ainda está rodando
        if process.poll() is None:
            print("✅ Servidor Django iniciado com sucesso!")
            
            # Tentar acessar a página
            try:
                print("🌐 Testando acesso à página de férias...")
                response = requests.get('http://127.0.0.1:8001/ferias/solicitacoes/', timeout=10)
                
                if response.status_code == 200:
                    print("✅ Página carregada com sucesso!")
                    print(f"📊 Status: {response.status_code}")
                    print(f"📄 Tamanho da resposta: {len(response.content)} bytes")
                    
                    # Verificar se contém elementos esperados
                    content = response.text
                    modern_elements = [
                        'Solicitações de Férias',
                        'stat-card',
                        'filters-section',
                        'requests-table',
                        'glassmorphism'
                    ]
                    
                    found = sum(1 for element in modern_elements if element in content)
                    print(f"🎨 Elementos modernos encontrados: {found}/{len(modern_elements)}")
                    
                    if found >= 3:
                        print("🎉 Design moderno carregado com sucesso!")
                        return True
                    else:
                        print("⚠️  Alguns elementos modernos podem não estar carregando")
                        return False
                        
                else:
                    print(f"❌ Erro HTTP: {response.status_code}")
                    return False
                    
            except requests.exceptions.RequestException as e:
                print(f"❌ Erro ao acessar a página: {e}")
                return False
                
        else:
            # Servidor falhou ao iniciar
            stdout, stderr = process.communicate()
            print("❌ Servidor falhou ao inicializar")
            print(f"Stdout: {stdout}")
            print(f"Stderr: {stderr}")
            return False
            
    except Exception as e:
        print(f"❌ Erro ao iniciar servidor: {e}")
        return False
        
    finally:
        # Finalizar o processo do servidor
        try:
            process.terminate()
            process.wait(timeout=5)
            print("🛑 Servidor finalizado")
        except:
            try:
                process.kill()
            except:
                pass

def main():
    """Função principal"""
    
    print("🧪 Teste de Carregamento da Página Modernizada")
    print("=" * 55)
    
    # Verificar se manage.py existe
    import os
    if not os.path.exists('manage.py'):
        print("❌ manage.py não encontrado!")
        print("   Execute este teste na raiz do projeto Django")
        return
    
    success = test_server_start()
    
    print("\n" + "=" * 55)
    
    if success:
        print("🎉 SUCESSO! Página modernizada funcionando!")
        print("\n📋 Resumo:")
        print("   ✅ Servidor Django iniciado")
        print("   ✅ Página carregada sem erros")
        print("   ✅ Design moderno aplicado")
        print("   ✅ Template Django válido")
        print("\n🌐 Acesse manualmente:")
        print("   python manage.py runserver")
        print("   http://127.0.0.1:8000/ferias/solicitacoes/")
    else:
        print("⚠️  Problemas detectados no carregamento")
        print("\n🔧 Possíveis soluções:")
        print("   1. Verificar se todas as dependências estão instaladas")
        print("   2. Executar: python manage.py migrate")
        print("   3. Verificar configurações do Django")
        print("   4. Verificar se a URL está configurada corretamente")

if __name__ == '__main__':
    main()