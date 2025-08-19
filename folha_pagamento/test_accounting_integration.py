"""
Testes de integração para relatórios contábeis
"""
import json
import csv
import io
from datetime import date
from decimal import Decimal
from django.test import TestCase
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.utils import timezone

from authentication.models import Employee
from .models import PayrollPeriod, PayrollCalculation, SalaryComponent, PayrollCalculationItem
from .accounting_service import AccountingReportService, PayrollIntegrationService


class AccountingReportServiceTest(TestCase):
    """Testes para o serviço de relatórios contábeis"""
    
    def setUp(self):
        """Configuração inicial dos testes"""
        # Cria usuário de teste
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        # Cria funcionários de teste
        self.employee1 = Employee.objects.create(
            employee_code='EMP001',
            full_name='João da Silva',
            cpf='12345678901',
            pis='12345678901',
            email='joao.accounting@example.com',
            birth_date=date(1990, 1, 1),
            hire_date=date(2020, 1, 1),
            base_salary=Decimal('3000.00'),
            department='TI',
            position='Desenvolvedor',
            status='ativo'
        )
        
        self.employee2 = Employee.objects.create(
            employee_code='EMP002',
            full_name='Maria Santos',
            cpf='98765432100',
            pis='98765432100',
            email='maria.accounting@example.com',
            birth_date=date(1985, 5, 15),
            hire_date=date(2019, 3, 1),
            base_salary=Decimal('4000.00'),
            department='RH',
            position='Analista',
            status='ativo'
        )
        
        # Cria período de folha
        self.period = PayrollPeriod.objects.create(
            name='Janeiro 2024',
            reference_month=1,
            reference_year=2024,
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 31),
            payment_date=date(2024, 2, 5),
            status='fechado',
            created_by=self.user,
            closed_by=self.user,
            closed_at=timezone.now()
        )
        
        # Cria cálculos de folha
        self.calculation1 = PayrollCalculation.objects.create(
            period=self.period,
            employee=self.employee1,
            base_salary=Decimal('3000.00'),
            worked_hours=Decimal('220.00'),
            overtime_hours=Decimal('10.00'),
            gross_amount=Decimal('3500.00'),
            total_earnings=Decimal('3500.00'),
            total_deductions=Decimal('800.00'),
            net_amount=Decimal('2700.00'),
            inss_amount=Decimal('350.00'),
            irrf_amount=Decimal('200.00'),
            fgts_amount=Decimal('280.00'),
            status='calculado',
            calculated_at=timezone.now(),
            calculated_by=self.user
        )
        
        self.calculation2 = PayrollCalculation.objects.create(
            period=self.period,
            employee=self.employee2,
            base_salary=Decimal('4000.00'),
            worked_hours=Decimal('220.00'),
            overtime_hours=Decimal('5.00'),
            gross_amount=Decimal('4200.00'),
            total_earnings=Decimal('4200.00'),
            total_deductions=Decimal('950.00'),
            net_amount=Decimal('3250.00'),
            inss_amount=Decimal('420.00'),
            irrf_amount=Decimal('300.00'),
            fgts_amount=Decimal('336.00'),
            status='calculado',
            calculated_at=timezone.now(),
            calculated_by=self.user
        )
        
        # Cria componentes salariais
        self.salary_component = SalaryComponent.objects.create(
            code='SAL_BASE',
            name='Salário Base',
            type='provento',
            calculation_type='fixo',
            default_value=Decimal('0.00'),
            is_mandatory=True,
            order=1
        )
        
        self.overtime_component = SalaryComponent.objects.create(
            code='HORA_EXTRA',
            name='Horas Extras',
            type='provento',
            calculation_type='fixo',
            default_value=Decimal('0.00'),
            is_mandatory=False,
            order=2
        )
        
        # Cria itens dos cálculos
        PayrollCalculationItem.objects.create(
            calculation=self.calculation1,
            component=self.salary_component,
            reference_value=Decimal('3000.00'),
            calculated_value=Decimal('3000.00'),
            quantity=Decimal('1.00'),
            rate=Decimal('1.0000')
        )
        
        PayrollCalculationItem.objects.create(
            calculation=self.calculation1,
            component=self.overtime_component,
            reference_value=Decimal('500.00'),
            calculated_value=Decimal('500.00'),
            quantity=Decimal('10.00'),
            rate=Decimal('1.5000')
        )
        
        PayrollCalculationItem.objects.create(
            calculation=self.calculation2,
            component=self.salary_component,
            reference_value=Decimal('4000.00'),
            calculated_value=Decimal('4000.00'),
            quantity=Decimal('1.00'),
            rate=Decimal('1.0000')
        )
    
    def test_generate_json_report(self):
        """Testa geração de relatório em formato JSON"""
        service = AccountingReportService()
        
        report_content = service.generate_accounting_report(self.period, 'json')
        
        # Verifica se é um JSON válido
        report_data = json.loads(report_content.decode('utf-8'))
        
        # Verifica estrutura básica
        self.assertIn('periodo', report_data)
        self.assertIn('resumo_geral', report_data)
        self.assertIn('resumo_por_departamento', report_data)
        self.assertIn('detalhamento_funcionarios', report_data)
        self.assertIn('lancamentos_contabeis', report_data)
        
        # Verifica dados do período
        periodo = report_data['periodo']
        self.assertEqual(periodo['mes'], 1)
        self.assertEqual(periodo['ano'], 2024)
        self.assertEqual(periodo['nome'], 'Janeiro 2024')
        
        # Verifica resumo geral
        resumo = report_data['resumo_geral']
        self.assertEqual(resumo['total_funcionarios'], 2)
        self.assertEqual(resumo['valor_bruto_total'], '7700')  # 3500 + 4200
        self.assertEqual(resumo['valor_liquido_total'], '5950')  # 2700 + 3250
    
    def test_generate_csv_report(self):
        """Testa geração de relatório em formato CSV"""
        service = AccountingReportService()
        
        report_content = service.generate_accounting_report(self.period, 'csv')
        csv_content = report_content.decode('utf-8')
        
        # Verifica se contém cabeçalhos esperados
        self.assertIn('RELATÓRIO CONTÁBIL', csv_content)
        self.assertIn('Janeiro 2024', csv_content)
        self.assertIn('RESUMO GERAL', csv_content)
        self.assertIn('DETALHAMENTO POR FUNCIONÁRIO', csv_content)
        
        # Verifica se contém dados dos funcionários
        self.assertIn('João da Silva', csv_content)
        self.assertIn('Maria Santos', csv_content)
    
    def test_generate_excel_report(self):
        """Testa geração de relatório em formato Excel"""
        service = AccountingReportService()
        
        # Tenta gerar relatório Excel (pode falhar se openpyxl não estiver instalado)
        try:
            report_content = service.generate_accounting_report(self.period, 'excel')
            self.assertIsInstance(report_content, bytes)
            self.assertGreater(len(report_content), 0)
        except ImportError:
            # Se openpyxl não estiver disponível, deve retornar CSV
            report_content = service.generate_accounting_report(self.period, 'excel')
            csv_content = report_content.decode('utf-8')
            self.assertIn('RELATÓRIO CONTÁBIL', csv_content)
    
    def test_department_summary(self):
        """Testa resumo por departamento"""
        service = AccountingReportService()
        report_content = service.generate_accounting_report(self.period, 'json')
        report_data = json.loads(report_content.decode('utf-8'))
        
        departamentos = report_data['resumo_por_departamento']
        
        # Deve ter 2 departamentos
        self.assertEqual(len(departamentos), 2)
        
        # Verifica dados por departamento
        dept_dict = {d['departamento']: d for d in departamentos}
        
        # Departamento TI
        ti_dept = dept_dict['TI']
        self.assertEqual(ti_dept['funcionarios'], 1)
        self.assertEqual(ti_dept['valor_bruto'], '3500.00')
        
        # Departamento RH
        rh_dept = dept_dict['RH']
        self.assertEqual(rh_dept['funcionarios'], 1)
        self.assertEqual(rh_dept['valor_bruto'], '4200')
    
    def test_component_summary(self):
        """Testa resumo por componente salarial"""
        service = AccountingReportService()
        report_content = service.generate_accounting_report(self.period, 'json')
        report_data = json.loads(report_content.decode('utf-8'))
        
        componentes = report_data['resumo_por_componente']
        
        # Verifica se tem os componentes esperados
        comp_dict = {c['codigo']: c for c in componentes}
        
        self.assertIn('SAL_BASE', comp_dict)
        self.assertIn('HORA_EXTRA', comp_dict)
        
        # Verifica dados do salário base
        sal_base = comp_dict['SAL_BASE']
        self.assertEqual(sal_base['funcionarios_afetados'], 2)
        self.assertEqual(sal_base['valor_total'], '7000.00')  # 3000 + 4000
        
        # Verifica dados das horas extras
        hora_extra = comp_dict['HORA_EXTRA']
        self.assertEqual(hora_extra['funcionarios_afetados'], 1)
        self.assertEqual(hora_extra['valor_total'], '500.00')
    
    def test_taxes_summary(self):
        """Testa resumo de impostos e contribuições"""
        service = AccountingReportService()
        report_content = service.generate_accounting_report(self.period, 'json')
        report_data = json.loads(report_content.decode('utf-8'))
        
        impostos = report_data['impostos_contribuicoes']
        
        # Verifica INSS
        self.assertIn('inss', impostos)
        inss = impostos['inss']
        self.assertEqual(inss['funcionario'], '770.00')  # 350 + 420
        
        # Verifica IRRF
        self.assertIn('irrf', impostos)
        irrf = impostos['irrf']
        self.assertEqual(irrf['valor'], '500.00')  # 200 + 300
        self.assertEqual(irrf['funcionarios_afetados'], 2)
        
        # Verifica FGTS
        self.assertIn('fgts', impostos)
        fgts = impostos['fgts']
        self.assertEqual(fgts['valor'], '616.00')  # 280 + 336
    
    def test_accounting_entries(self):
        """Testa geração de lançamentos contábeis"""
        service = AccountingReportService()
        report_content = service.generate_accounting_report(self.period, 'json')
        report_data = json.loads(report_content.decode('utf-8'))
        
        lancamentos = report_data['lancamentos_contabeis']
        
        # Verifica se tem lançamentos
        self.assertGreater(len(lancamentos), 0)
        
        # Verifica estrutura dos lançamentos
        for lancamento in lancamentos:
            self.assertIn('conta_debito', lancamento)
            self.assertIn('conta_credito', lancamento)
            self.assertIn('descricao', lancamento)
            self.assertIn('valor', lancamento)
            self.assertIn('historico', lancamento)
        
        # Verifica se tem lançamento de salários
        salarios_lancamento = next(
            (l for l in lancamentos if 'Salários' in l['descricao']), 
            None
        )
        self.assertIsNotNone(salarios_lancamento)
    
    def test_employees_detail(self):
        """Testa detalhamento por funcionário"""
        service = AccountingReportService()
        report_content = service.generate_accounting_report(self.period, 'json')
        report_data = json.loads(report_content.decode('utf-8'))
        
        funcionarios = report_data['detalhamento_funcionarios']
        
        # Verifica quantidade
        self.assertEqual(len(funcionarios), 2)
        
        # Verifica dados do primeiro funcionário
        joao = next((f for f in funcionarios if f['nome'] == 'João da Silva'), None)
        self.assertIsNotNone(joao)
        self.assertEqual(joao['cpf'], '12345678901')
        self.assertEqual(joao['departamento'], 'TI')
        self.assertEqual(joao['valor_bruto'], '3500.00')
        self.assertEqual(joao['valor_liquido'], '2700.00')
        
        # Verifica componentes do funcionário
        self.assertIn('componentes', joao)
        self.assertEqual(len(joao['componentes']), 2)  # Salário base + horas extras
    
    def test_period_not_closed_error(self):
        """Testa erro quando período não está fechado"""
        # Muda status do período
        self.period.status = 'aberto'
        self.period.save()
        
        service = AccountingReportService()
        
        with self.assertRaises(ValidationError) as context:
            service.generate_accounting_report(self.period, 'json')
        
        self.assertIn('fechado', str(context.exception))
    
    def test_invalid_format_error(self):
        """Testa erro com formato inválido"""
        service = AccountingReportService()
        
        with self.assertRaises(ValidationError) as context:
            service.generate_accounting_report(self.period, 'invalid_format')
        
        self.assertIn('Formato não suportado', str(context.exception))
    
    def test_sped_ecf_data_generation(self):
        """Testa geração de dados para SPED ECF"""
        service = AccountingReportService()
        
        sped_data = service.generate_sped_ecf_data(self.period)
        
        # Verifica estrutura básica
        self.assertIn('registro_0000', sped_data)
        self.assertIn('registro_j001', sped_data)
        self.assertIn('registro_j005', sped_data)
        
        # Verifica dados do registro 0000
        reg_0000 = sped_data['registro_0000']
        self.assertEqual(reg_0000['tipo_registro'], '0000')
        self.assertEqual(reg_0000['dt_ini'], '01012024')
        self.assertEqual(reg_0000['dt_fin'], '31012024')
        
        # Verifica dados do registro J005
        reg_j005 = sped_data['registro_j005']
        self.assertEqual(reg_j005['id_dem'], 'FOLHA_PAGAMENTO')
        self.assertIn('Janeiro 2024', reg_j005['cab_dem'])
    
    def test_empty_period(self):
        """Testa relatório para período sem cálculos"""
        # Cria período vazio
        empty_period = PayrollPeriod.objects.create(
            name='Fevereiro 2024',
            reference_month=2,
            reference_year=2024,
            start_date=date(2024, 2, 1),
            end_date=date(2024, 2, 29),
            payment_date=date(2024, 3, 5),
            status='fechado',
            created_by=self.user,
            closed_by=self.user,
            closed_at=timezone.now()
        )
        
        service = AccountingReportService()
        report_content = service.generate_accounting_report(empty_period, 'json')
        report_data = json.loads(report_content.decode('utf-8'))
        
        # Verifica dados zerados
        resumo = report_data['resumo_geral']
        self.assertEqual(resumo['total_funcionarios'], 0)
        self.assertEqual(resumo['valor_bruto_total'], '0.00')
        self.assertEqual(resumo['valor_liquido_total'], '0.00')
        
        # Verifica listas vazias
        self.assertEqual(len(report_data['resumo_por_departamento']), 0)
        self.assertEqual(len(report_data['detalhamento_funcionarios']), 0)


