from django.db.models import Count, Avg, Sum, Q, F
from django.utils import timezone
from datetime import datetime, date, timedelta
from decimal import Decimal
from typing import Dict, List, Optional, Tuple
import calendar

from authentication.models import Employee
from controle_ponto.models import TimeRecord
from folha_pagamento.models import PayrollCalculation
from .models import (
    IndicadorGerencial, HistoricoAbsenteismo, HistoricoTurnover, 
    ConfiguracaoMeta
)


class CalculadoraIndicadores:
    """Serviço para cálculo de indicadores gerenciais"""
    
    def __init__(self):
        self.hoje = timezone.now().date()
    
    def calcular_absenteismo(self, data_inicio: date, data_fim: date, 
                           departamento: str = None) -> Dict:
        """
        Calcula o índice de absenteísmo para um período
        Fórmula: (Horas perdidas / Horas totais previstas) * 100
        """
        filtros = Q(data_inicio__gte=data_inicio, data_fim__lte=data_fim)
        if departamento:
            filtros &= Q(funcionario__department=departamento)
        
        # Buscar histórico de absenteísmo
        ausencias = HistoricoAbsenteismo.objects.filter(filtros)
        
        # Calcular horas perdidas
        horas_perdidas = ausencias.aggregate(
            total=Sum('horas_perdidas')
        )['total'] or Decimal('0')
        
        # Calcular horas totais previstas (funcionários ativos * dias úteis * 8h)
        funcionarios_ativos = Employee.objects.filter(
            status='ativo',
            hire_date__lte=data_fim
        )
        if departamento:
            funcionarios_ativos = funcionarios_ativos.filter(department=departamento)
        
        dias_uteis = self._calcular_dias_uteis(data_inicio, data_fim)
        horas_previstas = funcionarios_ativos.count() * dias_uteis * 8
        
        # Calcular percentual
        if horas_previstas > 0:
            percentual = (horas_perdidas / Decimal(horas_previstas)) * 100
        else:
            percentual = Decimal('0')
        
        return {
            'percentual': round(percentual, 2),
            'horas_perdidas': horas_perdidas,
            'horas_previstas': horas_previstas,
            'funcionarios_ativos': funcionarios_ativos.count(),
            'dias_uteis': dias_uteis,
            'detalhes_por_tipo': self._detalhar_ausencias_por_tipo(ausencias)
        }
    
    def calcular_turnover(self, data_inicio: date, data_fim: date,
                         departamento: str = None) -> Dict:
        """
        Calcula o índice de turnover para um período
        Fórmula: ((Admissões + Demissões) / 2) / Funcionários médios * 100
        """
        filtros_demissao = Q(data_desligamento__gte=data_inicio, 
                           data_desligamento__lte=data_fim)
        filtros_admissao = Q(hire_date__gte=data_inicio, 
                           hire_date__lte=data_fim)
        
        if departamento:
            filtros_demissao &= Q(departamento_saida=departamento)
            filtros_admissao &= Q(department=departamento)
        
        # Contar demissões
        demissoes = HistoricoTurnover.objects.filter(filtros_demissao).count()
        
        # Contar admissões
        admissoes = Employee.objects.filter(filtros_admissao).count()
        
        # Calcular funcionários médios no período
        funcionarios_inicio = Employee.objects.filter(
            Q(hire_date__lte=data_inicio) &
            (Q(termination_date__isnull=True) | Q(termination_date__gt=data_inicio))
        )
        funcionarios_fim = Employee.objects.filter(
            Q(hire_date__lte=data_fim) &
            (Q(termination_date__isnull=True) | Q(termination_date__gt=data_fim))
        )
        
        if departamento:
            funcionarios_inicio = funcionarios_inicio.filter(department=departamento)
            funcionarios_fim = funcionarios_fim.filter(department=departamento)
        
        funcionarios_medio = (funcionarios_inicio.count() + funcionarios_fim.count()) / 2
        
        # Calcular turnover
        if funcionarios_medio > 0:
            turnover = ((admissoes + demissoes) / 2) / funcionarios_medio * 100
        else:
            turnover = 0
        
        return {
            'percentual': round(turnover, 2),
            'admissoes': admissoes,
            'demissoes': demissoes,
            'funcionarios_medio': funcionarios_medio,
            'detalhes_demissoes': self._detalhar_demissoes_por_tipo(
                HistoricoTurnover.objects.filter(filtros_demissao)
            )
        }
    
    def calcular_produtividade(self, data_inicio: date, data_fim: date,
                             departamento: str = None) -> Dict:
        """
        Calcula indicadores de produtividade baseados em horas trabalhadas
        """
        filtros = Q(timestamp__date__gte=data_inicio, timestamp__date__lte=data_fim)
        if departamento:
            filtros &= Q(employee__department=departamento)
        
        # Calcular horas trabalhadas vs horas previstas
        registros = TimeRecord.objects.filter(filtros)
        
        # Agrupar por funcionário e calcular horas
        horas_por_funcionario = {}
        for registro in registros:
            emp_id = registro.employee.id
            if emp_id not in horas_por_funcionario:
                horas_por_funcionario[emp_id] = {
                    'funcionario': registro.employee,
                    'horas_trabalhadas': 0,
                    'horas_extras': 0
                }
        
        # Calcular média de produtividade
        total_funcionarios = len(horas_por_funcionario)
        if total_funcionarios > 0:
            produtividade_media = sum(
                dados['horas_trabalhadas'] for dados in horas_por_funcionario.values()
            ) / total_funcionarios
        else:
            produtividade_media = 0
        
        return {
            'produtividade_media': round(produtividade_media, 2),
            'total_funcionarios': total_funcionarios,
            'horas_extras_total': sum(
                dados['horas_extras'] for dados in horas_por_funcionario.values()
            )
        }
    
    def calcular_custo_folha(self, data_inicio: date, data_fim: date,
                           departamento: str = None) -> Dict:
        """
        Calcula indicadores de custo da folha de pagamento
        """
        filtros = Q(period__start_date__gte=data_inicio, period__end_date__lte=data_fim)
        if departamento:
            filtros &= Q(employee__department=departamento)
        
        calculos = PayrollCalculation.objects.filter(filtros)
        
        custo_total = calculos.aggregate(
            total_bruto=Sum('gross_amount'),
            total_liquido=Sum('net_amount'),
            total_descontos=Sum('total_deductions')
        )
        
        # Calcular custo médio por funcionário
        funcionarios_count = calculos.values('employee').distinct().count()
        custo_medio = (custo_total['total_bruto'] or 0) / max(funcionarios_count, 1)
        
        return {
            'custo_total_bruto': custo_total['total_bruto'] or 0,
            'custo_total_liquido': custo_total['total_liquido'] or 0,
            'total_descontos': custo_total['total_descontos'] or 0,
            'custo_medio_funcionario': round(custo_medio, 2),
            'funcionarios_count': funcionarios_count
        }
    
    def gerar_indicadores_periodo(self, data_inicio: date, data_fim: date,
                                departamento: str = None) -> Dict:
        """
        Gera todos os indicadores para um período específico
        """
        return {
            'absenteismo': self.calcular_absenteismo(data_inicio, data_fim, departamento),
            'turnover': self.calcular_turnover(data_inicio, data_fim, departamento),
            'produtividade': self.calcular_produtividade(data_inicio, data_fim, departamento),
            'custo_folha': self.calcular_custo_folha(data_inicio, data_fim, departamento)
        }
    
    def _calcular_dias_uteis(self, data_inicio: date, data_fim: date) -> int:
        """Calcula número de dias úteis entre duas datas"""
        dias_uteis = 0
        data_atual = data_inicio
        
        while data_atual <= data_fim:
            if data_atual.weekday() < 5:  # Segunda a sexta
                dias_uteis += 1
            data_atual += timedelta(days=1)
        
        return dias_uteis
    
    def _detalhar_ausencias_por_tipo(self, ausencias) -> Dict:
        """Detalha ausências por tipo"""
        return dict(
            ausencias.values('tipo_ausencia')
            .annotate(total=Sum('horas_perdidas'))
            .values_list('tipo_ausencia', 'total')
        )
    
    def _detalhar_demissoes_por_tipo(self, demissoes) -> Dict:
        """Detalha demissões por tipo"""
        return dict(
            demissoes.values('tipo_saida')
            .annotate(total=Count('id'))
            .values_list('tipo_saida', 'total')
        )


