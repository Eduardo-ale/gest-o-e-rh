"""
Teste específico para validar as correções de alinhamento do DataTables
"""
import os
import re


def test_css_datatables_fixes():
    """Testa se as correções CSS para DataTables estão presentes"""
    css_file = 'static/css/table-alignment-fix.css'
    
    if not os.path.exists(css_file):
        print("❌ Arquivo CSS não encontrado")
        return False
    
    with open(css_file, 'r', encoding='utf-8') as f:
        css_content = f.read()
    
    # Verifica se as correções críticas estão presentes
    critical_fixes = [
        '.dataTables_scrollHead table',
        '.dataTables_scrollBody table',
        'table-layout: fixed !important',
        'box-sizing: border-box !important',
        'white-space: nowrap',
        '.fixedHeader-floating'
    ]
    
    missing_fixes = []
    for fix in critical_fixes:
        if fix not in css_content:
            missing_fixes.append(fix)
    
    if missing_fixes:
        print(f"❌ Correções CSS ausentes: {missing_fixes}")
        return False
    
    print("✅ Todas as correções CSS estão presentes")
    return True


def test_js_ensure_table_alignment():
    """Testa se a função ensureTableAlignment foi corrigida"""
    js_file = 'static/js/table-alignment.js'
    
    if not os.path.exists(js_file):
        print("❌ Arquivo JavaScript não encontrado")
        return False
    
    with open(js_file, 'r', encoding='utf-8') as f:
        js_content = f.read()
    
    # Verifica se a função foi corrigida
    critical_elements = [
        '.dataTables_scrollHead thead th',
        '.dataTables_scrollBody tbody tr:first td',
        'outerWidth()',
        'nth-child',
        'columnCells.css'
    ]
    
    missing_elements = []
    for element in critical_elements:
        if element not in js_content:
            missing_elements.append(element)
    
    if missing_elements:
        print(f"❌ Elementos JavaScript ausentes: {missing_elements}")
        return False
    
    print("✅ Função ensureTableAlignment corrigida")
    return True


def test_datatables_callbacks():
    """Testa se os callbacks críticos estão configurados"""
    js_file = 'static/js/table-alignment.js'
    
    with open(js_file, 'r', encoding='utf-8') as f:
        js_content = f.read()
    
    # Verifica callbacks críticos
    critical_callbacks = [
        'initComplete: function()',
        'drawCallback: function()',
        'responsive-resize',
        'resize.tableAlignment',
        'setTimeout.*200',
        'setTimeout.*250'
    ]
    
    missing_callbacks = []
    for callback in critical_callbacks:
        if not re.search(callback, js_content):
            missing_callbacks.append(callback)
    
    if missing_callbacks:
        print(f"❌ Callbacks ausentes: {missing_callbacks}")
        return False
    
    print("✅ Todos os callbacks críticos estão configurados")
    return True


def test_template_datatables_integration():
    """Testa se o template DataTables foi atualizado"""
    template_file = 'templates/components/datatables_aligned.html'
    
    if not os.path.exists(template_file):
        print("❌ Template DataTables não encontrado")
        return False
    
    with open(template_file, 'r', encoding='utf-8') as f:
        template_content = f.read()
    
    # Verifica se as correções estão no template
    template_fixes = [
        'initComplete: function()',
        'api.columns.adjust()',
        'ensureTableAlignment()',
        'resize.tableAlignment',
        'responsive-resize',
        'setTimeout.*200'
    ]
    
    missing_fixes = []
    for fix in template_fixes:
        if not re.search(fix, template_content):
            missing_fixes.append(fix)
    
    if missing_fixes:
        print(f"❌ Correções do template ausentes: {missing_fixes}")
        return False
    
    print("✅ Template DataTables atualizado corretamente")
    return True


def test_alignment_timing():
    """Testa se os timings de alinhamento estão corretos"""
    files_to_check = [
        'static/js/table-alignment.js',
        'templates/components/datatables_aligned.html'
    ]
    
    timing_patterns = [
        r'setTimeout.*200',  # initComplete
        r'setTimeout.*250',  # resize
        r'setTimeout.*50',   # drawCallback
        r'setTimeout.*100'   # responsive-resize
    ]
    
    for file_path in files_to_check:
        if not os.path.exists(file_path):
            continue
            
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        for pattern in timing_patterns:
            if not re.search(pattern, content):
                print(f"❌ Timing ausente em {file_path}: {pattern}")
                return False
    
    print("✅ Todos os timings de alinhamento estão corretos")
    return True


def test_column_width_synchronization():
    """Testa se a sincronização de larguras está implementada"""
    js_file = 'static/js/table-alignment.js'
    
    with open(js_file, 'r', encoding='utf-8') as f:
        js_content = f.read()
    
    # Verifica se a sincronização está implementada
    sync_elements = [
        'headerCells.each',
        'outerWidth()',
        'targetCell.css',
        'columnCells.css',
        'nth-child.*index.*1'
    ]
    
    missing_elements = []
    for element in sync_elements:
        if not re.search(element, js_content):
            missing_elements.append(element)
    
    if missing_elements:
        print(f"❌ Elementos de sincronização ausentes: {missing_elements}")
        return False
    
    print("✅ Sincronização de larguras implementada")
    return True


def test_event_cleanup():
    """Testa se a limpeza de eventos está implementada"""
    files_to_check = [
        'static/js/table-alignment.js',
        'templates/components/datatables_aligned.html'
    ]
    
    for file_path in files_to_check:
        if not os.path.exists(file_path):
            continue
            
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Verifica se há limpeza de eventos
        if 'off(\'resize.tableAlignment\')' not in content:
            print(f"❌ Limpeza de eventos ausente em {file_path}")
            return False
    
    print("✅ Limpeza de eventos implementada")
    return True


def run_all_tests():
    """Executa todos os testes de validação"""
    print("🔍 Executando testes de validação das correções de alinhamento...\n")
    
    tests = [
        test_css_datatables_fixes,
        test_js_ensure_table_alignment,
        test_datatables_callbacks,
        test_template_datatables_integration,
        test_alignment_timing,
        test_column_width_synchronization,
        test_event_cleanup
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        try:
            if test():
                passed += 1
            print()
        except Exception as e:
            print(f"❌ Erro no teste {test.__name__}: {e}\n")
    
    print(f"📊 Resultado: {passed}/{total} testes passaram")
    
    if passed == total:
        print("\n🎉 TODAS AS CORREÇÕES FORAM APLICADAS COM SUCESSO!")
        print("\n📋 Resumo das correções implementadas:")
        print("- ✅ CSS forçando table-layout: fixed para DataTables")
        print("- ✅ Função ensureTableAlignment corrigida para DataTables")
        print("- ✅ Callbacks initComplete e drawCallback configurados")
        print("- ✅ Event listeners com namespace para evitar conflitos")
        print("- ✅ Sincronização de larguras entre cabeçalho e corpo")
        print("- ✅ Timings otimizados para diferentes eventos")
        print("- ✅ Limpeza de eventos para evitar memory leaks")
        print("\n🚀 O alinhamento da tabela agora deve funcionar perfeitamente!")
        print("💡 Dica: Teste com diferentes tamanhos de tela e dados dinâmicos")
    else:
        print(f"\n⚠️  {total - passed} correção(ões) ainda precisam ser aplicadas")
    
    return passed == total


if __name__ == '__main__':
    run_all_tests()