class PayrollIntegrationServiceTest(TestCase):
    """Testes para integração com sistemas contábeis externos"""
    
    def setUp(self):
        """Configuração inicial dos testes"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.employee = Employee.objects.create(
            employee_code='EMP001',
            full_name='João da Silva',
            cpf='12345678901',
            email='joao.integration@example.com',
            birth_date=date(1990, 1, 1),
            hire_date=date(2020, 1, 1),
            base_salary=Decimal('3000.00'),
            status='ativo'
        )
        
        self.period = PayrollPeriod.objects.create(
            name='Janeiro 2024',
            reference_month=1,
            reference_year=2024,
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 31),
            payment_date=date(2024, 2, 5),
            status='fechado',
            created_by=self.user
        )
    
    def test_integration_service_initialization(self):
        """Testa inicialização do serviço de integração"""
        service = PayrollIntegrationService()
        
        self.assertIsInstance(service.integration_log, list)
        self.assertEqual(len(service.integration_log), 0)
    
    def test_export_methods_exist(self):
        """Testa se métodos de exportação existem"""
        service = PayrollIntegrationService()
        
        # Verifica se métodos existem
        self.assertTrue(hasattr(service, 'export_to_dominio_sistemas'))
        self.assertTrue(hasattr(service, 'export_to_alterdata'))
        self.assertTrue(hasattr(service, 'export_to_senior'))
        
        # Verifica se são callable
        self.assertTrue(callable(service.export_to_dominio_sistemas))
        self.assertTrue(callable(service.export_to_alterdata))
        self.assertTrue(callable(service.export_to_senior))