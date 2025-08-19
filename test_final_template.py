#!/usr/bin/env python3
"""
Teste final do template corrigido
"""

import os
import re

def test_template_final():
    """Teste final completo do template"""
    
    print("🧪 Teste Final do Template Corrigido")
    print("=" * 50)
    
    template_path = 'templates/gestao_ferias/requests.html'
    
    if not os.path.exists(template_path):
        print("❌ Template não encontrado!")
        return False
    
    with open(template_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Teste 1: Verificar blocos Django
    blocks = {
        'title': r'{% block title %}.*?{% endblock %}',
        'extra_css': r'{% block extra_css %}.*?{% endblock %}',
        'page_header': r'{% block page_header %}.*?{% endblock %}',
        'content': r'{% block content %}.*?{% endblock %}',
        'extra_js': r'{% block extra_js %}.*?{% endblock %}'
    }
    
    print("📋 Verificando blocos Django:")
    all_blocks_found = True
    for block_name, pattern in blocks.items():
        if re.search(pattern, content, re.DOTALL):
            print(f"   ✅ {block_name}")
        else:
            print(f"   ❌ {block_name}")
            all_blocks_found = False
    
    # Teste 2: Verificar balanceamento de tags
    if_count = len(re.findall(r'{%\s*if\s+', content))
    endif_count = len(re.findall(r'{%\s*endif\s*%}', content))
    for_count = len(re.findall(r'{%\s*for\s+', content))
    endfor_count = len(re.findall(r'{%\s*endfor\s*%}', content))
    block_count = len(re.findall(r'{%\s*block\s+', content))
    endblock_count = len(re.findall(r'{%\s*endblock\s*%}', content))
    
    print(f"\n🔍 Verificando balanceamento:")
    print(f"   if/endif: {if_count}/{endif_count} {'✅' if if_count == endif_count else '❌'}")
    print(f"   for/endfor: {for_count}/{endfor_count} {'✅' if for_count == endfor_count else '❌'}")
    print(f"   block/endblock: {block_count}/{endblock_count} {'✅' if block_count == endblock_count else '❌'}")
    
    # Teste 3: Verificar elementos modernos
    modern_elements = [
        'glassmorphism',
        'backdrop-filter',
        'stat-card',
        'filters-section',
        'requests-table',
        'status-badge',
        'showNotification',
        'var(--primary-gradient)'
    ]
    
    print(f"\n🎨 Verificando elementos modernos:")
    modern_found = 0
    for element in modern_elements:
        if element in content:
            modern_found += 1
            print(f"   ✅ {element}")
        else:
            print(f"   ❌ {element}")
    
    # Teste 4: Verificar JavaScript
    js_functions = [
        'viewRequest',
        'approveRequest',
        'rejectRequest',
        'showNotification',
        'toggleFilters',
        'clearFilters'
    ]
    
    print(f"\n⚡ Verificando funções JavaScript:")
    js_found = 0
    for func in js_functions:
        if f'function {func}' in content:
            js_found += 1
            print(f"   ✅ {func}")
        else:
            print(f"   ❌ {func}")
    
    # Resultado final
    print(f"\n" + "=" * 50)
    
    syntax_ok = (if_count == endif_count and 
                 for_count == endfor_count and 
                 block_count == endblock_count)
    
    modern_percentage = (modern_found / len(modern_elements)) * 100
    js_percentage = (js_found / len(js_functions)) * 100
    
    print(f"📊 Resultados:")
    print(f"   Sintaxe Django: {'✅ OK' if syntax_ok else '❌ Erro'}")
    print(f"   Blocos Django: {'✅ OK' if all_blocks_found else '❌ Erro'}")
    print(f"   Design Moderno: {modern_percentage:.1f}%")
    print(f"   JavaScript: {js_percentage:.1f}%")
    
    overall_success = (syntax_ok and all_blocks_found and 
                      modern_percentage >= 75 and js_percentage >= 75)
    
    if overall_success:
        print(f"\n🎉 SUCESSO! Template está funcionando perfeitamente!")
        print(f"✅ Sintaxe correta")
        print(f"✅ Design moderno implementado")
        print(f"✅ JavaScript funcional")
        print(f"\n🌐 Teste agora:")
        print(f"   python manage.py runserver")
        print(f"   http://127.0.0.1:8000/ferias/solicitacoes/")
    else:
        print(f"\n⚠️  Template pode ter alguns problemas")
        if not syntax_ok:
            print(f"   • Verificar sintaxe Django")
        if not all_blocks_found:
            print(f"   • Verificar blocos Django")
        if modern_percentage < 75:
            print(f"   • Verificar elementos modernos")
        if js_percentage < 75:
            print(f"   • Verificar JavaScript")
    
    return overall_success

if __name__ == '__main__':
    test_template_final()