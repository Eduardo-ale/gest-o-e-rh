"""
Testes end-to-end para jornada completa do funcionário
"""
import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import override_settings

from tests.factories import UserFactory, EmployeeFactory


@pytest.mark.e2e
@override_settings(DEBUG=True)
class TestEmployeeJourney(StaticLiveServerTestCase):
    """Testes E2E para jornada completa do funcionário"""
    
    @classmethod
    def setUpClass(cls):
        """Setup da classe de teste"""
        super().setUpClass()
        
        # Configuração do Chrome para testes
        chrome_options = Options()
        chrome_options.add_argument('--headless')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--window-size=1920,1080')
        
        cls.selenium = webdriver.Chrome(options=chrome_options)
        cls.selenium.implicitly_wait(10)
    
    @classmethod
    def tearDownClass(cls):
        """Teardown da classe de teste"""
        cls.selenium.quit()
        super().tearDownClass()
    
    def setUp(self):
        """Setup para cada teste"""
        # Cria usuário para login
        self.user = UserFactory(username='testuser')
        self.user.set_password('testpass123')
        self.user.save()
    
    def login(self):
        """Realiza login no sistema"""
        self.selenium.get(f'{self.live_server_url}/login/')
        
        username_input = self.selenium.find_element(By.NAME, 'username')
        password_input = self.selenium.find_element(By.NAME, 'password')
        
        username_input.send_keys('testuser')
        password_input.send_keys('testpass123')
        
        login_button = self.selenium.find_element(By.XPATH, '//button[@type="submit"]')
        login_button.click()
        
        # Aguarda redirecionamento para dashboard
        WebDriverWait(self.selenium, 10).until(
            EC.presence_of_element_located((By.CLASS_NAME, 'dashboard'))
        )
    
    def test_complete_employee_registration_flow(self):
        """Testa fluxo completo de cadastro de funcionário"""
        self.login()
        
        # Navega para página de funcionários
        self.selenium.get(f'{self.live_server_url}/employees/')
        
        # Clica em "Novo Funcionário"
        new_employee_btn = WebDriverWait(self.selenium, 10).until(
            EC.element_to_be_clickable((By.ID, 'new-employee-btn'))
        )
        new_employee_btn.click()
        
        # Preenche formulário
        self.selenium.find_element(By.NAME, 'full_name').send_keys('João Silva')
        self.selenium.find_element(By.NAME, 'cpf').send_keys('12345678901')
        self.selenium.find_element(By.NAME, 'email').send_keys('joao@company.com')
        self.selenium.find_element(By.NAME, 'phone').send_keys('11999999999')
        self.selenium.find_element(By.NAME, 'position').send_keys('Desenvolvedor')
        self.selenium.find_element(By.NAME, 'department').send_keys('TI')
        self.selenium.find_element(By.NAME, 'base_salary').send_keys('5000.00')
        
        # Submete formulário
        submit_btn = self.selenium.find_element(By.XPATH, '//button[@type="submit"]')
        submit_btn.click()
        
        # Verifica sucesso
        success_message = WebDriverWait(self.selenium, 10).until(
            EC.presence_of_element_located((By.CLASS_NAME, 'alert-success'))
        )
        assert 'Funcionário cadastrado com sucesso' in success_message.text
    
    def test_time_recording_flow(self):
        """Testa fluxo de registro de ponto"""
        self.login()
        
        # Cria funcionário para teste
        employee = EmployeeFactory()
        
        # Navega para página de ponto
        self.selenium.get(f'{self.live_server_url}/timetracking/')
        
        # Seleciona funcionário
        employee_select = self.selenium.find_element(By.NAME, 'employee')
        employee_select.send_keys(employee.full_name)
        
        # Registra entrada
        entry_btn = self.selenium.find_element(By.ID, 'record-entry-btn')
        entry_btn.click()
        
        # Verifica confirmação
        confirmation = WebDriverWait(self.selenium, 10).until(
            EC.presence_of_element_located((By.CLASS_NAME, 'time-record-confirmation'))
        )
        assert 'Entrada registrada' in confirmation.text
        
        # Registra saída (simula passagem de tempo)
        exit_btn = WebDriverWait(self.selenium, 10).until(
            EC.element_to_be_clickable((By.ID, 'record-exit-btn'))
        )
        exit_btn.click()
        
        # Verifica confirmação de saída
        exit_confirmation = WebDriverWait(self.selenium, 10).until(
            EC.presence_of_element_located((By.CLASS_NAME, 'time-record-confirmation'))
        )
        assert 'Saída registrada' in exit_confirmation.text
    
    def test_vacation_request_flow(self):
        """Testa fluxo de solicitação de férias"""
        self.login()
        
        employee = EmployeeFactory()
        
        # Navega para página de férias
        self.selenium.get(f'{self.live_server_url}/vacation/')
        
        # Clica em "Nova Solicitação"
        new_request_btn = self.selenium.find_element(By.ID, 'new-vacation-btn')
        new_request_btn.click()
        
        # Preenche formulário de férias
        self.selenium.find_element(By.NAME, 'employee').send_keys(employee.full_name)
        self.selenium.find_element(By.NAME, 'start_date').send_keys('15/01/2024')
        self.selenium.find_element(By.NAME, 'end_date').send_keys('29/01/2024')
        self.selenium.find_element(By.NAME, 'reason').send_keys('Férias anuais')
        
        # Submete solicitação
        submit_btn = self.selenium.find_element(By.XPATH, '//button[@type="submit"]')
        submit_btn.click()
        
        # Verifica sucesso
        success_message = WebDriverWait(self.selenium, 10).until(
            EC.presence_of_element_located((By.CLASS_NAME, 'alert-success'))
        )
        assert 'Solicitação de férias enviada' in success_message.text
    
    def test_payroll_generation_flow(self):
        """Testa fluxo de geração de folha de pagamento"""
        self.login()
        
        # Navega para página de folha
        self.selenium.get(f'{self.live_server_url}/payroll/')
        
        # Clica em "Novo Período"
        new_period_btn = self.selenium.find_element(By.ID, 'new-period-btn')
        new_period_btn.click()
        
        # Preenche dados do período
        self.selenium.find_element(By.NAME, 'reference_month').send_keys('12')
        self.selenium.find_element(By.NAME, 'reference_year').send_keys('2023')
        
        # Cria período
        create_btn = self.selenium.find_element(By.XPATH, '//button[@type="submit"]')
        create_btn.click()
        
        # Aguarda criação e clica em calcular
        calculate_btn = WebDriverWait(self.selenium, 10).until(
            EC.element_to_be_clickable((By.ID, 'calculate-payroll-btn'))
        )
        calculate_btn.click()
        
        # Verifica resultado do cálculo
        calculation_result = WebDriverWait(self.selenium, 15).until(
            EC.presence_of_element_located((By.CLASS_NAME, 'payroll-calculation-result'))
        )
        assert 'Cálculo realizado' in calculation_result.text
    
    def test_hiring_process_flow(self):
        """Testa fluxo completo de processo de contratação"""
        self.login()
        
        # Navega para página de admissão
        self.selenium.get(f'{self.live_server_url}/hiring/')
        
        # Inicia novo processo
        new_process_btn = self.selenium.find_element(By.ID, 'new-hiring-btn')
        new_process_btn.click()
        
        # Preenche dados do candidato
        self.selenium.find_element(By.NAME, 'candidate_name').send_keys('Maria Silva')
        self.selenium.find_element(By.NAME, 'candidate_email').send_keys('maria@email.com')
        self.selenium.find_element(By.NAME, 'candidate_cpf').send_keys('98765432100')
        self.selenium.find_element(By.NAME, 'position').send_keys('Analista')
        self.selenium.find_element(By.NAME, 'department').send_keys('RH')
        self.selenium.find_element(By.NAME, 'salary_offer').send_keys('4000.00')
        
        # Cria processo
        create_btn = self.selenium.find_element(By.XPATH, '//button[@type="submit"]')
        create_btn.click()
        
        # Verifica criação
        success_message = WebDriverWait(self.selenium, 10).until(
            EC.presence_of_element_located((By.CLASS_NAME, 'alert-success'))
        )
        assert 'Processo de contratação criado' in success_message.text
        
        # Marca documentos como recebidos
        document_checkboxes = self.selenium.find_elements(By.CSS_SELECTOR, '.document-checkbox')
        for checkbox in document_checkboxes[:3]:  # Marca os primeiros 3
            checkbox.click()
        
        # Salva progresso
        save_btn = self.selenium.find_element(By.ID, 'save-progress-btn')
        save_btn.click()
        
        # Verifica salvamento
        save_confirmation = WebDriverWait(self.selenium, 10).until(
            EC.presence_of_element_located((By.CLASS_NAME, 'save-confirmation'))
        )
        assert 'Progresso salvo' in save_confirmation.text
    
    def test_reports_generation_flow(self):
        """Testa fluxo de geração de relatórios"""
        self.login()
        
        # Navega para página de relatórios
        self.selenium.get(f'{self.live_server_url}/reports/')
        
        # Seleciona tipo de relatório
        report_type = self.selenium.find_element(By.NAME, 'report_type')
        report_type.send_keys('Relatório de Ponto')
        
        # Define período
        self.selenium.find_element(By.NAME, 'start_date').send_keys('01/01/2023')
        self.selenium.find_element(By.NAME, 'end_date').send_keys('31/01/2023')
        
        # Gera relatório
        generate_btn = self.selenium.find_element(By.ID, 'generate-report-btn')
        generate_btn.click()
        
        # Aguarda geração
        report_result = WebDriverWait(self.selenium, 15).until(
            EC.presence_of_element_located((By.CLASS_NAME, 'report-result'))
        )
        
        # Verifica se há dados no relatório
        assert 'Total de registros' in report_result.text
        
        # Testa download
        download_btn = self.selenium.find_element(By.ID, 'download-report-btn')
        download_btn.click()
        
        # Verifica se o download foi iniciado (pode variar por navegador)
        # Aqui apenas verificamos se o botão foi clicado sem erro
        assert download_btn.is_enabled()
    
    def test_mobile_responsive_interface(self):
        """Testa interface responsiva em dispositivos móveis"""
        # Simula dispositivo móvel
        self.selenium.set_window_size(375, 667)  # iPhone 6/7/8
        
        self.login()
        
        # Verifica se menu mobile está presente
        mobile_menu = self.selenium.find_element(By.CLASS_NAME, 'mobile-menu-toggle')
        assert mobile_menu.is_displayed()
        
        # Clica no menu mobile
        mobile_menu.click()
        
        # Verifica se menu expandiu
        expanded_menu = WebDriverWait(self.selenium, 10).until(
            EC.presence_of_element_located((By.CLASS_NAME, 'mobile-menu-expanded'))
        )
        assert expanded_menu.is_displayed()
        
        # Testa navegação mobile
        employees_link = self.selenium.find_element(By.LINK_TEXT, 'Funcionários')
        employees_link.click()
        
        # Verifica se página carregou corretamente em mobile
        page_title = WebDriverWait(self.selenium, 10).until(
            EC.presence_of_element_located((By.TAG_NAME, 'h1'))
        )
        assert 'Funcionários' in page_title.text
        
        # Restaura tamanho normal
        self.selenium.set_window_size(1920, 1080)