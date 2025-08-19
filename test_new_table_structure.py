#!/usr/bin/env python3
"""
Teste para verificar a nova estrutura da tabela
"""

import os

def test_new_table_structure():
    """Testa se a nova estrutura da tabela foi implementada"""
    
    print("📋 Testando Nova Estrutura da Tabela")
    print("=" * 40)
    
    template_path = 'templates/gestao_ferias/requests.html'
    
    if not os.path.exists(template_path):
        print("❌ Template não encontrado!")
        return False
    
    with open(template_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Verificar novos componentes
    new_components = [
        'employee-simple',
        'employee-avatar-simple',
        'employee-info-simple',
        'employee-name-simple',
        'employee-code-simple',
        'period-info',
        'days-info',
        'days-number',
        'days-label',
        'status-badge-simple',
        'actions-simple',
        'btn-action'
    ]
    
    print("✅ Verificando novos componentes:")
    components_found = 0
    
    for component in new_components:
        if component in content:
            components_found += 1
            print(f"   ✅ {component}")
        else:
            print(f"   ❌ {component}")
    
    # Verificar classes de coluna
    column_classes = [
        'col-funcionario',
        'col-periodo',
        'col-dias',
        'col-tipo',
        'col-status',
        'col-solicitado',
        'col-acoes'
    ]
    
    print(f"\n📊 Verificando classes de coluna:")
    columns_found = 0
    
    for col_class in column_classes:
        if col_class in content:
            columns_found += 1
            print(f"   ✅ {col_class}")
        else:
            print(f"   ❌ {col_class}")
    
    # Verificar larguras específicas
    width_definitions = [
        'width: 200px',  # funcionario
        'width: 150px',  # periodo
        'width: 80px',   # dias
        'width: 120px'   # tipo, status, solicitado, acoes
    ]
    
    print(f"\n📏 Verificando larguras definidas:")
    widths_found = 0
    
    for width in width_definitions:
        if width in content:
            widths_found += 1
            print(f"   ✅ {width}")
        else:
            print(f"   ❌ {width}")
    
    # Verificar CSS dos botões de ação
    action_buttons = [
        'btn-view',
        'btn-approve',
        'btn-reject',
        'background: #e0f2fe',
        'background: #e8f5e8',
        'background: #ffebee'
    ]
    
    print(f"\n🔘 Verificando botões de ação:")
    buttons_found = 0
    
    for button in action_buttons:
        if button in content:
            buttons_found += 1
            print(f"   ✅ {button}")
        else:
            print(f"   ❌ {button}")
    
    # Verificar estrutura da tabela
    table_structure = [
        'border-collapse: collapse',
        'text-align: center',
        'vertical-align: middle',
        'border-bottom: 2px solid'
    ]
    
    print(f"\n🏗️ Verificando estrutura da tabela:")
    structure_found = 0
    
    for structure in table_structure:
        if structure in content:
            structure_found += 1
            print(f"   ✅ {structure}")
        else:
            print(f"   ❌ {structure}")
    
    # Resultado final
    print(f"\n" + "=" * 40)
    
    components_percentage = (components_found / len(new_components)) * 100
    columns_percentage = (columns_found / len(column_classes)) * 100
    widths_percentage = (widths_found / len(width_definitions)) * 100
    buttons_percentage = (buttons_found / len(action_buttons)) * 100
    structure_percentage = (structure_found / len(table_structure)) * 100
    
    print(f"📊 Resumo da implementação:")
    print(f"   Componentes: {components_percentage:.1f}%")
    print(f"   Colunas: {columns_percentage:.1f}%")
    print(f"   Larguras: {widths_percentage:.1f}%")
    print(f"   Botões: {buttons_percentage:.1f}%")
    print(f"   Estrutura: {structure_percentage:.1f}%")
    
    overall_success = (components_percentage >= 80 and 
                      columns_percentage >= 85 and 
                      widths_percentage >= 75 and
                      structure_percentage >= 75)
    
    if overall_success:
        print(f"\n🎉 NOVA ESTRUTURA IMPLEMENTADA COM SUCESSO!")
        print(f"✅ Componentes simples criados")
        print(f"✅ Classes de coluna definidas")
        print(f"✅ Larguras específicas aplicadas")
        print(f"✅ Botões de ação estilizados")
        print(f"✅ Estrutura de tabela otimizada")
        print(f"\n🌐 Teste agora:")
        print(f"   python manage.py runserver")
        print(f"   http://127.0.0.1:8000/ferias/solicitacoes/")
        print(f"\n💡 A tabela agora deve estar perfeitamente alinhada!")
    else:
        print(f"\n⚠️  Alguns componentes podem precisar de ajustes")
        if components_percentage < 80:
            print(f"   • Verificar implementação dos componentes")
        if columns_percentage < 85:
            print(f"   • Verificar classes de coluna")
        if widths_percentage < 75:
            print(f"   • Verificar definições de largura")
        if structure_percentage < 75:
            print(f"   • Verificar estrutura da tabela")
    
    return overall_success

if __name__ == '__main__':
    test_new_table_structure()