#!/usr/bin/env python3
"""
Teste completo para verificar o alinhamento da tabela de solicitações de férias
"""

import os
import sys
import django
from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
import time

# Configuração do Django
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
django.setup()

from gestao_ferias.models import VacationRequest, Employee

class TableAlignmentTest(TestCase):
    def setUp(self):
        """Configuração inicial dos testes"""
        self.client = Client()
        
        # Criar usuário de teste
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123',
            email='test@example.com'
        )
        
        # Criar funcionário de teste
        self.employee = Employee.objects.create(
            user=self.user,
            employee_code='EMP001',
            full_name='Funcionário Teste',
            department='TI',
            position='Desenvolvedor',
            hire_date='2023-01-01'
        )
        
        # Criar algumas solicitações de férias para teste
        self.create_test_vacation_requests()
    
    def create_test_vacation_requests(self):
        """Cria solicitações de férias para teste"""
        from datetime import date, timedelta
        
        statuses = ['PENDENTE', 'APROVADA', 'REJEITADA']
        
        for i in range(10):
            start_date = date.today() + timedelta(days=30 + i*10)
            end_date = start_date + timedelta(days=15)
            
            VacationRequest.objects.create(
                employee=self.employee,
                start_date=start_date,
                end_date=end_date,
                days_requested=15,
                vacation_type='INDIVIDUAL',
                status=statuses[i % 3],
                reason=f'Férias de teste {i+1}'
            )
    
    def test_table_alignment_basic(self):
        """Teste básico de alinhamento da tabela"""
        # Login
        self.client.login(username='testuser', password='testpass123')
        
        # Acessar página de solicitações
        response = self.client.get('/ferias/solicitacoes/')
        
        # Verificar se a página carrega corretamente
        self.assertEqual(response.status_code, 200)
        
        # Verificar se contém os elementos necessários
        self.assertContains(response, 'custom-table')
        self.assertContains(response, 'table-alignment.js')
        self.assertContains(response, 'dataTables')
        
        print("✓ Teste básico de alinhamento passou")

