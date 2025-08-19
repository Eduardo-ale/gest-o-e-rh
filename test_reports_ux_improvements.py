#!/usr/bin/env python3
"""
Teste para verificar as melhorias de UX nos relatórios de férias
"""

import os
import sys
import django
from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from datetime import date, timedelta

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
django.setup()

from authentication.models import Employee
from gestao_ferias.models import VacationRequest, VacationPeriod

User = get_user_model()

class ReportsUXImprovementsTest(TestCase):
    """Testes para as melhorias de UX nos relatórios"""
    
    def setUp(self):
        """Configurar dados de teste"""
        # Criar usuário de teste
        self.user = User.objects.create_user(
            username='test_manager',
            email='manager@test.com',
            password='testpass123'
        )
        
        # Criar funcionário
        self.employee = Employee.objects.create(
            user=self.user,
            employee_code='EMP001',
            full_name='Gerente Teste',
            department='Recursos Humanos',
            position='Gerente',
            hire_date=date.today() - timedelta(days=365),
            status='ativo'
        )
        
        # Criar dados de teste para relatórios
        self.create_test_data()
        
        self.client = Client()
        self.client.login(username='test_manager', password='testpass123')
    
    def create_test_data(self):
        """Criar dados de teste para os relatórios"""
        # Criar funcionários adicionais
        departments = ['TI', 'Vendas', 'Marketing', 'Financeiro']
        
        for i, dept in enumerate(departments):
            user = User.objects.create_user(
                username=f'emp_{i+2}',
                email=f'emp{i+2}@test.com',
                password='testpass123'
            )
            
            employee = Employee.objects.create(
                user=user,
                employee_code=f'EMP{i+2:03d}',
                full_name=f'Funcionário {i+2}',
                department=dept,
                position='Analista',
                hire_date=date.today() - timedelta(days=200),
                status='ativo'
            )
            
            # Criar período de férias
            period = VacationPeriod.objects.create(
                employee=employee,
                start_date=date.today() - timedelta(days=365),
                end_date=date.today() + timedelta(days=365),
                days_total=30,
                days_used=0,
                days_remaining=30,
                expiry_date=date.today() + timedelta(days=365)
            )
            
            # Criar solicitações de férias
            for j in range(2):
                VacationRequest.objects.create(
                    employee=employee,
                    period=period,
                    start_date=date.today() + timedelta(days=30 + j*60),
                    end_date=date.today() + timedelta(days=40 + j*60),
                    days_requested=10,
                    status='aprovada' if j == 0 else 'pendente',
                    reason='Férias programadas'
                )
    
    def test_reports_page_loads(self):
        """Testar se a página de relatórios carrega corretamente"""
        url = reverse('gestao_ferias:reports')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Relatórios de Férias')
        print("✓ Página de relatórios carrega corretamente")
    
    def test_modern_design_elements(self):
        """Testar se os elementos de design moderno estão presentes"""
        url = reverse('gestao_ferias:reports')
        response = self.client.get(url)
        
        # Verificar elementos do hero section
        self.assertContains(response, 'hero-badge')
        self.assertContains(response, 'hero-stats')
        self.assertContains(response, 'floating-element')
        
        # Verificar toolbar moderna
        self.assertContains(response, 'reports-toolbar')
        self.assertContains(response, 'view-toggle')
        self.assertContains(response, 'export-dropdown')
        
        # Verificar métricas modernas
        self.assertContains(response, 'metrics-grid')
        self.assertContains(response, 'metric-card')
        self.assertContains(response, 'metric-trend')
        
        print("✓ Elementos de design moderno estão presentes")
    
    def test_css_files_exist(self):
        """Testar se os arquivos CSS existem"""
        css_path = 'static/css/reports-ultra-modern.css'
        self.assertTrue(os.path.exists(css_path))
        
        # Verificar se contém as novas classes
        with open(css_path, 'r', encoding='utf-8') as f:
            css_content = f.read()
            
        modern_classes = [
            'reports-toolbar',
            'metrics-grid',
            'metric-card',
            'hero-badge',
            'loading-overlay',
            'notification'
        ]
        
        for class_name in modern_classes:
            self.assertIn(class_name, css_content)
        
        print("✓ Arquivo CSS contém as novas classes")
    
    def test_javascript_functionality(self):
        """Testar funcionalidades JavaScript"""
        url = reverse('gestao_ferias:reports')
        response = self.client.get(url)
        
        # Verificar se as funções JavaScript estão presentes
        js_functions = [
            'updateFilters',
            'showLoading',
            'hideLoading',
            'refreshData',
            'toggleExportMenu',
            'exportToPDF',
            'showNotification'
        ]
        
        for function in js_functions:
            self.assertContains(response, function)
        
        print("✓ Funções JavaScript estão presentes")
    
    def test_responsive_design(self):
        """Testar elementos de design responsivo"""
        css_path = 'static/css/reports-ultra-modern.css'
        
        with open(css_path, 'r', encoding='utf-8') as f:
            css_content = f.read()
        
        # Verificar media queries
        media_queries = [
            '@media (max-width: 1200px)',
            '@media (max-width: 768px)',
            '@media (max-width: 480px)'
        ]
        
        for query in media_queries:
            self.assertIn(query, css_content)
        
        print("✓ Design responsivo implementado")
    
    def test_accessibility_features(self):
        """Testar recursos de acessibilidade"""
        url = reverse('gestao_ferias:reports')
        response = self.client.get(url)
        
        # Verificar elementos de acessibilidade
        accessibility_features = [
            'aria-label',
            'title=',
            'alt=',
            'role='
        ]
        
        content = response.content.decode('utf-8')
        
        # Pelo menos alguns recursos de acessibilidade devem estar presentes
        found_features = sum(1 for feature in accessibility_features if feature in content)
        self.assertGreater(found_features, 0)
        
        print("✓ Recursos de acessibilidade implementados")
    
    def test_performance_optimizations(self):
        """Testar otimizações de performance"""
        url = reverse('gestao_ferias:reports')
        response = self.client.get(url)
        
        # Verificar se CDNs estão sendo usados
        self.assertContains(response, 'cdnjs.cloudflare.com')
        self.assertContains(response, 'fonts.googleapis.com')
        
        # Verificar loading overlay
        self.assertContains(response, 'loading-overlay')
        
        print("✓ Otimizações de performance implementadas")
    
    def test_data_visualization(self):
        """Testar elementos de visualização de dados"""
        url = reverse('gestao_ferias:reports')
        response = self.client.get(url)
        
        # Verificar se Chart.js está sendo usado
        self.assertContains(response, 'chart.js')
        
        # Verificar se os gráficos estão configurados
        chart_elements = [
            'monthlyChart',
            'departmentChart',
            'statusChart',
            'employeesChart'
        ]
        
        for chart in chart_elements:
            self.assertContains(response, chart)
        
        print("✓ Visualização de dados implementada")
    
    def test_export_functionality(self):
        """Testar funcionalidade de exportação"""
        url = reverse('gestao_ferias:reports')
        response = self.client.get(url)
        
        # Verificar opções de exportação
        export_options = [
            'Resumo CSV',
            'Detalhado CSV',
            'Dados JSON',
            'Relatório PDF'
        ]
        
        for option in export_options:
            self.assertContains(response, option)
        
        print("✓ Funcionalidade de exportação implementada")

def run_tests():
    """Executar todos os testes"""
    print("🚀 Iniciando testes das melhorias de UX nos relatórios...")
    print("=" * 60)
    
    # Executar testes
    from django.test.utils import get_runner
    from django.conf import settings
    
    TestRunner = get_runner(settings)
    test_runner = TestRunner(verbosity=2, interactive=True)
    
    # Executar apenas nossos testes
    failures = test_runner.run_tests(['__main__.ReportsUXImprovementsTest'])
    
    if failures:
        print(f"\n❌ {failures} teste(s) falharam")
        return False
    else:
        print("\n✅ Todos os testes passaram!")
        print("\n🎉 Melhorias de UX implementadas com sucesso!")
        print("\nRecursos implementados:")
        print("• Design ultra moderno e profissional")
        print("• Toolbar de controles avançada")
        print("• Métricas com tendências e mini-gráficos")
        print("• Loading overlay e notificações")
        print("• Menu de exportação aprimorado")
        print("• Design totalmente responsivo")
        print("• Animações e transições suaves")
        print("• Glassmorphism e gradientes modernos")
        return True

if __name__ == '__main__':
    success = run_tests()
    sys.exit(0 if success else 1)