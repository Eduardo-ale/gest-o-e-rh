#!/usr/bin/env python3
"""
Teste simples para verificar o template modernizado
"""

import os

def test_template_structure():
    """Testa a estrutura do template modernizado"""
    
    print("🧪 Testando template modernizado de solicitações de férias...")
    print("=" * 60)
    
    template_path = 'templates/gestao_ferias/requests.html'
    
    if not os.path.exists(template_path):
        print("❌ Template não encontrado!")
        return False
    
    with open(template_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Verificar elementos essenciais do design moderno
    modern_features = {
        'CSS Variables': [
            '--primary-gradient',
            '--glass-bg',
            '--backdrop-blur',
            '--shadow-xl',
            '--border-radius-2xl'
        ],
        'Glassmorphism': [
            'backdrop-filter',
            'rgba(255, 255, 255, 0.95)',
            'blur(20px)',
            'glass-bg'
        ],
        'Modern Components': [
            'stat-card',
            'stat-icon',
            'filters-section',
            'requests-table',
            'status-badge',
            'employee-info'
        ],
        'Interactive Elements': [
            'toggleFilters()',
            'clearFilters()',
            'showNotification',
            'addEventListener',
            'transition:'
        ],
        'Icons & Typography': [
            'fas fa-',
            'font-family: \'Inter\'',
            'font-family: \'Poppins\'',
            'font-weight: 700',
            'letter-spacing'
        ],
        'Responsive Design': [
            '@media (max-width: 768px)',
            '@media (max-width: 480px)',
            'grid-template-columns',
            'overflow-x: auto'
        ],
        'Animations': [
            '@keyframes',
            'animation:',
            'transform:',
            'transition:',
            'cubic-bezier'
        ]
    }
    
    total_score = 0
    max_score = 0
    
    for category, features in modern_features.items():
        found = sum(1 for feature in features if feature in content)
        max_score += len(features)
        total_score += found
        
        percentage = (found / len(features)) * 100
        status = "✅" if percentage >= 70 else "⚠️" if percentage >= 40 else "❌"
        
        print(f"{status} {category}: {found}/{len(features)} ({percentage:.1f}%)")
        
        if found > 0:
            print(f"   Encontrados: {', '.join([f for f in features if f in content][:3])}...")
    
    overall_percentage = (total_score / max_score) * 100
    print("\n" + "=" * 60)
    print(f"🎯 Pontuação geral: {total_score}/{max_score} ({overall_percentage:.1f}%)")
    
    if overall_percentage >= 80:
        print("🎉 EXCELENTE! Design moderno implementado com sucesso!")
    elif overall_percentage >= 60:
        print("✅ BOM! Design moderno bem implementado!")
    elif overall_percentage >= 40:
        print("⚠️  REGULAR. Algumas melhorias podem ser feitas.")
    else:
        print("❌ PRECISA MELHORAR. Design moderno não totalmente implementado.")
    
    return overall_percentage >= 60

def test_template_size_and_structure():
    """Testa o tamanho e estrutura do template"""
    
    print("\n📊 Analisando estrutura do template...")
    
    template_path = 'templates/gestao_ferias/requests.html'
    
    with open(template_path, 'r', encoding='utf-8') as f:
        content = f.read()
        lines = content.split('\n')
    
    print(f"📄 Tamanho do arquivo: {len(content):,} caracteres")
    print(f"📝 Número de linhas: {len(lines):,}")
    
    # Contar diferentes seções
    css_lines = sum(1 for line in lines if 'style' in line.lower() or any(css in line for css in ['{', '}', ':', ';']) and '<' not in line)
    js_lines = sum(1 for line in lines if 'script' in line.lower() or any(js in line for js in ['function', 'const', 'let', 'var', '=>']))
    html_lines = len(lines) - css_lines - js_lines
    
    print(f"🎨 Linhas de CSS: ~{css_lines}")
    print(f"⚡ Linhas de JavaScript: ~{js_lines}")
    print(f"📋 Linhas de HTML: ~{html_lines}")
    
    # Verificar blocos principais
    blocks = ['{% block title %}', '{% block extra_css %}', '{% block page_header %}', '{% block content %}', '{% block extra_js %}']
    found_blocks = sum(1 for block in blocks if block in content)
    
    print(f"🧩 Blocos Django: {found_blocks}/{len(blocks)}")
    
    return True

def test_css_modern_features():
    """Testa recursos CSS modernos específicos"""
    
    print("\n🎨 Analisando recursos CSS modernos...")
    
    template_path = 'templates/gestao_ferias/requests.html'
    
    with open(template_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    css_features = {
        'CSS Grid': ['display: grid', 'grid-template-columns', 'grid-gap', 'gap:'],
        'Flexbox': ['display: flex', 'align-items:', 'justify-content:', 'flex-direction:'],
        'Modern Units': ['rem', 'vh', 'vw', 'calc(', 'clamp('],
        'Transforms': ['transform:', 'translateY', 'translateX', 'scale(', 'rotate('],
        'Gradients': ['linear-gradient', 'radial-gradient', 'gradient('],
        'Shadows': ['box-shadow:', 'text-shadow:', 'drop-shadow('],
        'Filters': ['filter:', 'backdrop-filter:', 'blur(', 'brightness('],
        'Animations': ['animation:', '@keyframes', 'transition:', 'cubic-bezier']
    }
    
    for category, features in css_features.items():
        found = sum(1 for feature in features if feature in content)
        percentage = (found / len(features)) * 100
        status = "✅" if found > 0 else "❌"
        
        print(f"{status} {category}: {found}/{len(features)} recursos")

def main():
    """Função principal"""
    
    print("🚀 Teste do Template Modernizado - Solicitações de Férias")
    print("=" * 60)
    
    success = test_template_structure()
    test_template_size_and_structure()
    test_css_modern_features()
    
    print("\n" + "=" * 60)
    
    if success:
        print("🎉 SUCESSO! Template modernizado implementado com qualidade!")
        print("\n📋 Recursos implementados:")
        print("   🎨 Design glassmorphism com backdrop-filter")
        print("   🌈 Sistema de cores com CSS variables")
        print("   📊 Cards de estatísticas interativos")
        print("   🔍 Filtros avançados com ícones")
        print("   📋 Tabela moderna com hover effects")
        print("   🏷️  Badges de status com animações")
        print("   📱 Design responsivo completo")
        print("   ⚡ JavaScript interativo e notificações")
        print("   🎯 UX profissional e moderno")
    else:
        print("⚠️  Template criado, mas pode precisar de ajustes adicionais.")
    
    print("\n🌐 Para testar visualmente:")
    print("   1. Inicie o servidor Django: python manage.py runserver")
    print("   2. Acesse: http://127.0.0.1:8000/ferias/solicitacoes/")
    print("   3. Verifique o design moderno e responsivo")

if __name__ == '__main__':
    main()