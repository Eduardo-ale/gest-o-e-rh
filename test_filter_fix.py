#!/usr/bin/env python3
"""
Teste para verificar se o texto incorreto foi removido dos filtros
"""

import os

def test_filter_text_fix():
    """Testa se o texto incorreto 'ters.search }}' foi removido"""
    
    print("🔍 Testando Correção do Texto nos Filtros")
    print("=" * 45)
    
    template_path = 'templates/gestao_ferias/requests.html'
    
    if not os.path.exists(template_path):
        print("❌ Template não encontrado!")
        return False
    
    with open(template_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Verificar se o texto incorreto foi removido
    problematic_texts = [
        'ters.search }}">',
        'ters.search',
        '}}">',
        'current_fil'  # Possível texto truncado
    ]
    
    print("🚫 Verificando textos problemáticos:")
    issues_found = []
    
    for text in problematic_texts:
        if text in content:
            issues_found.append(text)
            print(f"   ❌ Encontrado: '{text}'")
        else:
            print(f"   ✅ Removido: '{text}'")
    
    # Verificar se a estrutura dos filtros está correta
    filter_elements = [
        'filters-section',
        'filter-grid',
        'form-group',
        'form-control',
        'btn btn-filter',
        'btn btn-secondary'
    ]
    
    print(f"\n📋 Verificando estrutura dos filtros:")
    structure_ok = True
    
    for element in filter_elements:
        if element in content:
            print(f"   ✅ {element}")
        else:
            print(f"   ❌ {element}")
            structure_ok = False
    
    # Verificar se os campos de filtro estão corretos
    filter_fields = [
        'name="status"',
        'name="employee"',
        'name="department"',
        'name="year"',
        'name="month"',
        'name="search"'
    ]
    
    print(f"\n🔍 Verificando campos de filtro:")
    fields_ok = True
    
    for field in filter_fields:
        if field in content:
            print(f"   ✅ {field}")
        else:
            print(f"   ❌ {field}")
            fields_ok = False
    
    # Verificar se os botões estão corretos
    buttons = [
        'type="submit"',
        'onclick="clearFilters()"',
        '<i class="fas fa-filter"></i>',
        '<i class="fas fa-times"></i>'
    ]
    
    print(f"\n🔘 Verificando botões:")
    buttons_ok = True
    
    for button in buttons:
        if button in content:
            print(f"   ✅ {button}")
        else:
            print(f"   ❌ {button}")
            buttons_ok = False
    
    # Resultado final
    print(f"\n" + "=" * 45)
    
    no_issues = len(issues_found) == 0
    overall_success = no_issues and structure_ok and fields_ok and buttons_ok
    
    if overall_success:
        print(f"🎉 CORREÇÃO APLICADA COM SUCESSO!")
        print(f"✅ Texto incorreto removido")
        print(f"✅ Estrutura dos filtros OK")
        print(f"✅ Campos de filtro OK")
        print(f"✅ Botões funcionais")
        print(f"\n🌐 Teste na página:")
        print(f"   python manage.py runserver")
        print(f"   http://127.0.0.1:8000/ferias/solicitacoes/")
        print(f"\n💡 O texto 'ters.search }}>' foi removido!")
    else:
        print(f"⚠️  Alguns problemas ainda podem existir:")
        if issues_found:
            print(f"   • Textos problemáticos encontrados: {', '.join(issues_found)}")
        if not structure_ok:
            print(f"   • Verificar estrutura dos filtros")
        if not fields_ok:
            print(f"   • Verificar campos de filtro")
        if not buttons_ok:
            print(f"   • Verificar botões")
    
    return overall_success

if __name__ == '__main__':
    test_filter_text_fix()