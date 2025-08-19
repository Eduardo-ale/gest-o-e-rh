#!/usr/bin/env python3
"""
Teste das correções visuais aplicadas
"""

import os

def test_visual_fixes():
    """Testa se as correções visuais foram aplicadas"""
    
    print("🎨 Testando Correções Visuais")
    print("=" * 40)
    
    template_path = 'templates/gestao_ferias/requests.html'
    
    if not os.path.exists(template_path):
        print("❌ Template não encontrado!")
        return False
    
    with open(template_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Verificar correções aplicadas
    fixes = {
        'Grid Layout': [
            'grid-template-columns: repeat(auto-fit, minmax(200px, 1fr))',
            'gap: 1.5rem',
            'max-width: 1200px'
        ],
        'Card Styling': [
            'background: rgba(255, 255, 255, 0.95)',
            'backdrop-filter: blur(20px)',
            'border-radius: 20px',
            'min-height: 160px'
        ],
        'Icon Styling': [
            'width: 60px',
            'height: 60px',
            'border-radius: 16px',
            'background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%)'
        ],
        'Typography': [
            'font-size: 2.5rem',
            'font-weight: 800',
            'color: #2563eb',
            'font-family: \'Poppins\''
        ],
        'Color Variants': [
            'color: #d97706',
            'color: #059669',
            'color: #0ea5e9',
            'color: #dc2626'
        ]
    }
    
    print("🔍 Verificando correções aplicadas:")
    
    total_fixes = 0
    applied_fixes = 0
    
    for category, items in fixes.items():
        found = sum(1 for item in items if item in content)
        total_fixes += len(items)
        applied_fixes += found
        
        percentage = (found / len(items)) * 100
        status = "✅" if percentage >= 75 else "⚠️" if percentage >= 50 else "❌"
        
        print(f"   {status} {category}: {found}/{len(items)} ({percentage:.1f}%)")
    
    # Verificar elementos específicos que devem estar presentes
    required_elements = [
        'stats-grid',
        'stat-card',
        'stat-icon',
        'stat-number',
        'stat-label',
        'filters-section',
        'requests-table'
    ]
    
    print(f"\n📋 Verificando elementos essenciais:")
    elements_found = 0
    
    for element in required_elements:
        if element in content:
            elements_found += 1
            print(f"   ✅ {element}")
        else:
            print(f"   ❌ {element}")
    
    # Verificar responsividade
    responsive_features = [
        '@media (max-width: 1200px)',
        '@media (max-width: 768px)',
        '@media (max-width: 480px)',
        'grid-template-columns: repeat(3, 1fr)',
        'grid-template-columns: repeat(2, 1fr)',
        'grid-template-columns: 1fr'
    ]
    
    print(f"\n📱 Verificando responsividade:")
    responsive_found = sum(1 for feature in responsive_features if feature in content)
    responsive_percentage = (responsive_found / len(responsive_features)) * 100
    
    print(f"   Recursos responsivos: {responsive_found}/{len(responsive_features)} ({responsive_percentage:.1f}%)")
    
    # Resultado final
    overall_percentage = (applied_fixes / total_fixes) * 100
    elements_percentage = (elements_found / len(required_elements)) * 100
    
    print(f"\n" + "=" * 40)
    print(f"📊 Resumo das Correções:")
    print(f"   Correções CSS: {overall_percentage:.1f}%")
    print(f"   Elementos: {elements_percentage:.1f}%")
    print(f"   Responsividade: {responsive_percentage:.1f}%")
    
    success = (overall_percentage >= 75 and 
              elements_percentage >= 85 and 
              responsive_percentage >= 75)
    
    if success:
        print(f"\n🎉 CORREÇÕES APLICADAS COM SUCESSO!")
        print(f"✅ Layout corrigido")
        print(f"✅ Estilos modernos aplicados")
        print(f"✅ Responsividade mantida")
        print(f"\n🌐 Teste visual:")
        print(f"   python manage.py runserver")
        print(f"   http://127.0.0.1:8000/ferias/solicitacoes/")
        print(f"\n💡 Principais melhorias:")
        print(f"   • Cards com altura mínima definida")
        print(f"   • Grid layout otimizado")
        print(f"   • Cores mais consistentes")
        print(f"   • Glassmorphism aprimorado")
    else:
        print(f"\n⚠️  Algumas correções podem precisar de ajustes")
        if overall_percentage < 75:
            print(f"   • Verificar aplicação das correções CSS")
        if elements_percentage < 85:
            print(f"   • Verificar elementos essenciais")
        if responsive_percentage < 75:
            print(f"   • Verificar responsividade")
    
    return success

if __name__ == '__main__':
    test_visual_fixes()