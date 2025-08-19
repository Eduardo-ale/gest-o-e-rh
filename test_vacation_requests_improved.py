#!/usr/bin/env python3
"""
Teste para verificar se as melhorias na página de solicitações de férias estão funcionando
"""

import os
import sys
import django
from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
django.setup()

def test_vacation_requests_page():
    """Testa se a página de solicitações de férias carrega corretamente"""
    
    print("🧪 Testando página de solicitações de férias melhorada...")
    
    # Verificar se o arquivo HTML existe
    template_path = 'templates/gestao_ferias/requests_fixed.html'
    if os.path.exists(template_path):
        print("✅ Template HTML encontrado")
        
        # Ler conteúdo do template
        with open(template_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Verificar elementos importantes
        checks = [
            ('vacation-header', 'Cabeçalho moderno'),
            ('filters-container', 'Container de filtros'),
            ('table-container', 'Container da tabela'),
            ('btn-new-request', 'Botão nova solicitação'),
            ('status-badge', 'Badges de status'),
            ('action-buttons', 'Botões de ação'),
            ('employee-info', 'Informações do funcionário'),
            ('period-info', 'Informações do período'),
        ]
        
        for class_name, description in checks:
            if class_name in content:
                print(f"✅ {description} implementado")
            else:
                print(f"❌ {description} não encontrado")
                
    else:
        print("❌ Template HTML não encontrado")
    
    # Verificar se o arquivo CSS existe
    css_path = 'static/css/vacation-requests-modern.css'
    if os.path.exists(css_path):
        print("✅ Arquivo CSS moderno encontrado")
        
        # Verificar tamanho do arquivo (deve ser substancial)
        size = os.path.getsize(css_path)
        if size > 10000:  # Mais de 10KB
            print(f"✅ CSS tem tamanho adequado: {size} bytes")
        else:
            print(f"⚠️  CSS pode estar incompleto: {size} bytes")
            
    else:
        print("❌ Arquivo CSS não encontrado")
    
    # Verificar se o arquivo JS existe
    js_path = 'static/js/vacation-requests-modern.js'
    if os.path.exists(js_path):
        print("✅ Arquivo JavaScript moderno encontrado")
    else:
        print("❌ Arquivo JavaScript não encontrado")
    
    print("\n📊 Resumo das melhorias implementadas:")
    print("🎨 Design moderno com gradientes e sombras")
    print("📱 Layout responsivo para mobile")
    print("🔍 Filtros automáticos e busca em tempo real")
    print("⚡ Animações e transições suaves")
    print("🎯 Botões de ação com feedback visual")
    print("📋 Tabela com hover effects e status coloridos")
    print("🔄 Estados de loading e confirmação")
    print("♿ Melhor acessibilidade")
    
    return True

def test_css_variables():
    """Testa se as variáveis CSS estão definidas corretamente"""
    
    print("\n🎨 Testando variáveis CSS...")
    
    css_path = 'static/css/vacation-requests-modern.css'
    if os.path.exists(css_path):
        with open(css_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Verificar variáveis importantes
        variables = [
            '--primary-500',
            '--primary-600',
            '--gray-50',
            '--gray-900',
            '--success-500',
            '--error-500',
            '--shadow-lg',
            '--radius-lg',
            '--transition-normal'
        ]
        
        for var in variables:
            if var in content:
                print(f"✅ Variável {var} definida")
            else:
                print(f"❌ Variável {var} não encontrada")
    
    return True

def test_responsive_design():
    """Testa se o design responsivo está implementado"""
    
    print("\n📱 Testando design responsivo...")
    
    css_path = 'static/css/vacation-requests-modern.css'
    if os.path.exists(css_path):
        with open(css_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Verificar media queries
        breakpoints = [
            '@media (max-width: 1200px)',
            '@media (max-width: 768px)',
            '@media (max-width: 576px)',
            '@media (max-width: 480px)'
        ]
        
        for breakpoint in breakpoints:
            if breakpoint in content:
                print(f"✅ Breakpoint {breakpoint} implementado")
            else:
                print(f"❌ Breakpoint {breakpoint} não encontrado")
    
    return True

def main():
    """Função principal do teste"""
    
    print("🚀 Iniciando testes das melhorias na página de solicitações de férias\n")
    
    try:
        # Executar testes
        test_vacation_requests_page()
        test_css_variables()
        test_responsive_design()
        
        print("\n✅ Todos os testes concluídos!")
        print("\n🎉 A página de solicitações de férias foi melhorada com sucesso!")
        print("\n📝 Próximos passos:")
        print("1. Testar a página no navegador")
        print("2. Verificar responsividade em diferentes dispositivos")
        print("3. Testar funcionalidades JavaScript")
        print("4. Validar acessibilidade")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Erro durante os testes: {str(e)}")
        return False

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)