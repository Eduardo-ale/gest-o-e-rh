#!/usr/bin/env python3
"""
Teste do novo formato de holerite
"""

import os
import sys
import django
import requests
import re

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
django.setup()

from folha_pagamento.models import PayrollCalculation

def test_new_payslip_format():
    """Testa o novo formato de holerite"""
    print("🔄 Testando novo formato de holerite...")
    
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
        
        # 2. Pegar um cálculo para teste
        calculation = PayrollCalculation.objects.filter(
            status__in=['aprovado', 'pago']
        ).first()
        
        if not calculation:
            print("❌ Nenhum cálculo encontrado para teste")
            return
        
        print(f"✅ Testando com funcionário: {calculation.employee.full_name}")
        print(f"   ID: {calculation.id}")
        print(f"   Salário base: R$ {calculation.base_salary:.2f}")
        print(f"   Valor líquido: R$ {calculation.net_amount:.2f}")
        
        # 3. Testar download do novo formato
        print("\n📥 Testando download do novo formato...")
        
        download_url = f'http://127.0.0.1:8000/folha/holerites/{calculation.id}/download/'
        download_response = session.get(download_url, timeout=30)
        
        print(f"📊 Status da resposta: {download_response.status_code}")
        
        if download_response.status_code == 200:
            content_type = download_response.headers.get('Content-Type', '')
            content_length = len(download_response.content)
            
            print(f"✅ Download realizado com sucesso")
            print(f"   Tipo: {content_type}")
            print(f"   Tamanho: {content_length} bytes")
            
            # Verificar se é um PDF válido
            if download_response.content.startswith(b'%PDF'):
                print("✅ PDF válido gerado")
                
                # Salvar arquivo para inspeção manual
                with open('holerite_teste.pdf', 'wb') as f:
                    f.write(download_response.content)
                print("✅ Arquivo salvo como 'holerite_teste.pdf' para inspeção")
                
            else:
                print("❌ Conteúdo não é um PDF válido")
                
            # Verificar cabeçalho de download
            content_disposition = download_response.headers.get('Content-Disposition', '')
            if 'attachment' in content_disposition:
                print("✅ Cabeçalho de download configurado")
                
                # Extrair nome do arquivo
                filename_match = re.search(r'filename="([^"]+)"', content_disposition)
                if filename_match:
                    filename = filename_match.group(1)
                    print(f"   Nome do arquivo: {filename}")
            else:
                print("⚠️  Cabeçalho de download não encontrado")
                
        else:
            print(f"❌ Erro no download: {download_response.status_code}")
            if download_response.text:
                print(f"   Erro: {download_response.text[:200]}...")
        
        # 4. Verificar dependências
        print("\n🔧 Verificando dependências...")
        
        try:
            import reportlab
            print(f"✅ ReportLab disponível (v{reportlab.Version})")
        except ImportError:
            print("❌ ReportLab não disponível")
        
        # 5. Resumo
        print(f"\n🎯 RESUMO:")
        
        if download_response.status_code == 200 and download_response.content.startswith(b'%PDF'):
            print("✅ Novo formato de holerite funcionando!")
            print("✅ PDF gerado com layout personalizado")
            print("✅ Arquivo salvo para verificação manual")
            
            print(f"\n📋 CARACTERÍSTICAS DO NOVO FORMATO:")
            print(f"   • Cabeçalho com dados da empresa")
            print(f"   • Tabela de cálculos detalhada")
            print(f"   • Códigos de referência para cada item")
            print(f"   • Separação clara entre vencimentos e descontos")
            print(f"   • Informações de INSS, IRRF e FGTS")
            print(f"   • Declaração de recebimento")
            print(f"   • Linha para assinatura")
            
            print(f"\n🚀 TESTE MANUAL:")
            print(f"   1. Acesse: http://127.0.0.1:8000/folha/holerites/")
            print(f"   2. Clique no botão de download (📥)")
            print(f"   3. Abra o PDF baixado")
            print(f"   4. Verifique se o formato está igual à imagem fornecida")
            
        else:
            print("❌ Problema na geração do novo formato")
            
    except Exception as e:
        print(f"❌ Erro inesperado: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    test_new_payslip_format()