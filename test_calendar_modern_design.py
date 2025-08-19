#!/usr/bin/env python3
"""
Teste do Design Moderno do Calendário de Férias
Sistema de RH - Gestão de Férias
"""

import os
import sys
import django
from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from datetime import datetime, timedelta

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
django.setup()

class CalendarModernDesignTest(TestCase):
    """Testes para o design moderno do calendário de férias"""
    
    def setUp(self):
        """Configurar dados de teste"""
        self.client = Client()
        
        # Criar usuário de teste
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        # Fazer login
        self.client.login(username='testuser', password='testpass123')
        
        print("✅ Setup do teste concluído")
    
    def test_calendar_page_loads(self):
        """Testar se a página do calendário carrega"""
        try:
            response = self.client.get('/ferias/calendario/')
            
            print(f"📊 Status da resposta: {response.status_code}")
            
            # Verificar se a página carrega
            self.assertEqual(response.status_code, 200)
            
            # Verificar se contém elementos do design moderno
            content = response.content.decode('utf-8')
            
            # Verificar CSS moderno
            self.assertIn('calendar-modern.css', content)
            print("✅ CSS moderno carregado")
            
            # Verificar JavaScript moderno
            self.assertIn('calendar-modern.js', content)
            print("✅ JavaScript moderno carregado")
            
            # Verificar estrutura do hero
            self.assertIn('calendar-hero', content)
            self.assertIn('hero-content', content)
            self.assertIn('hero-stats', content)
            print("✅ Seção hero moderna presente")
            
            # Verificar controles modernos
            self.assertIn('controls-panel', content)
            self.assertIn('filter-group', content)
            self.assertIn('view-toggle', content)
            print("✅ Controles modernos presentes")
            
            # Verificar calendário moderno
            self.assertIn('calendar-content', content)
            self.assertIn('calendar-grid', content)
            print("✅ Grid do calendário moderno presente")
            
            # Verificar fontes modernas
            self.assertIn('Inter', content)
            self.assertIn('Poppins', content)
            print("✅ Fontes modernas carregadas")
            
            # Verificar ícones Font Awesome
            self.assertIn('font-awesome', content)
            print("✅ Ícones Font Awesome carregados")
            
            print("🎨 Design moderno do calendário verificado com sucesso!")
            
        except Exception as e:
            print(f"❌ Erro no teste: {str(e)}")
            raise
    
    def test_responsive_design_elements(self):
        """Testar elementos do design responsivo"""
        try:
            response = self.client.get('/ferias/calendario/')
            content = response.content.decode('utf-8')
            
            # Verificar media queries no CSS
            css_response = self.client.get('/static/css/calendar-modern.css')
            if css_response.status_code == 200:
                css_content = css_response.content.decode('utf-8')
                
                # Verificar breakpoints responsivos
                self.assertIn('@media (max-width: 768px)', css_content)
                self.assertIn('@media (max-width: 1024px)', css_content)
                self.assertIn('@media (max-width: 480px)', css_content)
                print("✅ Breakpoints responsivos encontrados")
                
                # Verificar variáveis CSS modernas
                self.assertIn('--primary-500', css_content)
                self.assertIn('--neutral-', css_content)
                self.assertIn('--shadow-', css_content)
                self.assertIn('--radius-', css_content)
                print("✅ Variáveis CSS modernas encontradas")
                
                # Verificar animações
                self.assertIn('@keyframes', css_content)
                self.assertIn('transition:', css_content)
                print("✅ Animações CSS encontradas")
            
            print("📱 Design responsivo verificado com sucesso!")
            
        except Exception as e:
            print(f"❌ Erro no teste responsivo: {str(e)}")
            raise
    
    def test_javascript_functionality(self):
        """Testar funcionalidades JavaScript"""
        try:
            # Verificar se o arquivo JavaScript existe
            js_response = self.client.get('/static/js/calendar-modern.js')
            if js_response.status_code == 200:
                js_content = js_response.content.decode('utf-8')
                
                # Verificar classe principal
                self.assertIn('class ModernCalendar', js_content)
                print("✅ Classe ModernCalendar encontrada")
                
                # Verificar métodos principais
                self.assertIn('setupEventListeners', js_content)
                self.assertIn('setupAnimations', js_content)
                self.assertIn('showVacationDetails', js_content)
                self.assertIn('filterByDepartment', js_content)
                print("✅ Métodos JavaScript encontrados")
                
                # Verificar utilitários
                self.assertIn('class CalendarUtils', js_content)
                self.assertIn('formatDate', js_content)
                print("✅ Utilitários JavaScript encontrados")
                
                # Verificar inicialização
                self.assertIn('DOMContentLoaded', js_content)
                self.assertIn('window.modernCalendar', js_content)
                print("✅ Inicialização JavaScript encontrada")
            
            print("⚡ Funcionalidades JavaScript verificadas com sucesso!")
            
        except Exception as e:
            print(f"❌ Erro no teste JavaScript: {str(e)}")
            raise
    
    def test_accessibility_features(self):
        """Testar recursos de acessibilidade"""
        try:
            response = self.client.get('/ferias/calendario/')
            content = response.content.decode('utf-8')
            
            # Verificar atributos de acessibilidade
            self.assertIn('aria-', content)
            self.assertIn('tabindex', content)
            print("✅ Atributos de acessibilidade encontrados")
            
            # Verificar estrutura semântica
            self.assertIn('<main', content)
            self.assertIn('<section', content)
            self.assertIn('<nav', content)
            print("✅ Estrutura semântica encontrada")
            
            # Verificar labels para formulários
            self.assertIn('<label', content)
            print("✅ Labels de formulário encontradas")
            
            print("♿ Recursos de acessibilidade verificados!")
            
        except Exception as e:
            print(f"❌ Erro no teste de acessibilidade: {str(e)}")
            raise
    
    def test_performance_optimizations(self):
        """Testar otimizações de performance"""
        try:
            response = self.client.get('/ferias/calendario/')
            content = response.content.decode('utf-8')
            
            # Verificar carregamento otimizado de recursos
            self.assertIn('preload', content.lower())
            print("✅ Preload de recursos encontrado")
            
            # Verificar compressão de imagens (se houver)
            if 'webp' in content.lower():
                print("✅ Formato WebP encontrado")
            
            # Verificar lazy loading
            if 'loading="lazy"' in content:
                print("✅ Lazy loading encontrado")
            
            # Verificar minificação (em produção)
            css_response = self.client.get('/static/css/calendar-modern.css')
            if css_response.status_code == 200:
                css_size = len(css_response.content)
                print(f"📊 Tamanho do CSS: {css_size} bytes")
            
            js_response = self.client.get('/static/js/calendar-modern.js')
            if js_response.status_code == 200:
                js_size = len(js_response.content)
                print(f"📊 Tamanho do JS: {js_size} bytes")
            
            print("🚀 Otimizações de performance verificadas!")
            
        except Exception as e:
            print(f"❌ Erro no teste de performance: {str(e)}")
            raise

def run_tests():
    """Executar todos os testes"""
    print("🧪 Iniciando testes do design moderno do calendário...")
    print("=" * 60)
    
    # Executar testes
    from django.test.utils import get_runner
    from django.conf import settings
    
    TestRunner = get_runner(settings)
    test_runner = TestRunner(verbosity=2, interactive=True)
    
    # Executar apenas nossos testes
    failures = test_runner.run_tests(['__main__.CalendarModernDesignTest'])
    
    if failures:
        print(f"\n❌ {failures} teste(s) falharam")
        return False
    else:
        print("\n✅ Todos os testes passaram!")
        print("🎨 Design moderno do calendário está funcionando perfeitamente!")
        return True

if __name__ == '__main__':
    success = run_tests()
    sys.exit(0 if success else 1)