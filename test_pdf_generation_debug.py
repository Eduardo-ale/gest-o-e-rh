#!/usr/bin/env python3
"""
Debug da geração de PDF
"""

import os
import sys
import django

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
django.setup()

from folha_pagamento.models import PayrollCalculation
from folha_pagamento.pdf_generator import PayslipPDFGenerator

def test_pdf_generation_debug():
    """Debug da geração de PDF"""
    print("🔄 Debug da geração de PDF...")
    
    try:
        # Pegar um cálculo para teste
        calculation = PayrollCalculation.objects.filter(
            status__in=['aprovado', 'pago']
        ).first()
        
        if not calculation:
            print("❌ Nenhum cálculo encontrado")
            return
        
        print(f"✅ Cálculo encontrado: {calculation.employee.full_name}")
        
        # Tentar gerar PDF diretamente
        print("\n📄 Tentando gerar PDF...")
        
        generator = PayslipPDFGenerator()
        pdf_content = generator.generate_payslip_pdf(calculation)
        
        print(f"✅ PDF gerado com sucesso!")
        print(f"   Tamanho: {len(pdf_content)} bytes")
        
        # Verificar se é um PDF válido
        if pdf_content.startswith(b'%PDF'):
            print("✅ PDF válido")
            
            # Salvar arquivo
            with open('debug_holerite.pdf', 'wb') as f:
                f.write(pdf_content)
            print("✅ Arquivo salvo como 'debug_holerite.pdf'")
            
        else:
            print("❌ Conteúdo não é um PDF válido")
            print(f"   Primeiros bytes: {pdf_content[:50]}")
        
    except Exception as e:
        print(f"❌ Erro na geração: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    test_pdf_generation_debug()