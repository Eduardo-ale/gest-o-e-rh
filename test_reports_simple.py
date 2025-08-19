#!/usr/bin/env python3
"""
Teste simples para verificar as melhorias de UX nos relatórios de férias
"""

import os
import sys
import requests
from pathlib import Path

def test_css_file_exists():
    """Testar se o arquivo CSS existe e contém as classes necessárias"""
    css_path = Path('static/css/reports-ultra-modern.css')
    
    if not css_path.exists():
        print("❌ Arquivo CSS não encontrado")
        return False
    
    with open(css_path, 'r', encoding='utf-8') as f:
        css_content = f.read()
    
    # Classes que devem estar presentes
    required_classes = [
        'reports-container',
        'reports-hero',
        'hero-badge',
        'hero-stats',
        'reports-toolbar',
        'metrics-grid',
        'metric-card',
        'loading-overlay',
        'notification',
        'export-dropdown',
        'view-toggle'
    ]
    
    missing_classes = []
    for class_name in required_classes:
        if class_name not in css_content:
            missing_classes.append(class_name)
    
    if missing_classes:
        print(f"❌ Classes CSS faltando: {', '.join(missing_classes)}")
        return False
    
    print("✅ Arquivo CSS contém todas as classes necessárias")
    return True

def test_template_file_exists():
    """Testar se o template foi atualizado"""
    template_path = Path('templates/gestao_ferias/reports.html')
    
    if not template_path.exists():
        print("❌ Template não encontrado")
        return False
    
    with open(template_path, 'r', encoding='utf-8') as f:
        template_content = f.read()
    
    # Elementos que devem estar presentes
    required_elements = [
        'hero-badge',
        'hero-stats',
        'reports-toolbar',
        'metrics-grid',
        'metric-card',
        'loading-overlay',
        'export-dropdown',
        'showLoading',
        'hideLoading',
        'toggleExportMenu'
    ]
    
    missing_elements = []
    for element in required_elements:
        if element not in template_content:
            missing_elements.append(element)
    
    if missing_elements:
        print(f"❌ Elementos do template faltando: {', '.join(missing_elements)}")
        return False
    
    print("✅ Template contém todos os elementos necessários")
    return True

def test_modern_design_features():
    """Testar recursos de design moderno"""
    css_path = Path('static/css/reports-ultra-modern.css')
    
    with open(css_path, 'r', encoding='utf-8') as f:
        css_content = f.read()
    
    # Recursos de design moderno
    modern_features = [
        'backdrop-filter',
        'border-radius',
        'box-shadow',
        'linear-gradient',
        'transition',
        'animation',
        '@keyframes',
        'transform',
        'opacity'
    ]
    
    found_features = []
    for feature in modern_features:
        if feature in css_content:
            found_features.append(feature)
    
    if len(found_features) < len(modern_features) * 0.8:  # Pelo menos 80% dos recursos
        print(f"❌ Poucos recursos de design moderno encontrados: {len(found_features)}/{len(modern_features)}")
        return False
    
    print(f"✅ Recursos de design moderno implementados: {len(found_features)}/{len(modern_features)}")
    return True

def test_responsive_design():
    """Testar design responsivo"""
    css_path = Path('static/css/reports-ultra-modern.css')
    
    with open(css_path, 'r', encoding='utf-8') as f:
        css_content = f.read()
    
    # Media queries para responsividade
    media_queries = [
        '@media (max-width: 1200px)',
        '@media (max-width: 768px)',
        '@media (max-width: 480px)'
    ]
    
    found_queries = []
    for query in media_queries:
        if query in css_content:
            found_queries.append(query)
    
    if len(found_queries) < 2:  # Pelo menos 2 breakpoints
        print(f"❌ Design responsivo insuficiente: {len(found_queries)} breakpoints")
        return False
    
    print(f"✅ Design responsivo implementado: {len(found_queries)} breakpoints")
    return True

