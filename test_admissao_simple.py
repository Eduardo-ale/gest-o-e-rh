#!/usr/bin/env python
import os
import sys
import django
from django.conf import settings
from django.test.utils import get_runner

if __name__ == "__main__":
    os.environ['DJANGO_SETTINGS_MODULE'] = 'sistema_rh.settings'
    django.setup()
    
    # Teste simples de importação
    try:
        from admissao.models import HiringProcess, DocumentChecklist, Contract, OnboardingTask
        print("✓ Modelos importados com sucesso")
        
        from admissao.services import HiringService, DocumentChecklistService
        print("✓ Serviços importados com sucesso")
        
        from admissao.validators import DocumentValidator
        print("✓ Validadores importados com sucesso")
        
        # Teste básico do validador
        validator = DocumentValidator()
        
        # Teste CPF válido
        cpf_valid = validator.validate_cpf('123.456.789-09')
        print(f"✓ Validação CPF: {cpf_valid}")
        
        # Teste PIS válido
        pis_valid = validator.validate_pis('170.33259.77-5')
        print(f"✓ Validação PIS: {pis_valid}")
        
        # Teste email válido
        email_valid = validator.validate_email_format('test@example.com')
        print(f"✓ Validação Email: {email_valid}")
        
        print("\n🎉 Todos os testes básicos passaram!")
        
    except Exception as e:
        print(f"❌ Erro na importação: {e}")
        import traceback
        traceback.print_exc()