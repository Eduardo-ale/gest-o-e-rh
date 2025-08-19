"""
Testes de Usabilidade - Sistema de Gestão de RH
Validação da experiência do usuário e interface
"""

import pytest
from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from datetime import datetime, date, timedelta
import json
import time

from authentication.models import UserProfile
from admissao.models import Employee
from tests.factories.user_factory import UserFactory


class UsabilityTestBase(TestCase):
    """Classe base para testes de usabilidade"""
    
    def setUp(self):
        self.client = Client()
        
        # Criar usuários para diferentes perfis
        self.hr_user = UserFactory(username='rh_usability')
        self.hr_profile = UserProfile.objects.create(
            user=self.hr_user,
            role='rh',
            department='Recursos Humanos'
        )
        
        self.employee_user = UserFactory(username='funcionario_usability')
        self.employee_profile = UserProfile.objects.create(
            user=self.employee_user,
            role='funcionario',
            department='Vendas'
        )
        
        self.employee = Employee.objects.create(
            user_profile=self.employee_profile,
            employee_code='EMP_UX_001',
            full_name='João Usabilidade',
            cpf='12345678901',
            pis='12345678901',
            birth_date=date(1990, 1, 1),
            email='joao.ux@empresa.com',
            phone='11999999999',
            hire_date=date.today() - timedelta(days=365),
            base_salary=3000.00,
            department='Vendas',
            position='Vendedor'
        )


class TestNavigationUsability(UsabilityTestBase):
    """Testes de usabilidade da navegação"""
    
    def test_main_navigation_accessibility(self):
        """Teste de acessibilidade da navegação principal"""
        self.client.force_login(self.hr_user)
        
        response = self.client.get(reverse('sistema_rh:dashboard'))
        content = response.content.decode('utf-8')
        
        # Verificar elementos de navegação
        self.assertIn('nav', content, "Deve ter elemento de navegação")
        self.assertIn('role="navigation"', content, "Navegação deve ter role ARIA")
        self.assertIn('aria-label', content, "Links devem ter labels descritivos")
        
    def test_breadcrumb_navigation(self):
        """Teste de navegação breadcrumb"""
        self.client.force_login(self.hr_user)
        
        # Navegar para página interna
        response = self.client.get(reverse('admissao:hiring_process_detail', args=[1]))
        
        if response.status_code == 200:
            content = response.content.decode('utf-8')
            self.assertIn('breadcrumb', content, "Páginas internas devem ter breadcrumb")
            
    def test_mobile_navigation(self):
        """Teste de navegação mobile"""
        self.client.force_login(self.hr_user)
        
        # Simular acesso mobile
        response = self.client.get(
            reverse('sistema_rh:dashboard'),
            HTTP_USER_AGENT='Mozilla/5.0 (iPhone; CPU iPhone OS 14_0 like Mac OS X)'
        )
        
        content = response.content.decode('utf-8')
        
        # Verificar elementos mobile
        self.assertIn('viewport', content, "Deve ter meta viewport para mobile")
        self.assertIn('hamburger', content.lower(), "Deve ter menu hamburger para mobile")


