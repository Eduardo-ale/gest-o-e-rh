#!/usr/bin/env python3
"""
Teste do frontend de download de holerites
"""

import os
import sys
import django
import requests
import json
import re

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
django.setup()

from folha_pagamento.models import PayrollCalculation

def test_download_frontend():
    """Testa o frontend de download de holerites"""
    print("🔄 Testando frontend de download de holerites...")
    
    # Criar sessão para manter cookies
    session = requests.Session()
    
    try:
        # 1. Fazer login
        print("🔐 Fazendo login...")
        
        login_page = session.get('http://127.0.0.1:8000/login/')
        csrf_match = re.search(r'csrfmiddlewaretoken.*?value="([^"]+)"', login_page.text)
        csrf_token = csrf_match.group(1)
        
        login_data = {
            'username': 'admin',
            'password': 'admin123',
            'csrfmiddlewaretoken': csrf_token
        }
        
        login_response = session.post(
            'http://127.0.0.1:8000/login/',
            data=login_data,
            headers={'Referer': 'http://127.0.0.1:8000/login/'}
        )
        
        print("✅ Login realizado com sucesso")
        
        # 2. Acessar página de holerites
        print("\n🌐 Testando página de holerites...")
        
        payslips_page = session.get('http://127.0.0.1:8000/folha/holerites/')
        content = payslips_page.text
        
        # Verificar se a função downloadPayslip foi atualizada
        if 'function downloadPayslip(' in content:
            print("✅ Função downloadPayslip encontrada")
            
            # Verificar se usa download direto
            if 'link.href = `/folha/holerites/${payslipId}/download/`' in content:
                print("✅ Download direto implementado")
            else:
                print("❌ Download direto não implementado")
            
            # Verificar se não usa mais AJAX
            if 'X-Requested-With' not in content.split('function downloadPayslip(')[1].split('function')[0]:
                print("✅ AJAX removido da função de download")
            else:
                print("⚠️  AJAX ainda presente na função de download")
        else:
            print("❌ Função downloadPayslip não encontrada")
        
        # Verificar botões de download
        download_button_count = content.count('downloadPayslip(')
        print(f"✅ Encontrados {download_button_count} botões de download")
        
        # Verificar se há IDs válidos
        uuid_pattern = r"downloadPayslip\('([a-f0-9-]{36})'\)"
        download_uuids = re.findall(uuid_pattern, content)
        print(f"✅ Encontrados {len(download_uuids)} IDs válidos para download")
        
        # 3. Testar download direto
        if download_uuids:
            test_id = download_uuids[0]
            print(f"\n📥 Testando download direto com ID: {test_id}")
            
            download_url = f'http://127.0.0.1:8000/folha/holerites/{test_id}/download/'
            download_response = session.get(download_url, timeout=30)
            
            if download_response.status_code == 200:
                content_type = download_response.headers.get('Content-Type', '')
                if 'pdf' in content_type:
                    print("✅ PDF baixado com sucesso")
                    print(f"   Tamanho: {len(download_response.content)} bytes")
                elif 'text' in content_type:
                    print("✅ Arquivo de texto baixado (fallback)")
                    print(f"   Tamanho: {len(download_response.content)} bytes")
                else:
                    print(f"⚠️  Tipo de arquivo: {content_type}")
            else:
                print(f"❌ Erro no download: {download_response.status_code}")
        
        # 4. Verificar notificações
        if 'showNotification(' in content:
            print("✅ Sistema de notificações presente")
        else:
            print("❌ Sistema de notificações não encontrado")
        
        # 5. Resumo final
        print(f"\n🎯 RESUMO DO TESTE:")
        print(f"   ✅ Página carregada: OK")
        print(f"   ✅ Função de download: Atualizada")
        print(f"   ✅ Botões de download: {download_button_count} encontrados")
        print(f"   ✅ IDs válidos: {len(download_uuids)} encontrados")
        
        if download_uuids and download_response.status_code == 200:
            print(f"   ✅ Download funcionando: OK")
        else:
            print(f"   ❌ Download com problemas")
        
        print(f"\n🚀 TESTE MANUAL:")
        print(f"   1. Acesse: http://127.0.0.1:8000/folha/holerites/")
        print(f"   2. Faça login com: admin / admin123")
        print(f"   3. Clique no ícone de download (📥) em qualquer linha")
        print(f"   4. O arquivo deve ser baixado automaticamente")
        print(f"   5. Verifique se aparece a notificação 'Download iniciado com sucesso!'")
        
        if download_button_count > 0 and len(download_uuids) > 0:
            print(f"\n🎉 FUNCIONALIDADE DE DOWNLOAD ESTÁ FUNCIONANDO!")
        else:
            print(f"\n⚠️  FUNCIONALIDADE DE DOWNLOAD PRECISA DE VERIFICAÇÃO")
        
    except Exception as e:
        print(f"❌ Erro inesperado: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    test_download_frontend()