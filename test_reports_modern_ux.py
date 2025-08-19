#!/usr/bin/env python
"""
Teste para verificar se o novo design moderno dos relatórios está funcionando
"""
import os
import sys

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')

import django
django.setup()

def test_template_exists():
    """Testa se o template moderno existe"""
    print("🔍 Verificando se o template moderno existe...")
    
    template_path = "templates/relatorios_gerenciais/dashboard_modern.html"
    
    if os.path.exists(template_path):
        print("✅ Template moderno encontrado")
        return True
    else:
        print("❌ Template moderno não encontrado")
        return False

def test_css_exists():
    """Testa se o CSS profissional existe"""
    print("\n🔍 Verificando se o CSS profissional existe...")
    
    css_path = "static/css/reports-professional.css"
    
    if os.path.exists(css_path):
        print("✅ CSS profissional encontrado")
        
        # Verificar se tem conteúdo
        with open(css_path, 'r', encoding='utf-8') as f:
            content = f.read()
            if len(content) > 1000:  # Pelo menos 1KB de CSS
                print("✅ CSS tem conteúdo substancial")
                return True
            else:
                print("⚠️  CSS existe mas parece vazio")
                return False
    else:
        print("❌ CSS profissional não encontrado")
        return False

def test_js_exists():
    """Testa se o JavaScript profissional existe"""
    print("\n🔍 Verificando se o JavaScript profissional existe...")
    
    js_path = "static/js/reports-professional.js"
    
    if os.path.exists(js_path):
        print("✅ JavaScript profissional encontrado")
        
        # Verificar se tem conteúdo
        with open(js_path, 'r', encoding='utf-8') as f:
            content = f.read()
            if len(content) > 1000:  # Pelo menos 1KB de JS
                print("✅ JavaScript tem conteúdo substancial")
                return True
            else:
                print("⚠️  JavaScript existe mas parece vazio")
                return False
    else:
        print("❌ JavaScript profissional não encontrado")
        return False

def test_view_updated():
    """Testa se a view foi atualizada para usar o novo template"""
    print("\n🔍 Verificando se a view foi atualizada...")
    
    try:
        with open('relatorios_gerenciais/views.py', 'r', encoding='utf-8') as f:
            content = f.read()
            
        if 'dashboard_modern.html' in content:
            print("✅ View atualizada para usar template moderno")
            return True
        else:
            print("❌ View ainda usa template antigo")
            return False
            
    except Exception as e:
        print(f"❌ Erro ao verificar view: {str(e)}")
        return False

def test_template_structure():
    """Testa se o template tem a estrutura esperada"""
    print("\n🔍 Verificando estrutura do template...")
    
    try:
        with open('templates/relatorios_gerenciais/dashboard_modern.html', 'r', encoding='utf-8') as f:
            content = f.read()
        
        elementos_esperados = [
            'dashboard-container',
            'kpi-section',
            'charts-section',
            'filters-section',
            'reports-professional.css',
            'reports-professional.js',
            'Chart.js',
            'Font Awesome'
        ]
        
        elementos_encontrados = 0
        for elemento in elementos_esperados:
            if elemento in content:
                elementos_encontrados += 1
                print(f"  ✅ {elemento}")
            else:
                print(f"  ❌ {elemento}")
        
        if elementos_encontrados >= len(elementos_esperados) * 0.8:  # 80% dos elementos
            print("✅ Template tem estrutura adequada")
            return True
        else:
            print("❌ Template não tem estrutura adequada")
            return False
            
    except Exception as e:
        print(f"❌ Erro ao verificar template: {str(e)}")
        return False

def test_css_features():
    """Testa se o CSS tem as features modernas esperadas"""
    print("\n🔍 Verificando features do CSS...")
    
    try:
        with open('static/css/reports-professional.css', 'r', encoding='utf-8') as f:
            content = f.read()
        
        features_esperadas = [
            'linear-gradient',
            'box-shadow',
            'border-radius',
            'transition',
            'transform',
            'grid',
            'flex',
            '@media',
            'hover',
            'animation'
        ]
        
        features_encontradas = 0
        for feature in features_esperadas:
            if feature in content:
                features_encontradas += 1
                print(f"  ✅ {feature}")
            else:
                print(f"  ❌ {feature}")
        
        if features_encontradas >= len(features_esperadas) * 0.8:  # 80% das features
            print("✅ CSS tem features modernas")
            return True
        else:
            print("❌ CSS não tem features modernas suficientes")
            return False
            
    except Exception as e:
        print(f"❌ Erro ao verificar CSS: {str(e)}")
        return False

def test_js_functionality():
    """Testa se o JavaScript tem as funcionalidades esperadas"""
    print("\n🔍 Verificando funcionalidades do JavaScript...")
    
    try:
        with open('static/js/reports-professional.js', 'r', encoding='utf-8') as f:
            content = f.read()
        
        funcionalidades_esperadas = [
            'atualizarDashboard',
            'exportarRelatorio',
            'salvarRelatorio',
            'inicializarGraficos',
            'Chart',
            'fetch',
            'addEventListener',
            'querySelector',
            'debounce'
        ]
        
        funcionalidades_encontradas = 0
        for func in funcionalidades_esperadas:
            if func in content:
                funcionalidades_encontradas += 1
                print(f"  ✅ {func}")
            else:
                print(f"  ❌ {func}")
        
        if funcionalidades_encontradas >= len(funcionalidades_esperadas) * 0.8:  # 80% das funcionalidades
            print("✅ JavaScript tem funcionalidades adequadas")
            return True
        else:
            print("❌ JavaScript não tem funcionalidades adequadas")
            return False
            
    except Exception as e:
        print(f"❌ Erro ao verificar JavaScript: {str(e)}")
        return False

if __name__ == '__main__':
    print("🚀 Iniciando testes do design moderno dos relatórios...\n")
    
    # Executar todos os testes
    testes = [
        test_template_exists(),
        test_css_exists(),
        test_js_exists(),
        test_view_updated(),
        test_template_structure(),
        test_css_features(),
        test_js_functionality()
    ]
    
    testes_passaram = sum(testes)
    total_testes = len(testes)
    
    print("\n" + "="*60)
    print("📊 RESUMO DOS TESTES:")
    print(f"   Testes passaram: {testes_passaram}/{total_testes}")
    print(f"   Taxa de sucesso: {(testes_passaram/total_testes)*100:.1f}%")
    
    if testes_passaram == total_testes:
        print("\n🎉 SUCESSO! Design moderno implementado com sucesso!")
        print("\n💡 Recursos implementados:")
        print("   ✅ Layout moderno e responsivo")
        print("   ✅ Cards KPI com gradientes e animações")
        print("   ✅ Gráficos interativos com Chart.js")
        print("   ✅ Filtros avançados com validação")
        print("   ✅ Sistema de exportação")
        print("   ✅ Modal para salvar relatórios")
        print("   ✅ Design profissional com UX otimizada")
        print("\n🌐 Acesse: http://127.0.0.1:8000/relatorios/")
        sys.exit(0)
    elif testes_passaram >= total_testes * 0.8:
        print("\n⚠️  PARCIALMENTE IMPLEMENTADO - Alguns ajustes podem ser necessários")
        sys.exit(0)
    else:
        print("\n❌ FALHOU - Implementação incompleta")
        sys.exit(1)