class TestFormUsability(UsabilityTestBase):
    """Testes de usabilidade de formulários"""
    
    def test_form_validation_feedback(self):
        """Teste de feedback de validação em formulários"""
        self.client.force_login(self.hr_user)
        
        # Enviar formulário com dados inválidos
        invalid_data = {
            'candidate_name': '',  # Campo obrigatório vazio
            'cpf': '123',  # CPF inválido
            'email': 'email_invalido',  # Email inválido
            'base_salary': -1000  # Salário negativo
        }
        
        response = self.client.post(
            reverse('admissao:create_hiring_process'),
            data=invalid_data
        )
        
        if response.status_code == 400:
            data = response.json()
            
            # Verificar se erros são informativos
            self.assertIn('errors', data)
            self.assertTrue(len(data['errors']) > 0)
            
            # Verificar se mensagens são em português
            for field, errors in data['errors'].items():
                for error in errors:
                    self.assertIsInstance(error, str)
                    self.assertGreater(len(error), 5, "Mensagens de erro devem ser descritivas")
                    
    def test_form_field_labels(self):
        """Teste de labels descritivos em formulários"""
        self.client.force_login(self.hr_user)
        
        response = self.client.get(reverse('admissao:create_hiring_process'))
        content = response.content.decode('utf-8')
        
        # Verificar labels obrigatórios
        required_labels = [
            'Nome completo',
            'CPF',
            'Email',
            'Cargo',
            'Departamento',
            'Salário'
        ]
        
        for label in required_labels:
            self.assertIn(label, content, f"Formulário deve ter label '{label}'")
            
    def test_form_input_masks(self):
        """Teste de máscaras de entrada em campos"""
        self.client.force_login(self.hr_user)
        
        response = self.client.get(reverse('admissao:create_hiring_process'))
        content = response.content.decode('utf-8')
        
        # Verificar se campos têm máscaras apropriadas
        self.assertIn('data-mask', content, "Campos devem ter máscaras de entrada")
        self.assertIn('cpf-mask', content, "Campo CPF deve ter máscara")
        self.assertIn('phone-mask', content, "Campo telefone deve ter máscara")