class SeleniumTableAlignmentTest:
    """Testes de alinhamento usando Selenium para verificar o comportamento real"""
    
    def __init__(self):
        self.setup_driver()
        self.setup_test_data()
    
    def setup_driver(self):
        """Configura o driver do Selenium"""
        chrome_options = Options()
        chrome_options.add_argument('--headless')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--window-size=1920,1080')
        
        try:
            self.driver = webdriver.Chrome(options=chrome_options)
            self.wait = WebDriverWait(self.driver, 10)
        except Exception as e:
            print(f"Erro ao configurar Chrome driver: {e}")
            print("Tentando usar Firefox...")
            self.driver = webdriver.Firefox()
            self.wait = WebDriverWait(self.driver, 10)
    
    def setup_test_data(self):
        """Configura dados de teste"""
        from django.contrib.auth.models import User
        from gestao_ferias.models import Employee, VacationRequest
        from datetime import date, timedelta
        
        # Criar usuário se não existir
        user, created = User.objects.get_or_create(
            username='selenium_test',
            defaults={
                'password': 'testpass123',
                'email': 'selenium@test.com'
            }
        )
        
        if created:
            user.set_password('testpass123')
            user.save()
        
        # Criar funcionário se não existir
        employee, created = Employee.objects.get_or_create(
            user=user,
            defaults={
                'employee_code': 'SEL001',
                'full_name': 'Selenium Teste',
                'department': 'QA',
                'position': 'Tester',
                'hire_date': date.today()
            }
        )
        
        # Limpar solicitações antigas
        VacationRequest.objects.filter(employee=employee).delete()
        
        # Criar novas solicitações
        statuses = ['PENDENTE', 'APROVADA', 'REJEITADA']
        for i in range(15):
            start_date = date.today() + timedelta(days=30 + i*10)
            end_date = start_date + timedelta(days=10 + (i % 5))
            
            VacationRequest.objects.create(
                employee=employee,
                start_date=start_date,
                end_date=end_date,
                days_requested=10 + (i % 5),
                vacation_type='INDIVIDUAL',
                status=statuses[i % 3],
                reason=f'Teste Selenium {i+1}'
            )
    
    def test_table_loads_correctly(self):
        """Testa se a tabela carrega corretamente"""
        try:
            # Navegar para a página
            self.driver.get('http://127.0.0.1:8000/ferias/solicitacoes/')
            
            # Aguardar a tabela carregar
            table = self.wait.until(
                EC.presence_of_element_located((By.CLASS_NAME, 'custom-table'))
            )
            
            print("✓ Tabela carregou corretamente")
            return True
            
        except Exception as e:
            print(f"✗ Erro ao carregar tabela: {e}")
            return False
    
    def test_datatables_initialization(self):
        """Testa se o DataTables foi inicializado"""
        try:
            # Aguardar DataTables carregar
            self.wait.until(
                EC.presence_of_element_located((By.CLASS_NAME, 'dataTables_wrapper'))
            )
            
            # Verificar se existem elementos específicos do DataTables
            scroll_head = self.driver.find_element(By.CLASS_NAME, 'dataTables_scrollHead')
            scroll_body = self.driver.find_element(By.CLASS_NAME, 'dataTables_scrollBody')
            
            print("✓ DataTables inicializado corretamente")
            print(f"  - Cabeçalho encontrado: {scroll_head is not None}")
            print(f"  - Corpo encontrado: {scroll_body is not None}")
            
            return True
            
        except Exception as e:
            print(f"✗ Erro na inicialização do DataTables: {e}")
            return False
    
    def test_column_alignment(self):
        """Testa o alinhamento das colunas"""
        try:
            # Aguardar carregamento completo
            time.sleep(3)
            
            # Pegar larguras do cabeçalho
            header_cells = self.driver.find_elements(
                By.CSS_SELECTOR, 
                '.dataTables_scrollHead thead th'
            )
            
            # Pegar larguras do corpo
            body_cells = self.driver.find_elements(
                By.CSS_SELECTOR, 
                '.dataTables_scrollBody tbody tr:first-child td'
            )
            
            if len(header_cells) != len(body_cells):
                print(f"✗ Número de colunas não confere: {len(header_cells)} vs {len(body_cells)}")
                return False
            
            alignment_ok = True
            for i, (header, body) in enumerate(zip(header_cells, body_cells)):
                header_width = header.size['width']
                body_width = body.size['width']
                
                # Tolerância de 5px para diferenças
                if abs(header_width - body_width) > 5:
                    print(f"✗ Coluna {i+1} desalinhada: {header_width}px vs {body_width}px")
                    alignment_ok = False
                else:
                    print(f"✓ Coluna {i+1} alinhada: {header_width}px vs {body_width}px")
            
            return alignment_ok
            
        except Exception as e:
            print(f"✗ Erro ao testar alinhamento: {e}")
            return False
    
    def test_responsive_behavior(self):
        """Testa comportamento responsivo"""
        try:
            # Testar diferentes tamanhos de tela
            sizes = [
                (1920, 1080),  # Desktop
                (1366, 768),   # Laptop
                (768, 1024),   # Tablet
            ]
            
            for width, height in sizes:
                print(f"\nTestando resolução {width}x{height}")
                self.driver.set_window_size(width, height)
                time.sleep(2)
                
                # Verificar se a tabela ainda está visível
                table = self.driver.find_element(By.CLASS_NAME, 'custom-table')
                if not table.is_displayed():
                    print(f"✗ Tabela não visível em {width}x{height}")
                    return False
                
                print(f"✓ Tabela visível em {width}x{height}")
            
            return True
            
        except Exception as e:
            print(f"✗ Erro no teste responsivo: {e}")
            return False
    
    def test_scroll_behavior(self):
        """Testa comportamento do scroll"""
        try:
            # Verificar se o scroll horizontal funciona
            scroll_body = self.driver.find_element(By.CLASS_NAME, 'dataTables_scrollBody')
            
            # Executar scroll
            self.driver.execute_script("arguments[0].scrollLeft = 100;", scroll_body)
            time.sleep(1)
            
            # Verificar se o cabeçalho acompanhou
            scroll_head = self.driver.find_element(By.CLASS_NAME, 'dataTables_scrollHead')
            head_scroll = self.driver.execute_script("return arguments[0].scrollLeft;", scroll_head)
            body_scroll = self.driver.execute_script("return arguments[0].scrollLeft;", scroll_body)
            
            if abs(head_scroll - body_scroll) > 5:
                print(f"✗ Scroll desincronizado: {head_scroll} vs {body_scroll}")
                return False
            
            print("✓ Scroll sincronizado corretamente")
            return True
            
        except Exception as e:
            print(f"✗ Erro no teste de scroll: {e}")
            return False
    
    def run_all_tests(self):
        """Executa todos os testes"""
        print("=== INICIANDO TESTES DE ALINHAMENTO DA TABELA ===\n")
        
        tests = [
            ("Carregamento da tabela", self.test_table_loads_correctly),
            ("Inicialização do DataTables", self.test_datatables_initialization),
            ("Alinhamento das colunas", self.test_column_alignment),
            ("Comportamento responsivo", self.test_responsive_behavior),
            ("Comportamento do scroll", self.test_scroll_behavior),
        ]
        
        results = {}
        for test_name, test_func in tests:
            print(f"\n--- {test_name} ---")
            results[test_name] = test_func()
        
        print("\n=== RESUMO DOS TESTES ===")
        passed = sum(results.values())
        total = len(results)
        
        for test_name, result in results.items():
            status = "✓ PASSOU" if result else "✗ FALHOU"
            print(f"{test_name}: {status}")
        
        print(f"\nResultado final: {passed}/{total} testes passaram")
        
        if passed == total:
            print("🎉 Todos os testes de alinhamento passaram!")
        else:
            print("⚠️  Alguns testes falharam. Verifique o alinhamento da tabela.")
        
        return passed == total
    
    def cleanup(self):
        """Limpa recursos"""
        if hasattr(self, 'driver'):
            self.driver.quit()

def main():
    """Função principal"""
    print("Iniciando testes de alinhamento da tabela...")
    
    # Executar testes Django
    print("\n1. Executando testes Django...")
    from django.test.utils import get_runner
    from django.conf import settings
    
    TestRunner = get_runner(settings)
    test_runner = TestRunner()
    failures = test_runner.run_tests(["__main__.TableAlignmentTest"])
    
    # Executar testes Selenium
    print("\n2. Executando testes Selenium...")
    selenium_test = SeleniumTableAlignmentTest()
    
    try:
        selenium_success = selenium_test.run_all_tests()
    except Exception as e:
        print(f"Erro nos testes Selenium: {e}")
        selenium_success = False
    finally:
        selenium_test.cleanup()
    
    # Resultado final
    print("\n" + "="*50)
    if failures == 0 and selenium_success:
        print("🎉 TODOS OS TESTES PASSARAM!")
        print("A tabela está corretamente alinhada.")
    else:
        print("⚠️  ALGUNS TESTES FALHARAM!")
        print("Verifique o alinhamento da tabela.")
    
    return failures == 0 and selenium_success

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)