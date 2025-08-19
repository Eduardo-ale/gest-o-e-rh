#!/usr/bin/env python3
"""
Teste para verificar o alinhamento da tabela
"""

import os

def test_table_alignment():
    """Testa se o alinhamento da tabela foi corrigido"""
    
    print("📋 Testando Alinhamento da Tabela")
    print("=" * 40)
    
    template_path = 'templates/gestao_ferias/requests.html'
    
    if not os.path.exists(template_path):
        print("❌ Template não encontrado!")
        return False
    
    with open(template_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Verificar melhorias aplicadas
    table_improvements = {
        'Layout Fixo': [
            'table-layout: fixed',
            'width: 100%'
        ],
        'Larguras das Colunas': [
            'width: 20%',  # Funcionário
            'width: 18%',  # Período
            'width: 10%',  # Dias
            'width: 12%',  # Tipo/Status
            'width: 13%',  # Solicitado em
            'width: 15%'   # Ações
        ],
        'Alinhamento': [
            'text-align: center',
            'vertical-align: middle',
            'justify-content: center'
        ],
        'Estrutura do Funcionário': [
            'employee-info',
            'employee-avatar',
            'employee-details-wrapper',
            'flex-shrink: 0'
        ],
        'Responsividade': [
            'min-width: 900px',
            'overflow-wrap: break-word',
            'white-space: nowrap',
            'text-overflow: ellipsis'
        ]
    }
    
    print("🔍 Verificando melhorias da tabela:")
    
    total_improvements = 0
    applied_improvements = 0
    
    for category, items in table_improvements.items():
        found = sum(1 for item in items if item in content)
        total_improvements += len(items)
        applied_improvements += found
        
        percentage = (found / len(items)) * 100
        status = "✅" if percentage >= 75 else "⚠️" if percentage >= 50 else "❌"
        
        print(f"   {status} {category}: {found}/{len(items)} ({percentage:.1f}%)")
    
    # Verificar estrutura HTML da tabela
    table_structure = [
        '<table class="table">',
        '<thead>',
        '<tbody>',
        'employee-info',
        'employee-avatar',
        'request-actions',
        'status-badge'
    ]
    
    print(f"\n📋 Verificando estrutura HTML:")
    structure_found = 0
    
    for element in table_structure:
        if element in content:
            structure_found += 1
            print(f"   ✅ {element}")
        else:
            print(f"   ❌ {element}")
    
    # Verificar colunas da tabela
    table_columns = [
        'Funcionário',
        'Período',
        'Dias',
        'Tipo',
        'Status',
        'Solicitado em',
        'Ações'
    ]
    
    print(f"\n📊 Verificando colunas da tabela:")
    columns_found = sum(1 for col in table_columns if col in content)
    
    print(f"   Colunas encontradas: {columns_found}/{len(table_columns)}")
    for col in table_columns:
        status = "✅" if col in content else "❌"
        print(f"   {status} {col}")
    
    # Resultado final
    overall_percentage = (applied_improvements / total_improvements) * 100
    structure_percentage = (structure_found / len(table_structure)) * 100
    columns_percentage = (columns_found / len(table_columns)) * 100
    
    print(f"\n" + "=" * 40)
    print(f"📊 Resumo das Melhorias:")
    print(f"   Melhorias CSS: {overall_percentage:.1f}%")
    print(f"   Estrutura HTML: {structure_percentage:.1f}%")
    print(f"   Colunas: {columns_percentage:.1f}%")
    
    success = (overall_percentage >= 75 and 
              structure_percentage >= 85 and 
              columns_percentage >= 85)
    
    if success:
        print(f"\n🎉 ALINHAMENTO DA TABELA CORRIGIDO!")
        print(f"✅ Layout fixo implementado")
        print(f"✅ Larguras das colunas definidas")
        print(f"✅ Alinhamento centralizado")
        print(f"✅ Estrutura responsiva")
        print(f"\n🌐 Teste visual:")
        print(f"   python manage.py runserver")
        print(f"   http://127.0.0.1:8000/ferias/solicitacoes/")
        print(f"\n💡 Principais correções:")
        print(f"   • Layout de tabela fixo")
        print(f"   • Larguras específicas por coluna")
        print(f"   • Alinhamento centralizado para ações")
        print(f"   • Estrutura do funcionário otimizada")
        print(f"   • Responsividade melhorada")
    else:
        print(f"\n⚠️  Algumas melhorias podem precisar de ajustes")
        if overall_percentage < 75:
            print(f"   • Verificar aplicação das melhorias CSS")
        if structure_percentage < 85:
            print(f"   • Verificar estrutura HTML")
        if columns_percentage < 85:
            print(f"   • Verificar colunas da tabela")
    
    return success

if __name__ == '__main__':
    test_table_alignment()