class GeradorRelatorios:
    """Serviço para geração de relatórios personalizados"""
    
    def __init__(self):
        self.calculadora = CalculadoraIndicadores()
    
    def gerar_relatorio_comparativo(self, periodos: List[Tuple[date, date]],
                                  indicadores: List[str],
                                  departamento: str = None) -> Dict:
        """
        Gera relatório comparativo entre períodos
        """
        dados_comparativos = {}
        
        for i, (inicio, fim) in enumerate(periodos):
            periodo_key = f"periodo_{i+1}"
            dados_comparativos[periodo_key] = {
                'data_inicio': inicio,
                'data_fim': fim,
                'indicadores': {}
            }
            
            for indicador in indicadores:
                if indicador == 'absenteismo':
                    dados_comparativos[periodo_key]['indicadores'][indicador] = \
                        self.calculadora.calcular_absenteismo(inicio, fim, departamento)
                elif indicador == 'turnover':
                    dados_comparativos[periodo_key]['indicadores'][indicador] = \
                        self.calculadora.calcular_turnover(inicio, fim, departamento)
                elif indicador == 'produtividade':
                    dados_comparativos[periodo_key]['indicadores'][indicador] = \
                        self.calculadora.calcular_produtividade(inicio, fim, departamento)
                elif indicador == 'custo_folha':
                    dados_comparativos[periodo_key]['indicadores'][indicador] = \
                        self.calculadora.calcular_custo_folha(inicio, fim, departamento)
        
        return dados_comparativos
    
    def gerar_dashboard_executivo(self, data_referencia: date = None) -> Dict:
        """
        Gera dados para dashboard executivo com indicadores principais
        """
        if not data_referencia:
            data_referencia = timezone.now().date()
        
        # Período atual (mês atual)
        inicio_mes = data_referencia.replace(day=1)
        fim_mes = data_referencia.replace(
            day=calendar.monthrange(data_referencia.year, data_referencia.month)[1]
        )
        
        # Período anterior (mês anterior)
        if inicio_mes.month == 1:
            inicio_mes_anterior = inicio_mes.replace(year=inicio_mes.year-1, month=12)
        else:
            inicio_mes_anterior = inicio_mes.replace(month=inicio_mes.month-1)
        
        fim_mes_anterior = inicio_mes - timedelta(days=1)
        
        # Calcular indicadores atuais
        indicadores_atuais = self.calculadora.gerar_indicadores_periodo(
            inicio_mes, fim_mes
        )
        
        # Calcular indicadores anteriores para comparação
        indicadores_anteriores = self.calculadora.gerar_indicadores_periodo(
            inicio_mes_anterior, fim_mes_anterior
        )
        
        # Calcular variações
        variacoes = {}
        for indicador in indicadores_atuais:
            if indicador in indicadores_anteriores:
                atual = indicadores_atuais[indicador].get('percentual', 0)
                anterior = indicadores_anteriores[indicador].get('percentual', 0)
                
                if anterior != 0:
                    variacao = ((atual - anterior) / anterior) * 100
                else:
                    variacao = 0 if atual == 0 else 100
                
                variacoes[indicador] = round(variacao, 2)
        
        return {
            'periodo_atual': {
                'inicio': inicio_mes,
                'fim': fim_mes,
                'indicadores': indicadores_atuais
            },
            'periodo_anterior': {
                'inicio': inicio_mes_anterior,
                'fim': fim_mes_anterior,
                'indicadores': indicadores_anteriores
            },
            'variacoes': variacoes,
            'metas': self._obter_metas_ativas()
        }
    
    def _obter_metas_ativas(self) -> Dict:
        """Obtém metas ativas para os indicadores"""
        hoje = timezone.now().date()
        metas = ConfiguracaoMeta.objects.filter(
            Q(ativo=True) &
            Q(vigencia_inicio__lte=hoje) &
            (Q(vigencia_fim__isnull=True) | Q(vigencia_fim__gte=hoje))
        )
        
        metas_dict = {}
        for meta in metas:
            key = meta.tipo_indicador
            if meta.departamento:
                key += f"_{meta.departamento}"
            
            metas_dict[key] = {
                'valor': meta.meta_valor,
                'minima': meta.meta_minima,
                'maxima': meta.meta_maxima
            }
        
        return metas_dict