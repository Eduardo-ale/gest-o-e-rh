#!/usr/bin/env python3
"""
Teste da funcionalidade de download de holerites em PDF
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

def test_payslip_download():
    """Testa a funcionalidade de download de holerites"""
    print("🔄 Testando funcionalidade de download de holerites...")
    
    # Criar sessão para manter cookies
    session = requests.Session()
    
    try:
        # 1. Fazer login
        print("🔐 Fazendo login...")
        
        login_page = session.get('http://127.0.0.1:8000/login/')
        if login_page.status_code != 200:
            print(f"❌ Erro ao acessar página de login: {login_page.status_code}")
            return
        
        # Extrair CSRF token
        csrf_match = re.search(r'csrfmiddlewaretoken.*?value="([^"]+)"', login_page.text)
        if not csrf_match:
            print("❌ Token CSRF não encontrado")
            return
        
        csrf_token = csrf_match.group(1)
        
        # Fazer login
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
        
        if login_response.status_code != 200 or 'login' in login_response.url:
            print(f"❌ Erro no login")
            return
        
        print("✅ Login realizado com sucesso")
        
        # 2. Pegar um cálculo aprovado para teste
        calculation = PayrollCalculation.objects.filter(
            status__in=['aprovado', 'pago']
        ).first()
        
        if not calculation:
            print("❌ Nenhum cálculo aprovado encontrado para teste")
            return
        
        print(f"✅ Testando download para: {calculation.employee.full_name}")
        print(f"   ID: {calculation.id}")
        print(f"   Status: {calculation.status}")
        
        # 3. Testar download direto (não AJAX)
        print("\n📥 Testando download direto...")
        
        download_url = f'http://127.0.0.1:8000/folha/holerites/{calculation.id}/download/'
        download_response = session.get(download_url, timeout=30)
        
        print(f"📊 Status da resposta: {download_response.status_code}")
        print(f"📊 Content-Type: {download_response.headers.get('Content-Type', 'N/A')}")
        print(f"📊 Content-Length: {download_response.headers.get('Content-Length', 'N/A')} bytes")
        
        if download_response.status_code == 200:
            content_type = download_response.headers.get('Content-Type', '')
            
            if 'application/pdf' in content_type:
                print("✅ PDF gerado com sucesso!")
                print(f"   Tamanho: {len(download_response.content)} bytes")
                
                # Verificar se é um PDF válido
                if download_response.content.startswith(b'%PDF'):
                    print("✅ Arquivo PDF válido")
                else:
                    print("⚠️  Conteúdo não parece ser um PDF válido")
                
            elif 'text/plain' in content_type:
                print("✅ Arquivo de texto gerado (fallback)")
                print(f"   Tamanho: {len(download_response.content)} bytes")
                
                # Mostrar uma amostra do conteúdo
                content_sample = download_response.content.decode('utf-8')[:200]
                print(f"   Amostra: {content_sample}...")
                
            else:
                print(f"⚠️  Tipo de conteúdo inesperado: {content_type}")
                
            # Verificar cabeçalho de download
            content_disposition = download_response.headers.get('Content-Disposition', '')
            if 'attachment' in content_disposition:
                print("✅ Cabeçalho de download configurado corretamente")
                
                # Extrair nome do arquivo
                filename_match = re.search(r'filename="([^"]+)"', content_disposition)
                if filename_match:
                    filename = filename_match.group(1)
                    print(f"   Nome do arquivo: {filename}")
                
            else:
                print("⚠️  Cabeçalho de download não encontrado")
                
        elif download_response.status_code == 500:
            print("❌ Erro interno do servidor")
            print(f"   Conteúdo: {download_response.text[:200]}...")
            
        else:
            print(f"❌ Erro no download: {download_response.status_code}")
            print(f"   Conteúdo: {download_response.text[:200]}...")
        
        # 4. Testar requisição AJAX (se necessário)
        print("\n🔍 Testando requisição AJAX...")
        
        ajax_headers = {
            'X-Requested-With': 'XMLHttpRequest',
            'Content-Type': 'application/json'
        }
        
        ajax_response = session.get(download_url, headers=ajax_headers, timeout=10)
        
        if ajax_response.status_code == 200:
            try:
                ajax_data = ajax_response.json()
                if ajax_data.get('success'):
                    print("✅ Resposta AJAX de sucesso")
                    print(f"   Mensagem: {ajax_data.get('message', 'N/A')}")
                    print(f"   Filename: {ajax_data.get('filename', 'N/A')}")
                else:
                    print(f"❌ Resposta AJAX de erro: {ajax_data.get('error', 'N/A')}")
            except json.JSONDecodeError:
                print("⚠️  Resposta AJAX não é JSON válido")
        else:
            print(f"❌ Erro na requisição AJAX: {ajax_response.status_code}")
        
        # 5. Verificar dependências
        print("\n🔧 Verificando dependências...")
        
        try:
            import reportlab
            print("✅ ReportLab disponível")
            print(f"   Versão: {reportlab.Version}")
        except ImportError:
            print("⚠️  ReportLab não disponível")
        
        try:
            import weasyprint
            print("✅ WeasyPrint disponível")
        except ImportError:
            print("⚠️  WeasyPrint não disponível")
        
        # 6. Resumo final
        print(f"\n🎯 RESUMO DO TESTE:")
        
        if download_response.status_code == 200:
            print(f"   ✅ Download funcionando")
            content_type = download_response.headers.get('Content-Type', '')
            if 'pdf' in content_type:
                print(f"   ✅ PDF gerado com sucesso")
            elif 'text' in content_type:
                print(f"   ✅ Arquivo de texto gerado (fallback)")
            else:
                print(f"   ⚠️  Tipo de arquivo: {content_type}")
        else:
            print(f"   ❌ Download com erro: {download_response.status_code}")
        
        print(f"\n🚀 TESTE MANUAL:")
        print(f"   1. Acesse: http://127.0.0.1:8000/folha/holerites/")
        print(f"   2. Faça login com: admin / admin123")
        print(f"   3. Clique no ícone de download (📥) em qualquer linha")
        print(f"   4. O arquivo deve ser baixado automaticamente")
        
        if download_response.status_code == 200:
            print(f"\n🎉 FUNCIONALIDADE DE DOWNLOAD ESTÁ FUNCIONANDO!")
        else:
            print(f"\n⚠️  FUNCIONALIDADE DE DOWNLOAD PRECISA DE AJUSTES")
        
    except requests.exceptions.RequestException as e:
        print(f"❌ Erro de conexão: {e}")
        print("💡 Certifique-se de que o servidor está rodando")
    except Exception as e:
        print(f"❌ Erro inesperado: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    test_payslip_download()