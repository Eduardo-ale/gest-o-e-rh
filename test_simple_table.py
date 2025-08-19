#!/usr/bin/env python3
"""
Teste simples para verificar a tabela simplificada
"""

import os

def test_simple_table():
    """Testa se a tabela foi simplificada corretamente"""
    
    print("📋 Testando Tabela Simplificada")
    print("=" * 35)
    
    template_path = 'templates/gestao_ferias/requests.html'
    
    if not os.path.exists(template_path):
        print("❌ Template não encontrado!")
        return False
    
    with open(template_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Verificar se as larguras fixas foram removidas
    problematic_widths = [
        'width: 20%',
        'width: 18%',
        'width: 10%',
        'width: 12%',
        'width: 13%',
        'width: 15%'
    ]
    
    print("🚫 Verificando remoção de larguras fixas:")
    widths_removed = True
    
    for width in problematic_widths:
        if width in content:
            print(f"   ❌ Ainda presente: {width}")
            widths_removed = False
        else:
            print(f"   ✅ Removido: {width}")
    
    # Verificar configurações corretas
    correct_settings = [
        'table-layout: auto',
        'display: flex',
        'align-items: center',
        'vertical-align: middle'
    ]
    
    print(f"\n✅ Verificando configurações corretas:")
    settings_found = 0
    
    for setting in correct_settings:
        if setting in content:
            settings_found += 1
            print(f"   ✅ {setting}")
        else:
            print(f"   ❌ {setting}")
    
    # Verificar estrutura da tabela
    table_elements = [
        '<table class="table">',
        'employee-info',
        'employee-avatar',
        'employee-details-wrapper',
        'request-actions'
    ]
    
    print(f"\n📋 Verificando estrutura:")
    structure_found = 0
    
    for element in table_elements:
        if element in content:
            structure_found += 1
            print(f"   ✅ {element}")
        else:
            print(f"   ❌ {element}")
    
    # Resultado
    print(f"\n" + "=" * 35)
    
    success = (widths_removed and 
              settings_found >= 3 and 
              structure_found >= 4)
    
    if success:
        print(f"🎉 TABELA SIMPLIFICADA COM SUCESSO!")
        print(f"✅ Larguras fixas removidas")
        print(f"✅ Layout automático ativado")
        print(f"✅ Estrutura simplificada")
        print(f"\n🌐 Teste agora:")
        print(f"   python manage.py runserver")
        print(f"   http://127.0.0.1:8000/ferias/solicitacoes/")
        print(f"\n💡 A tabela agora deve se ajustar naturalmente!")
    else:
        print(f"⚠️  Alguns problemas ainda podem existir")
        if not widths_removed:
            print(f"   • Larguras fixas ainda presentes")
        if settings_found < 3:
            print(f"   • Configurações incorretas")
        if structure_found < 4:
            print(f"   • Estrutura incompleta")
    
    return success

if __name__ == '__main__':
    test_simple_table()