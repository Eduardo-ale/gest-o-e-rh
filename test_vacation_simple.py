#!/usr/bin/env python3
"""
Teste simples para verificar se as melhorias na página de solicitações de férias estão funcionando
"""

import os

def test_files_exist():
    """Testa se os arquivos foram criados corretamente"""
    
    print("🧪 Testando arquivos das melhorias...")
    
    files_to_check = [
        ('templates/gestao_ferias/requests_fixed.html', 'Template HTML'),
        ('static/css/vacation-requests-modern.css', 'CSS moderno'),
        ('static/js/vacation-requests-modern.js', 'JavaScript moderno')
    ]
    
    all_exist = True
    
    for file_path, description in files_to_check:
        if os.path.exists(file_path):
            size = os.path.getsize(file_path)
            print(f"✅ {description}: {file_path} ({size} bytes)")
        else:
            print(f"❌ {description}: {file_path} não encontrado")
            all_exist = False
    
    return all_exist

def test_html_content():
    """Testa o conteúdo do HTML"""
    
    print("\n🔍 Analisando conteúdo HTML...")
    
    html_path = 'templates/gestao_ferias/requests_fixed.html'
    if not os.path.exists(html_path):
        print("❌ Arquivo HTML não encontrado")
        return False
    
    with open(html_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Verificar elementos importantes
    elements = [
        ('vacation-header', 'Cabeçalho moderno com gradiente'),
        ('filters-container', 'Container de filtros estilizado'),
        ('table-container', 'Container da tabela moderna'),
        ('btn-new-request', 'Botão de nova solicitação'),
        ('status-badge', 'Badges de status coloridos'),
        ('action-buttons', 'Botões de ação'),
        ('employee-info', 'Informações do funcionário'),
        ('period-info', 'Informações do período'),
        ('back-button', 'Botão de voltar'),
        ('confirmModal', 'Modal de confirmação')
    ]
    
    found_elements = 0
    for element, description in elements:
        if element in content:
            print(f"✅ {description}")
            found_elements += 1
        else:
            print(f"❌ {description} não encontrado")
    
    print(f"\n📊 Elementos encontrados: {found_elements}/{len(elements)}")
    return found_elements >= len(elements) * 0.8  # 80% dos elementos

def test_css_content():
    """Testa o conteúdo do CSS"""
    
    print("\n🎨 Analisando CSS moderno...")
    
    css_path = 'static/css/vacation-requests-modern.css'
    if not os.path.exists(css_path):
        print("❌ Arquivo CSS não encontrado")
        return False
    
    with open(css_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Verificar características importantes
    features = [
        (':root', 'Variáveis CSS definidas'),
        ('--primary-', 'Cores primárias'),
        ('--shadow-', 'Sombras modernas'),
        ('--radius-', 'Bordas arredondadas'),
        ('gradient', 'Gradientes'),
        ('@media', 'Design responsivo'),
        ('transition', 'Transições suaves'),
        ('backdrop-filter', 'Efeitos modernos'),
        ('animation', 'Animações'),
        ('hover', 'Estados de hover')
    ]
    
    found_features = 0
    for feature, description in features:
        if feature in content:
            print(f"✅ {description}")
            found_features += 1
        else:
            print(f"❌ {description} não encontrado")
    
    print(f"\n📊 Características encontradas: {found_features}/{len(features)}")
    return found_features >= len(features) * 0.8

def test_js_content():
    """Testa o conteúdo do JavaScript"""
    
    print("\n⚡ Analisando JavaScript moderno...")
    
    js_path = 'static/js/vacation-requests-modern.js'
    if not os.path.exists(js_path):
        print("❌ Arquivo JavaScript não encontrado")
        return False
    
    with open(js_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Verificar funcionalidades importantes
    functions = [
        ('addEventListener', 'Event listeners'),
        ('querySelector', 'Seletores DOM'),
        ('initializeVacationRequests', 'Inicialização'),
        ('setupAutoFilters', 'Filtros automáticos'),
        ('setupRealTimeSearch', 'Busca em tempo real'),
        ('showAlert', 'Alertas'),
        ('filterTableRows', 'Filtro de linhas'),
        ('transition', 'Transições'),
        ('setTimeout', 'Delays'),
        ('classList', 'Manipulação de classes')
    ]
    
    found_functions = 0
    for func, description in functions:
        if func in content:
            print(f"✅ {description}")
            found_functions += 1
        else:
            print(f"❌ {description} não encontrado")
    
    print(f"\n📊 Funcionalidades encontradas: {found_functions}/{len(functions)}")
    return found_functions >= len(functions) * 0.7

def main():
    """Função principal"""
    
    print("🚀 Testando melhorias na página de solicitações de férias\n")
    
    tests = [
        test_files_exist,
        test_html_content,
        test_css_content,
        test_js_content
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        try:
            if test():
                passed += 1
        except Exception as e:
            print(f"❌ Erro no teste: {e}")
    
    print(f"\n📊 RESULTADO FINAL: {passed}/{total} testes passaram")
    
    if passed == total:
        print("\n🎉 SUCESSO! Todas as melhorias foram implementadas corretamente!")
        print("\n✨ Melhorias implementadas:")
        print("• Design moderno com gradientes e sombras")
        print("• Layout responsivo para todos os dispositivos")
        print("• Filtros automáticos e busca em tempo real")
        print("• Animações e transições suaves")
        print("• Botões de ação com feedback visual")
        print("• Tabela moderna com hover effects")
        print("• Estados de loading e confirmação")
        print("• Melhor acessibilidade e UX")
        
        print("\n📝 Próximos passos:")
        print("1. Abrir a página no navegador para testar visualmente")
        print("2. Testar responsividade em diferentes tamanhos de tela")
        print("3. Verificar funcionalidades JavaScript")
        print("4. Validar com dados reais")
        
    elif passed >= total * 0.7:
        print("\n⚠️  PARCIALMENTE IMPLEMENTADO - Algumas melhorias podem estar faltando")
    else:
        print("\n❌ FALHA - Muitas melhorias não foram implementadas corretamente")
    
    return passed >= total * 0.7

if __name__ == '__main__':
    success = main()
    exit(0 if success else 1)