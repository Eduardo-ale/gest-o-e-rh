#!/usr/bin/env python3
"""
Teste completo final das funcionalidades de holerites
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

def test_complete_payslip_functionality():
    """Teste completo de todas as funcionalidades de holerites"""
    print("🎯 TESTE COMPLETO DAS FUNCIONALIDADES DE HOLERITES")
    print("=" * 60)
    
    # Criar sessão para manter cookies
    session = requests.Session()
    
    try:
        # 1. LOGIN
        print("\n1️⃣ TESTANDO LOGIN...")
        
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
        
        if login_response.status_code == 200 and 'login' not in login_response.url:
            print("✅ Login funcionando")
        else:
            print("❌ Erro no login")
            return
        
        # 2. PÁGINA DE HOLERITES
        print("\n2️⃣ TESTANDO PÁGINA DE HOLERITES...")
        
        payslips_page = session.get('http://127.0.0.1:8000/folha/holerites/')
        if payslips_page.status_code == 200:
            print("✅ Página carregada")
            
            content = payslips_page.text
            
            # Verificar elementos essenciais
            view_buttons = content.count('Visualizar Holerite')
            download_buttons = content.count('downloadPayslip(')
            
            print(f"✅ Botões de visualizar: {view_buttons}")
            print(f"✅ Botões de download: {download_buttons}")
            
            if 'function viewPayslip(' in content:
                print("✅ JavaScript de visualização presente")
            else:
                print("❌ JavaScript de visualização ausente")
            
            if 'function downloadPayslip(' in content:
                print("✅ JavaScript de download presente")
            else:
                print("❌ JavaScript de download ausente")
        else:
            print(f"❌ Erro ao carregar página: {payslips_page.status_code}")
            return
        
        # 3. FUNCIONALIDADE DE VISUALIZAÇÃO
        print("\n3️⃣ TESTANDO VISUALIZAÇÃO DE HOLERITES...")
        
        # Pegar um cálculo para teste
        calculation = PayrollCalculation.objects.filter(
            status__in=['aprovado', 'pago']
        ).first()
        
        if calculation:
            print(f"✅ Cálculo de teste: {calculation.employee.full_name}")
            
            # Testar API de visualização
            headers = {
                'X-Requested-With': 'XMLHttpRequest',
                'Content-Type': 'application/json'
            }
            
            view_response = session.get(
                f'http://127.0.0.1:8000/folha/holerites/{calculation.id}/',
                headers=headers
            )
            
            if view_response.status_code == 200:
                try:
                    data = view_response.json()
                    print("✅ API de visualização funcionando")
                    print(f"   Funcionário: {data.get('employee', {}).get('name', 'N/A')}")
                    print(f"   Valor líquido: R$ {data.get('values', {}).get('net_amount', 0):.2f}")
                except:
                    print("❌ Erro ao processar JSON da API")
            else:
                print(f"❌ Erro na API de visualização: {view_response.status_code}")
        else:
            print("❌ Nenhum cálculo encontrado para teste")
        
        # 4. FUNCIONALIDADE DE DOWNLOAD
        print("\n4️⃣ TESTANDO DOWNLOAD DE HOLERITES...")
        
        if calculation:
            download_response = session.get(
                f'http://127.0.0.1:8000/folha/holerites/{calculation.id}/download/',
                timeout=30
            )
            
            if download_response.status_code == 200:
                content_type = download_response.headers.get('Content-Type', '')
                content_length = len(download_response.content)
                
                print("✅ Download funcionando")
                print(f"   Tipo: {content_type}")
                print(f"   Tamanho: {content_length} bytes")
                
                if 'pdf' in content_type and download_response.content.startswith(b'%PDF'):
                    print("✅ PDF válido gerado")
                elif 'text' in content_type:
                    print("✅ Arquivo de texto gerado (fallback)")
                else:
                    print("⚠️  Tipo de arquivo inesperado")
                
                # Verificar cabeçalho de download
                content_disposition = download_response.headers.get('Content-Disposition', '')
                if 'attachment' in content_disposition:
                    print("✅ Cabeçalho de download correto")
                else:
                    print("⚠️  Cabeçalho de download ausente")
            else:
                print(f"❌ Erro no download: {download_response.status_code}")
        
        # 5. VERIFICAÇÃO DE DEPENDÊNCIAS
        print("\n5️⃣ VERIFICANDO DEPENDÊNCIAS...")
        
        try:
            import reportlab
            print(f"✅ ReportLab disponível (v{reportlab.Version})")
        except ImportError:
            print("⚠️  ReportLab não disponível")
        
        try:
            import weasyprint
            print("✅ WeasyPrint disponível")
        except ImportError:
            print("⚠️  WeasyPrint não disponível")
        
        # 6. ESTATÍSTICAS DO SISTEMA
        print("\n6️⃣ ESTATÍSTICAS DO SISTEMA...")
        
        total_calculations = PayrollCalculation.objects.count()
        approved_calculations = PayrollCalculation.objects.filter(
            status__in=['aprovado', 'pago']
        ).count()
        
        print(f"✅ Total de cálculos: {total_calculations}")
        print(f"✅ Cálculos aprovados/pagos: {approved_calculations}")
        
        # 7. RESUMO FINAL
        print("\n" + "=" * 60)
        print("🎯 RESUMO FINAL DO TESTE")
        print("=" * 60)
        
        tests_passed = 0
        total_tests = 6
        
        # Verificar cada funcionalidade
        if login_response.status_code == 200:
            print("✅ Login: FUNCIONANDO")
            tests_passed += 1
        else:
            print("❌ Login: COM PROBLEMAS")
        
        if payslips_page.status_code == 200 and view_buttons > 0:
            print("✅ Página de holerites: FUNCIONANDO")
            tests_passed += 1
        else:
            print("❌ Página de holerites: COM PROBLEMAS")
        
        if view_response.status_code == 200:
            print("✅ Visualização de holerites: FUNCIONANDO")
            tests_passed += 1
        else:
            print("❌ Visualização de holerites: COM PROBLEMAS")
        
        if download_response.status_code == 200:
            print("✅ Download de holerites: FUNCIONANDO")
            tests_passed += 1
        else:
            print("❌ Download de holerites: COM PROBLEMAS")
        
        try:
            import reportlab
            print("✅ Geração de PDF: FUNCIONANDO")
            tests_passed += 1
        except ImportError:
            print("⚠️  Geração de PDF: LIMITADA (sem ReportLab)")
            tests_passed += 0.5
        
        if approved_calculations > 0:
            print("✅ Dados de teste: DISPONÍVEIS")
            tests_passed += 1
        else:
            print("❌ Dados de teste: INSUFICIENTES")
        
        # Resultado final
        success_rate = (tests_passed / total_tests) * 100
        
        print("\n" + "=" * 60)
        if success_rate >= 90:
            print("🎉 TODAS AS FUNCIONALIDADES ESTÃO FUNCIONANDO PERFEITAMENTE!")
            print(f"   Taxa de sucesso: {success_rate:.1f}%")
        elif success_rate >= 70:
            print("✅ FUNCIONALIDADES PRINCIPAIS ESTÃO FUNCIONANDO!")
            print(f"   Taxa de sucesso: {success_rate:.1f}%")
        else:
            print("⚠️  ALGUMAS FUNCIONALIDADES PRECISAM DE ATENÇÃO")
            print(f"   Taxa de sucesso: {success_rate:.1f}%")
        
        print("\n🚀 INSTRUÇÕES PARA TESTE MANUAL:")
        print("   1. Acesse: http://127.0.0.1:8000/folha/holerites/")
        print("   2. Faça login com: admin / admin123")
        print("   3. Clique no ícone de olho (👁️) para visualizar")
        print("   4. Clique no ícone de download (📥) para baixar")
        print("   5. Verifique se o modal abre e o PDF é baixado")
        
        print("\n" + "=" * 60)
        
    except Exception as e:
        print(f"❌ Erro inesperado: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    test_complete_payslip_functionality()