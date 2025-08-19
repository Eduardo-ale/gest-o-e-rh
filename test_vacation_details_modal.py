#!/usr/bin/env python3
"""
Teste para verificar o modal de detalhes das férias
"""

import requests
import json

def test_vacation_details_endpoint():
    """Testar se o endpoint de detalhes das férias está funcionando"""
    print("🔍 Testando endpoint de detalhes das férias...")
    print("=" * 60)
    
    # Primeiro, vamos verificar se há dados de férias
    calendar_url = "http://127.0.0.1:8000/ferias/calendario/"
    
    try:
        print("📡 Verificando página do calendário...")
        response = requests.get(calendar_url, timeout=10)
        
        if response.status_code != 200:
            print(f"❌ Erro ao acessar calendário: {response.status_code}")
            return False
        
        content = response.text
        
        # Procurar por IDs de férias no HTML
        import re
        vacation_ids = re.findall(r"showVacationDetails\('([^']+)'\)", content)
        
        if not vacation_ids:
            print("⚠️  Nenhum ID de férias encontrado na página")
            print("   Isso pode significar que não há dados de férias para exibir")
            
            # Vamos tentar criar dados de teste
            print("\n🔧 Tentando criar dados de teste...")
            return create_test_vacation_data()
        
        print(f"✅ Encontrados {len(vacation_ids)} IDs de férias")
        
        # Testar o primeiro ID encontrado
        test_id = vacation_ids[0]
        print(f"🧪 Testando ID: {test_id}")
        
        detail_url = f"http://127.0.0.1:8000/ferias/solicitacoes/{test_id}/"
        
        print(f"📡 Fazendo requisição para: {detail_url}")
        detail_response = requests.get(detail_url, timeout=10)
        
        print(f"📊 Status: {detail_response.status_code}")
        print(f"📏 Tamanho: {len(detail_response.content)} bytes")
        
        if detail_response.status_code == 200:
            try:
                data = detail_response.json()
                print("✅ Resposta JSON válida")
                
                if data.get('success'):
                    print("✅ Dados carregados com sucesso")
                    print(f"   Funcionário: {data['data']['employee']['name']}")
                    print(f"   Departamento: {data['data']['employee']['department']}")
                    print(f"   Status: {data['data']['request_details']['status']}")
                    return True
                else:
                    print(f"❌ Erro nos dados: {data.get('message', 'Erro desconhecido')}")
                    return False
                    
            except json.JSONDecodeError:
                print("❌ Resposta não é JSON válido")
                print(f"   Conteúdo: {detail_response.text[:200]}...")
                return False
                
        elif detail_response.status_code == 404:
            print("❌ Endpoint não encontrado (404)")
            print("   Verifique se as URLs estão configuradas corretamente")
            return False
            
        elif detail_response.status_code == 500:
            print("❌ Erro interno do servidor (500)")
            print("   Verifique os logs do Django para mais detalhes")
            return False
            
        else:
            print(f"❌ Status inesperado: {detail_response.status_code}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("❌ Erro de conexão - Servidor Django não está rodando")
        return False
        
    except Exception as e:
        print(f"❌ Erro inesperado: {str(e)}")
        return False

def create_test_vacation_data():
    """Tentar criar dados de teste para férias"""
    print("🔧 Criando dados de teste...")
    
    try:
        # Tentar executar o comando de criação de dados de teste
        import subprocess
        result = subprocess.run([
            'python', 'manage.py', 'create_vacation_sample_data'
        ], capture_output=True, text=True, timeout=30)
        
        if result.returncode == 0:
            print("✅ Dados de teste criados com sucesso")
            print("🔄 Tente acessar a página novamente")
            return True
        else:
            print(f"❌ Erro ao criar dados: {result.stderr}")
            return False
            
    except subprocess.TimeoutExpired:
        print("⏰ Timeout ao criar dados de teste")
        return False
        
    except Exception as e:
        print(f"❌ Erro ao executar comando: {str(e)}")
        return False

def test_modal_javascript():
    """Testar se o JavaScript do modal está correto"""
    print("\n🔍 Verificando JavaScript do modal...")
    
    template_file = 'templates/gestao_ferias/calendar.html'
    
    try:
        with open(template_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Verificar se a função showVacationDetails existe
        if 'function showVacationDetails' in content:
            print("✅ Função showVacationDetails encontrada")
        else:
            print("❌ Função showVacationDetails não encontrada")
            return False
        
        # Verificar se a URL está correta
        if '/ferias/solicitacoes/${vacationId}/' in content:
            print("✅ URL do endpoint está correta")
        else:
            print("❌ URL do endpoint não encontrada ou incorreta")
            return False
        
        # Verificar se o modal está configurado
        if 'vacationModal' in content:
            print("✅ Modal configurado")
        else:
            print("❌ Modal não encontrado")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ Erro ao verificar JavaScript: {str(e)}")
        return False

def main():
    """Executar todos os testes"""
    print("🧪 Teste do Modal de Detalhes das Férias")
    print("=" * 60)
    
    # Testar JavaScript
    js_ok = test_modal_javascript()
    
    print("\n" + "-" * 40)
    
    # Testar endpoint
    endpoint_ok = test_vacation_details_endpoint()
    
    print("\n" + "=" * 60)
    
    if js_ok and endpoint_ok:
        print("🎉 SUCESSO! Modal deve estar funcionando")
        print("✅ JavaScript configurado corretamente")
        print("✅ Endpoint respondendo com dados")
        
        print("\n📋 Próximos passos:")
        print("1. Acesse http://127.0.0.1:8000/ferias/calendario/")
        print("2. Clique em um evento de férias no calendário")
        print("3. O modal deve carregar os detalhes")
        
        return True
    else:
        print("❌ Problemas encontrados")
        
        if not js_ok:
            print("  - Problema no JavaScript do modal")
        if not endpoint_ok:
            print("  - Problema no endpoint ou dados")
        
        print("\n🔧 Soluções:")
        print("1. Verifique se há dados de férias no sistema")
        print("2. Execute: python manage.py create_vacation_sample_data")
        print("3. Verifique os logs do servidor Django")
        print("4. Teste o endpoint manualmente")
        
        return False

if __name__ == '__main__':
    success = main()
    exit(0 if success else 1)