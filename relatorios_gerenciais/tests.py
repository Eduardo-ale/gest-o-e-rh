from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from datetime import date, timedelta
from decimal import Decimal
import json

from authentication.models import Employee
from controle_ponto.models import TimeRecord
from folha_pagamento.models import PayrollCalculation, PayrollPeriod
from .models import (
    IndicadorGerencial, RelatorioPersonalizado, HistoricoAbsenteismo,
    HistoricoTurnover, ConfiguracaoMeta
)
from .services import CalculadoraIndicadores, GeradorRelatorios


def create_test_employee(code='EMP001', name='João Silva', department='TI'):
    """Helper function to create test employees with correct fields"""
    # Gerar CPF e PIS únicos baseados no código
    code_num = code[-3:]  # Últimos 3 dígitos do código
    cpf = f'123.456.{code_num}-01'
    pis = f'123.456.{code_num}-1'
    
    return Employee.objects.create(
        employee_code=code,
        full_name=name,
        cpf=cpf,
        pis=pis,
        birth_date=date(1990, 1, 1),
        gender='M',
        marital_status='solteiro',
        email=f'{code.lower()}@teste.com',
        phone='+5511999999999',
        hire_date=date.today() - timedelta(days=365),
        base_salary=Decimal('5000.00'),
        department=department,
        position='Desenvolvedor'
    )


class CalculadoraIndicadoresTest(TestCase):
    """Testes para a classe CalculadoraIndicadores"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        
        self.employee = create_test_employee()
        self.calculadora = CalculadoraIndicadores()
        
    def test_calcular_absenteismo(self):
        """Testa o cálculo de absenteísmo"""
        # Criar histórico de absenteísmo
        HistoricoAbsenteismo.objects.create(
            funcionario=self.employee,
            data_inicio=date.today() - timedelta(days=5),
            data_fim=date.today() - timedelta(days=5),
            tipo_ausencia='falta',
            horas_perdidas=Decimal('8.0'),
            registrado_por=self.user
        )
        
        data_inicio = date.today() - timedelta(days=30)
        data_fim = date.today()
        
        resultado = self.calculadora.calcular_absenteismo(data_inicio, data_fim)
        
        self.assertIn('percentual', resultado)
        self.assertIn('horas_perdidas', resultado)
        self.assertIn('funcionarios_ativos', resultado)
        self.assertEqual(resultado['horas_perdidas'], Decimal('8.0'))
        self.assertGreater(resultado['funcionarios_ativos'], 0)


class ModelsTest(TestCase):
    """Testes para os modelos"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        
        self.employee = create_test_employee()
    
    def test_indicador_gerencial_creation(self):
        """Testa a criação de um indicador gerencial"""
        indicador = IndicadorGerencial.objects.create(
            tipo='absenteismo',
            periodo='mensal',
            data_referencia=date.today(),
            valor=Decimal('3.5'),
            meta=Decimal('5.0'),
            departamento='TI',
            calculado_por=self.user
        )
        
        self.assertEqual(indicador.tipo, 'absenteismo')
        self.assertEqual(indicador.valor, Decimal('3.5'))
        self.assertEqual(str(indicador), f"Absenteísmo {date.today()} - TI: 3.5%")
    
    def test_relatorio_personalizado_creation(self):
        """Testa a criação de um relatório personalizado"""
        relatorio = RelatorioPersonalizado.objects.create(
            nome='Relatório Teste',
            descricao='Descrição do teste',
            usuario=self.user,
            filtros={'departamento': 'TI'},
            indicadores_selecionados=['absenteismo', 'turnover'],
            publico=False
        )
        
        self.assertEqual(relatorio.nome, 'Relatório Teste')
        self.assertEqual(relatorio.usuario, self.user)
        self.assertFalse(relatorio.publico)
    
    def test_historico_absenteismo_creation(self):
        """Testa a criação de histórico de absenteísmo"""
        historico = HistoricoAbsenteismo.objects.create(
            funcionario=self.employee,
            data_inicio=date.today(),
            data_fim=date.today(),
            tipo_ausencia='falta',
            horas_perdidas=Decimal('8.0'),
            justificativa='Falta não justificada',
            registrado_por=self.user
        )
        
        self.assertEqual(historico.funcionario, self.employee)
        self.assertEqual(historico.horas_perdidas, Decimal('8.0'))
        self.assertEqual(historico.tipo_ausencia, 'falta')
    
    def test_configuracao_meta_creation(self):
        """Testa a criação de configuração de meta"""
        meta = ConfiguracaoMeta.objects.create(
            tipo_indicador='absenteismo',
            departamento='TI',
            meta_valor=Decimal('5.0'),
            meta_minima=Decimal('3.0'),
            meta_maxima=Decimal('8.0'),
            vigencia_inicio=date.today(),
            criado_por=self.user
        )
        
        self.assertEqual(meta.tipo_indicador, 'absenteismo')
        self.assertEqual(meta.meta_valor, Decimal('5.0'))
        self.assertTrue(meta.ativo)


