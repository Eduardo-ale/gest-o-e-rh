#!/usr/bin/env python
import os
import sys
import django
from django.conf import settings

if __name__ == "__main__":
    os.environ['DJANGO_SETTINGS_MODULE'] = 'sistema_rh.settings'
    django.setup()
    
    print("Django configurado com sucesso")
    
    # Tentar importar o módulo diretamente
    import admissao.services as services_module
    print(f"Módulo importado: {services_module}")
    print(f"Atributos do módulo: {dir(services_module)}")
    
    # Tentar executar o arquivo diretamente
    with open('admissao/services.py', 'r', encoding='utf-8') as f:
        content = f.read()
        print(f"Tamanho do arquivo: {len(content)} caracteres")
        print(f"Primeiras 200 caracteres: {content[:200]}")
        
    # Tentar compilar o código
    try:
        compiled = compile(content, 'admissao/services.py', 'exec')
        print("Código compilado com sucesso")
        
        # Executar o código em um namespace limpo
        namespace = {}
        exec(compiled, namespace)
        print(f"Classes encontradas no namespace: {[k for k in namespace.keys() if k.startswith('Hiring') or k.startswith('Document')]}")
        
    except Exception as e:
        print(f"Erro ao compilar/executar: {e}")
        import traceback
        traceback.print_exc()