class TestResponseTimeUsability(UsabilityTestBase):
    """Testes de tempo de resposta para usabilidade"""
    
    def test_page_load_performance(self):
        """Teste de performance de carregamento de páginas"""
        self.client.force_login(self.hr_user)
        
        critical_pages = [
            reverse('sistema_rh:dashboard'),
            reverse('controle_ponto:record_time'),
            reverse('admissao:hiring_list'),
            reverse('folha_pagamento:payroll_list')
        ]
        
        for page_url in critical_pages:
            start_time = time.time()
            response = self.client.get(page_url)
            end_time = time.time()
            
            load_time = end_time - start_time
            
            # Páginas críticas devem carregar em menos de 2 segundos
            self.assertLess(
                load_time, 
                2.0, 
                f"Página {page_url} demorou {load_time:.2f}s (limite: 2s)"
            )
            
    def test_ajax_response_time(self):
        """Teste de tempo de resposta de requisições AJAX"""
        self.client.force_login(self.hr_user)
        
        # Testar endpoint de busca de funcionários
        start_time = time.time()
        response = self.client.get(
            reverse('admissao:search_employees'),
            data={'q': 'João'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        end_time = time.time()
        
        response_time = end_time - start_time
        
        # Requisições AJAX devem responder em menos de 1 segundo
        self.assertLess(
            response_time,
            1.0,
            f"Busca AJAX demorou {response_time:.2f}s (limite: 1s)"
        )


class TestErrorHandlingUsability(UsabilityTestBase):
    """Testes de usabilidade no tratamento de erros"""
    
    def test_user_friendly_error_messages(self):
        """Teste de mensagens de erro amigáveis"""
        self.client.force_login(self.hr_user)
        
        # Tentar acessar recurso inexistente
        response = self.client.get(reverse('admissao:hiring_process_detail', args=[99999]))
        
        self.assertEqual(response.status_code, 404)
        
        if hasattr(response, 'content'):
            content = response.content.decode('utf-8')
            
            # Verificar se página de erro é amigável
            self.assertIn('não encontrado', content.lower())
            self.assertIn('voltar', content.lower())
            self.assertNotIn('500', content)  # Não deve mostrar códigos técnicos
            
    def test_validation_error_positioning(self):
        """Teste de posicionamento de erros de validação"""
        self.client.force_login(self.hr_user)
        
        # Enviar formulário com erro
        response = self.client.post(
            reverse('admissao:create_hiring_process'),
            data={'cpf': '123'}  # CPF inválido
        )
        
        if response.status_code == 400:
            content = response.content.decode('utf-8') if hasattr(response, 'content') else ''
            
            # Verificar se erros aparecem próximos aos campos
            self.assertIn('error', content.lower())
            self.assertIn('cpf', content.lower())


class TestAccessibilityUsability(UsabilityTestBase):
    """Testes de usabilidade para acessibilidade"""
    
    def test_keyboard_navigation(self):
        """Teste de navegação por teclado"""
        self.client.force_login(self.hr_user)
        
        response = self.client.get(reverse('sistema_rh:dashboard'))
        content = response.content.decode('utf-8')
        
        # Verificar elementos focáveis
        self.assertIn('tabindex', content, "Elementos devem ser navegáveis por teclado")
        self.assertIn('focus', content, "Deve ter estilos de foco visíveis")
        
    def test_screen_reader_compatibility(self):
        """Teste de compatibilidade com leitores de tela"""
        self.client.force_login(self.hr_user)
        
        response = self.client.get(reverse('admissao:hiring_list'))
        content = response.content.decode('utf-8')
        
        # Verificar atributos ARIA
        aria_attributes = [
            'aria-label',
            'aria-describedby',
            'role',
            'aria-expanded'
        ]
        
        for attr in aria_attributes:
            self.assertIn(attr, content, f"Página deve ter atributo {attr} para leitores de tela")
            
    def test_color_contrast_indicators(self):
        """Teste de indicadores de contraste de cores"""
        self.client.force_login(self.hr_user)
        
        response = self.client.get(reverse('sistema_rh:dashboard'))
        content = response.content.decode('utf-8')
        
        # Verificar se não depende apenas de cores para informação
        self.assertIn('icon', content.lower(), "Deve usar ícones além de cores")
        self.assertIn('text', content.lower(), "Deve ter texto descritivo")


class TestMobileUsability(UsabilityTestBase):
    """Testes de usabilidade mobile"""
    
    def test_touch_target_sizes(self):
        """Teste de tamanho de alvos de toque"""
        self.client.force_login(self.employee_user)
        
        # Testar página de registro de ponto (crítica para mobile)
        response = self.client.get(
            reverse('controle_ponto:record_time'),
            HTTP_USER_AGENT='Mozilla/5.0 (iPhone; CPU iPhone OS 14_0 like Mac OS X)'
        )
        
        content = response.content.decode('utf-8')
        
        # Verificar se botões têm tamanho adequado para toque
        self.assertIn('btn-lg', content, "Botões devem ter tamanho adequado para toque")
        self.assertIn('touch-target', content, "Deve ter classe para alvos de toque")
        
    def test_mobile_form_usability(self):
        """Teste de usabilidade de formulários em mobile"""
        self.client.force_login(self.hr_user)
        
        response = self.client.get(
            reverse('admissao:create_hiring_process'),
            HTTP_USER_AGENT='Mozilla/5.0 (Android; Mobile)'
        )
        
        content = response.content.decode('utf-8')
        
        # Verificar otimizações mobile
        self.assertIn('inputmode', content, "Campos devem ter inputmode apropriado")
        self.assertIn('autocomplete', content, "Campos devem ter autocomplete")
        
    def test_offline_functionality_indicators(self):
        """Teste de indicadores de funcionalidade offline"""
        self.client.force_login(self.employee_user)
        
        response = self.client.get(reverse('controle_ponto:record_time'))
        content = response.content.decode('utf-8')
        
        # Verificar indicadores de status offline
        self.assertIn('offline', content.lower(), "Deve indicar capacidade offline")
        self.assertIn('sync', content.lower(), "Deve mostrar status de sincronização")


class TestWorkflowUsability(UsabilityTestBase):
    """Testes de usabilidade de fluxos de trabalho"""
    
    def test_hiring_process_flow_clarity(self):
        """Teste de clareza no fluxo de contratação"""
        self.client.force_login(self.hr_user)
        
        # Iniciar processo de contratação
        response = self.client.get(reverse('admissao:create_hiring_process'))
        content = response.content.decode('utf-8')
        
        # Verificar indicadores de progresso
        self.assertIn('step', content.lower(), "Deve mostrar etapas do processo")
        self.assertIn('progress', content.lower(), "Deve ter barra de progresso")
        
    def test_vacation_request_flow(self):
        """Teste de fluxo de solicitação de férias"""
        self.client.force_login(self.employee_user)
        
        response = self.client.get(reverse('gestao_ferias:request_vacation'))
        content = response.content.decode('utf-8')
        
        # Verificar clareza do processo
        self.assertIn('saldo', content.lower(), "Deve mostrar saldo de férias")
        self.assertIn('período', content.lower(), "Deve mostrar período disponível")
        
    def test_payroll_processing_feedback(self):
        """Teste de feedback durante processamento de folha"""
        self.client.force_login(self.hr_user)
        
        response = self.client.get(reverse('folha_pagamento:process_payroll_view'))
        content = response.content.decode('utf-8')
        
        # Verificar feedback de progresso
        self.assertIn('loading', content.lower(), "Deve ter indicador de carregamento")
        self.assertIn('status', content.lower(), "Deve mostrar status do processamento")


class TestDataVisualizationUsability(UsabilityTestBase):
    """Testes de usabilidade de visualização de dados"""
    
    def test_dashboard_chart_accessibility(self):
        """Teste de acessibilidade de gráficos no dashboard"""
        self.client.force_login(self.hr_user)
        
        response = self.client.get(reverse('relatorios_gerenciais:dashboard'))
        content = response.content.decode('utf-8')
        
        # Verificar acessibilidade de gráficos
        self.assertIn('chart', content.lower(), "Deve ter gráficos")
        self.assertIn('alt', content, "Gráficos devem ter texto alternativo")
        
    def test_report_export_usability(self):
        """Teste de usabilidade de exportação de relatórios"""
        self.client.force_login(self.hr_user)
        
        response = self.client.get(reverse('relatorios_gerenciais:export_options'))
        content = response.content.decode('utf-8')
        
        # Verificar opções claras de exportação
        self.assertIn('excel', content.lower(), "Deve ter opção Excel")
        self.assertIn('pdf', content.lower(), "Deve ter opção PDF")
        self.assertIn('formato', content.lower(), "Deve explicar formatos")


class TestHelpAndDocumentationUsability(UsabilityTestBase):
    """Testes de usabilidade de ajuda e documentação"""
    
    def test_contextual_help_availability(self):
        """Teste de disponibilidade de ajuda contextual"""
        self.client.force_login(self.hr_user)
        
        # Testar páginas principais
        pages = [
            reverse('admissao:create_hiring_process'),
            reverse('controle_ponto:record_time'),
            reverse('folha_pagamento:process_payroll_view')
        ]
        
        for page_url in pages:
            response = self.client.get(page_url)
            if response.status_code == 200:
                content = response.content.decode('utf-8')
                
                # Verificar elementos de ajuda
                help_indicators = ['help', 'ajuda', '?', 'tooltip', 'hint']
                has_help = any(indicator in content.lower() for indicator in help_indicators)
                
                self.assertTrue(
                    has_help,
                    f"Página {page_url} deve ter indicadores de ajuda"
                )
                
    def test_error_recovery_guidance(self):
        """Teste de orientação para recuperação de erros"""
        self.client.force_login(self.hr_user)
        
        # Simular erro de validação
        response = self.client.post(
            reverse('admissao:create_hiring_process'),
            data={'invalid': 'data'}
        )
        
        if response.status_code == 400:
            content = response.content.decode('utf-8') if hasattr(response, 'content') else ''
            
            # Verificar orientações de correção
            recovery_terms = ['corrija', 'verifique', 'tente', 'exemplo']
            has_guidance = any(term in content.lower() for term in recovery_terms)
            
            self.assertTrue(
                has_guidance,
                "Erros devem incluir orientações de correção"
            )


if __name__ == '__main__':
    pytest.main([__file__])