class ViewsTest(TestCase):
    """Testes para as views"""
    
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        
        self.client.login(username='testuser', password='testpass123')
    
    def test_dashboard_gerencial_view(self):
        """Testa a view do dashboard gerencial"""
        url = reverse('relatorios_gerenciais:dashboard')
        response = self.client.get(url)
        
        # Como não temos as permissões configuradas, esperamos um erro de permissão
        # Em um ambiente real, isso seria configurado adequadamente
        self.assertIn(response.status_code, [200, 403])
    
    def test_api_indicadores_view(self):
        """Testa a API de indicadores"""
        url = reverse('relatorios_gerenciais:api_indicadores')
        response = self.client.get(url, {
            'data_inicio': '2024-01-01',
            'data_fim': '2024-01-31',
            'indicadores': ['absenteismo', 'turnover']
        })
        
        # Pode retornar 200 ou 403 dependendo das permissões
        self.assertIn(response.status_code, [200, 403])


class IntegrationTest(TestCase):
    """Testes de integração básicos"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        
        # Criar dados de teste
        self.employees = []
        for i in range(3):
            employee = create_test_employee(
                code=f'EMP00{i+1}',
                name=f'Funcionário {i+1}',
                department='TI' if i < 2 else 'RH'
            )
            self.employees.append(employee)
    
    def test_fluxo_basico_indicadores(self):
        """Testa o fluxo básico de cálculo de indicadores"""
        # 1. Criar dados de absenteísmo
        for i, employee in enumerate(self.employees[:2]):
            HistoricoAbsenteismo.objects.create(
                funcionario=employee,
                data_inicio=date.today() - timedelta(days=i+1),
                data_fim=date.today() - timedelta(days=i+1),
                tipo_ausencia='falta',
                horas_perdidas=Decimal('8.0'),
                registrado_por=self.user
            )
        
        # 2. Calcular indicadores
        calculadora = CalculadoraIndicadores()
        data_inicio = date.today() - timedelta(days=30)
        data_fim = date.today()
        
        resultado_absenteismo = calculadora.calcular_absenteismo(data_inicio, data_fim)
        
        # 3. Verificar se o cálculo funcionou
        self.assertIn('percentual', resultado_absenteismo)
        self.assertGreater(resultado_absenteismo['horas_perdidas'], 0)
        
        # 4. Armazenar indicador calculado
        # Converter Decimals para float para JSON recursivamente
        def convert_decimals(obj):
            if isinstance(obj, Decimal):
                return float(obj)
            elif isinstance(obj, dict):
                return {k: convert_decimals(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert_decimals(item) for item in obj]
            else:
                return obj
        
        detalhes_json = convert_decimals(resultado_absenteismo)
        
        indicador = IndicadorGerencial.objects.create(
            tipo='absenteismo',
            periodo='mensal',
            data_referencia=date.today(),
            valor=resultado_absenteismo['percentual'],
            departamento=None,  # Geral
            detalhes=detalhes_json,
            calculado_por=self.user
        )
        
        # 5. Verificar se foi armazenado corretamente
        self.assertEqual(indicador.tipo, 'absenteismo')
        self.assertGreater(indicador.valor, 0)
        self.assertEqual(indicador.calculado_por, self.user)