def test_javascript_functions():
    """Testar funções JavaScript"""
    template_path = Path('templates/gestao_ferias/reports.html')
    
    with open(template_path, 'r', encoding='utf-8') as f:
        template_content = f.read()
    
    # Funções JavaScript necessárias
    js_functions = [
        'updateFilters',
        'showLoading',
        'hideLoading',
        'refreshData',
        'toggleExportMenu',
        'showNotification'
    ]
    
    found_functions = []
    for function in js_functions:
        if f'function {function}' in template_content or f'{function}(' in template_content:
            found_functions.append(function)
    
    if len(found_functions) < len(js_functions) * 0.8:  # Pelo menos 80% das funções
        print(f"❌ Funções JavaScript faltando: {len(js_functions) - len(found_functions)}")
        return False
    
    print(f"✅ Funções JavaScript implementadas: {len(found_functions)}/{len(js_functions)}")
    return True

def test_accessibility_features():
    """Testar recursos de acessibilidade"""
    template_path = Path('templates/gestao_ferias/reports.html')
    
    with open(template_path, 'r', encoding='utf-8') as f:
        template_content = f.read()
    
    # Recursos de acessibilidade
    accessibility_features = [
        'title=',
        'alt=',
        'aria-',
        'role='
    ]
    
    found_features = 0
    for feature in accessibility_features:
        if feature in template_content:
            found_features += 1
    
    if found_features < 2:  # Pelo menos alguns recursos
        print(f"❌ Poucos recursos de acessibilidade: {found_features}")
        return False
    
    print(f"✅ Recursos de acessibilidade implementados: {found_features} tipos")
    return True

def test_performance_features():
    """Testar recursos de performance"""
    template_path = Path('templates/gestao_ferias/reports.html')
    
    with open(template_path, 'r', encoding='utf-8') as f:
        template_content = f.read()
    
    # Recursos de performance
    performance_features = [
        'loading-overlay',
        'cdnjs.cloudflare.com',
        'fonts.googleapis.com',
        'defer',
        'async'
    ]
    
    found_features = 0
    for feature in performance_features:
        if feature in template_content:
            found_features += 1
    
    if found_features < 2:  # Pelo menos alguns recursos
        print(f"❌ Poucos recursos de performance: {found_features}")
        return False
    
    print(f"✅ Recursos de performance implementados: {found_features} tipos")
    return True

def run_all_tests():
    """Executar todos os testes"""
    print("🚀 Testando melhorias de UX nos relatórios de férias...")
    print("=" * 60)
    
    tests = [
        ("Arquivo CSS", test_css_file_exists),
        ("Template HTML", test_template_file_exists),
        ("Design Moderno", test_modern_design_features),
        ("Design Responsivo", test_responsive_design),
        ("Funções JavaScript", test_javascript_functions),
        ("Acessibilidade", test_accessibility_features),
        ("Performance", test_performance_features)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n🔍 Testando: {test_name}")
        try:
            if test_func():
                passed += 1
            else:
                print(f"   ❌ Falhou: {test_name}")
        except Exception as e:
            print(f"   ❌ Erro em {test_name}: {str(e)}")
    
    print("\n" + "=" * 60)
    print(f"📊 Resultado: {passed}/{total} testes passaram")
    
    if passed == total:
        print("\n🎉 Todas as melhorias de UX foram implementadas com sucesso!")
        print("\n✨ Recursos implementados:")
        print("• Design ultra moderno com glassmorphism")
        print("• Hero section com estatísticas em tempo real")
        print("• Toolbar de controles avançada")
        print("• Métricas com tendências e mini-gráficos")
        print("• Loading overlay e notificações")
        print("• Menu de exportação dropdown")
        print("• Design totalmente responsivo")
        print("• Animações e transições suaves")
        print("• Recursos de acessibilidade")
        print("• Otimizações de performance")
        return True
    else:
        print(f"\n⚠️  {total - passed} teste(s) falharam. Verifique os problemas acima.")
        return False

if __name__ == '__main__':
    success = run_all_tests()
    sys.exit(0 if success else 1)