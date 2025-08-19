"""
Serviço para geração de relatórios contábeis
"""
import json
import csv
import io
from datetime import datetime, date
from decimal import Decimal
from typing import Dict, List, Optional, Any, Tuple
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.db.models import Sum, Count, Q
import logging

from .models import PayrollPeriod, PayrollCalculation, SalaryComponent
from authentication.models import Employee

logger = logging.getLogger(__name__)


class AccountingReportService:
    """Serviço para geração de relatórios contábeis"""
    
    def __init__(self):
        self.report_log = []
    
    def generate_accounting_report(self, period: PayrollPeriod, 
                                 format_type: str = 'json') -> bytes:
        """
        Gera relatório contábil completo da folha de pagamento
        
        Args:
            period: Período da folha de pagamento
            format_type: Formato do relatório ('json', 'csv', 'excel')
            
        Returns:
            bytes: Conteúdo do relatório no formato especificado
        """
        if not period.is_closed:
            raise ValidationError("Período deve estar fechado para gerar relatório contábil")
        
        try:
            # Coleta dados do período
            report_data = self._collect_accounting_data(period)
            
            # Gera relatório no formato solicitado
            if format_type.lower() == 'json':
                return self._generate_json_report(report_data)
            elif format_type.lower() == 'csv':
                return self._generate_csv_report(report_data)
            elif format_type.lower() == 'excel':
                return self._generate_excel_report(report_data)
            else:
                raise ValidationError(f"Formato não suportado: {format_type}")
                
        except Exception as e:
            logger.error(f"Erro na geração do relatório contábil: {str(e)}")
            raise
    
    def _collect_accounting_data(self, period: PayrollPeriod) -> Dict[str, Any]:
        """Coleta dados contábeis do período"""
        calculations = period.calculations.filter(status__in=['calculado', 'aprovado', 'pago'])
        
        # Dados gerais do período
        report_data = {
            'periodo': {
                'mes': period.reference_month,
                'ano': period.reference_year,
                'nome': period.name,
                'data_inicio': period.start_date.isoformat(),
                'data_fim': period.end_date.isoformat(),
                'data_pagamento': period.payment_date.isoformat(),
                'status': period.status
            },
            'resumo_geral': self._get_general_summary(calculations),
            'resumo_por_departamento': self._get_department_summary(calculations),
            'resumo_por_componente': self._get_component_summary(calculations),
            'impostos_contribuicoes': self._get_taxes_summary(calculations),
            'detalhamento_funcionarios': self._get_employees_detail(calculations),
            'lancamentos_contabeis': self._generate_accounting_entries(calculations),
            'metadados': {
                'gerado_em': timezone.now().isoformat(),
                'total_funcionarios': calculations.count(),
                'funcionarios_ativos': calculations.filter(employee__status='ativo').count()
            }
        }
        
        return report_data
    
    def _get_general_summary(self, calculations) -> Dict[str, Any]:
        """Gera resumo geral da folha"""
        totals = calculations.aggregate(
            total_bruto=Sum('gross_amount'),
            total_liquido=Sum('net_amount'),
            total_proventos=Sum('total_earnings'),
            total_descontos=Sum('total_deductions'),
            total_inss=Sum('inss_amount'),
            total_irrf=Sum('irrf_amount'),
            total_fgts=Sum('fgts_amount')
        )
        
        return {
            'total_funcionarios': calculations.count(),
            'valor_bruto_total': str(totals['total_bruto'] or Decimal('0.00')),
            'valor_liquido_total': str(totals['total_liquido'] or Decimal('0.00')),
            'total_proventos': str(totals['total_proventos'] or Decimal('0.00')),
            'total_descontos': str(totals['total_descontos'] or Decimal('0.00')),
            'total_inss_funcionario': str(totals['total_inss'] or Decimal('0.00')),
            'total_irrf': str(totals['total_irrf'] or Decimal('0.00')),
            'total_fgts_funcionario': str(totals['total_fgts'] or Decimal('0.00')),
            'total_inss_empresa': str((totals['total_bruto'] or Decimal('0.00')) * Decimal('0.20')),  # 20% aproximado
            'custo_total_empresa': str((totals['total_bruto'] or Decimal('0.00')) * Decimal('1.28'))  # Aproximação de encargos
        }
    
    def _get_department_summary(self, calculations) -> List[Dict[str, Any]]:
        """Gera resumo por departamento"""
        departments = {}
        
        for calc in calculations:
            dept = calc.employee.department or 'Não Informado'
            
            if dept not in departments:
                departments[dept] = {
                    'departamento': dept,
                    'funcionarios': 0,
                    'valor_bruto': Decimal('0.00'),
                    'valor_liquido': Decimal('0.00'),
                    'total_inss': Decimal('0.00'),
                    'total_irrf': Decimal('0.00'),
                    'total_fgts': Decimal('0.00')
                }
            
            departments[dept]['funcionarios'] += 1
            departments[dept]['valor_bruto'] += calc.gross_amount
            departments[dept]['valor_liquido'] += calc.net_amount
            departments[dept]['total_inss'] += calc.inss_amount
            departments[dept]['total_irrf'] += calc.irrf_amount
            departments[dept]['total_fgts'] += calc.fgts_amount
        
        # Converte Decimal para string
        result = []
        for dept_data in departments.values():
            result.append({
                'departamento': dept_data['departamento'],
                'funcionarios': dept_data['funcionarios'],
                'valor_bruto': str(dept_data['valor_bruto']),
                'valor_liquido': str(dept_data['valor_liquido']),
                'total_inss': str(dept_data['total_inss']),
                'total_irrf': str(dept_data['total_irrf']),
                'total_fgts': str(dept_data['total_fgts'])
            })
        
        return sorted(result, key=lambda x: x['departamento'])
    
    def _get_component_summary(self, calculations) -> List[Dict[str, Any]]:
        """Gera resumo por componente salarial"""
        components = {}
        
        for calc in calculations:
            for item in calc.items.all():
                comp_code = item.component.code
                
                if comp_code not in components:
                    components[comp_code] = {
                        'codigo': comp_code,
                        'nome': item.component.name,
                        'tipo': item.component.type,
                        'funcionarios_afetados': set(),
                        'valor_total': Decimal('0.00'),
                        'quantidade_total': Decimal('0.00')
                    }
                
                components[comp_code]['funcionarios_afetados'].add(calc.employee.id)
                components[comp_code]['valor_total'] += item.calculated_value
                components[comp_code]['quantidade_total'] += item.quantity
        
        # Converte para lista
        result = []
        for comp_data in components.values():
            result.append({
                'codigo': comp_data['codigo'],
                'nome': comp_data['nome'],
                'tipo': comp_data['tipo'],
                'funcionarios_afetados': len(comp_data['funcionarios_afetados']),
                'valor_total': str(comp_data['valor_total']),
                'quantidade_total': str(comp_data['quantidade_total'])
            })
        
        return sorted(result, key=lambda x: x['codigo'])
    
    def _get_taxes_summary(self, calculations) -> Dict[str, Any]:
        """Gera resumo de impostos e contribuições"""
        totals = calculations.aggregate(
            total_bruto=Sum('gross_amount'),
            total_inss=Sum('inss_amount'),
            total_irrf=Sum('irrf_amount'),
            total_fgts=Sum('fgts_amount')
        )
        
        total_bruto = totals['total_bruto'] or Decimal('0.00')
        
        return {
            'inss': {
                'funcionario': str(totals['total_inss'] or Decimal('0.00')),
                'empresa': str(total_bruto * Decimal('0.20')),  # 20% aproximado
                'total': str((totals['total_inss'] or Decimal('0.00')) + (total_bruto * Decimal('0.20')))
            },
            'irrf': {
                'valor': str(totals['total_irrf'] or Decimal('0.00')),
                'funcionarios_afetados': calculations.filter(irrf_amount__gt=0).count()
            },
            'fgts': {
                'valor': str(totals['total_fgts'] or Decimal('0.00')),
                'base_calculo': str(total_bruto)
            },
            'pis_cofins': {
                'pis': str(total_bruto * Decimal('0.0165')),  # 1.65%
                'cofins': str(total_bruto * Decimal('0.076')),  # 7.6%
                'total': str(total_bruto * Decimal('0.0925'))  # 9.25%
            },
            'contribuicoes_terceiros': {
                'sistema_s': str(total_bruto * Decimal('0.058')),  # 5.8%
                'rat_fap': str(total_bruto * Decimal('0.02')),  # 2% aproximado
                'total': str(total_bruto * Decimal('0.078'))  # 7.8%
            }
        }
    
    def _get_employees_detail(self, calculations) -> List[Dict[str, Any]]:
        """Gera detalhamento por funcionário"""
        employees_detail = []
        
        for calc in calculations:
            employee = calc.employee
            
            # Coleta componentes do funcionário
            components = []
            for item in calc.items.all():
                components.append({
                    'codigo': item.component.code,
                    'nome': item.component.name,
                    'tipo': item.component.type,
                    'valor': str(item.calculated_value),
                    'quantidade': str(item.quantity)
                })
            
            employee_data = {
                'codigo_funcionario': employee.employee_code,
                'nome': employee.full_name,
                'cpf': employee.cpf,
                'departamento': employee.department or 'Não Informado',
                'cargo': employee.position or 'Não Informado',
                'salario_base': str(calc.base_salary),
                'horas_trabalhadas': str(calc.worked_hours),
                'horas_extras': str(calc.overtime_hours),
                'valor_bruto': str(calc.gross_amount),
                'valor_liquido': str(calc.net_amount),
                'inss': str(calc.inss_amount),
                'irrf': str(calc.irrf_amount),
                'fgts': str(calc.fgts_amount),
                'componentes': components
            }
            
            employees_detail.append(employee_data)
        
        return sorted(employees_detail, key=lambda x: x['nome'])
    
    def _generate_accounting_entries(self, calculations) -> List[Dict[str, Any]]:
        """Gera lançamentos contábeis sugeridos"""
        totals = calculations.aggregate(
            total_bruto=Sum('gross_amount'),
            total_liquido=Sum('net_amount'),
            total_inss=Sum('inss_amount'),
            total_irrf=Sum('irrf_amount'),
            total_fgts=Sum('fgts_amount')
        )
        
        total_bruto = totals['total_bruto'] or Decimal('0.00')
        total_liquido = totals['total_liquido'] or Decimal('0.00')
        total_inss = totals['total_inss'] or Decimal('0.00')
        total_irrf = totals['total_irrf'] or Decimal('0.00')
        total_fgts = totals['total_fgts'] or Decimal('0.00')
        
        entries = [
            {
                'conta_debito': '6.1.1.01.001',
                'conta_credito': '2.1.1.01.001',
                'descricao': 'Provisão de Salários',
                'valor': str(total_liquido),
                'historico': 'Provisão de salários a pagar'
            },
            {
                'conta_debito': '6.1.1.01.002',
                'conta_credito': '2.1.1.02.001',
                'descricao': 'Provisão de INSS a Recolher',
                'valor': str(total_inss),
                'historico': 'INSS descontado dos funcionários'
            },
            {
                'conta_debito': '6.1.1.01.003',
                'conta_credito': '2.1.1.02.002',
                'descricao': 'Provisão de IRRF a Recolher',
                'valor': str(total_irrf),
                'historico': 'IRRF descontado dos funcionários'
            },
            {
                'conta_debito': '6.1.1.01.004',
                'conta_credito': '2.1.1.02.003',
                'descricao': 'Provisão de FGTS a Recolher',
                'valor': str(total_fgts),
                'historico': 'FGTS sobre folha de pagamento'
            },
            {
                'conta_debito': '6.1.1.02.001',
                'conta_credito': '2.1.1.02.001',
                'descricao': 'INSS Patronal',
                'valor': str(total_bruto * Decimal('0.20')),
                'historico': 'INSS patronal sobre folha'
            }
        ]
        
        return entries
    
    def _generate_json_report(self, report_data: Dict[str, Any]) -> bytes:
        """Gera relatório em formato JSON"""
        try:
            json_content = json.dumps(report_data, indent=2, ensure_ascii=False, default=str)
            return json_content.encode('utf-8')
        except Exception as e:
            raise ValidationError(f"Erro na geração do relatório JSON: {str(e)}")
    
    def _generate_csv_report(self, report_data: Dict[str, Any]) -> bytes:
        """Gera relatório em formato CSV"""
        try:
            output = io.StringIO()
            
            # Cabeçalho do relatório
            output.write(f"RELATÓRIO CONTÁBIL - {report_data['periodo']['nome']}\n")
            output.write(f"Período: {report_data['periodo']['mes']:02d}/{report_data['periodo']['ano']}\n")
            output.write(f"Gerado em: {report_data['metadados']['gerado_em']}\n\n")
            
            # Resumo geral
            output.write("RESUMO GERAL\n")
            resumo = report_data['resumo_geral']
            for key, value in resumo.items():
                output.write(f"{key},{value}\n")
            output.write("\n")
            
            # Detalhamento por funcionário
            output.write("DETALHAMENTO POR FUNCIONÁRIO\n")
            output.write("Nome,CPF,Departamento,Salário Base,Valor Bruto,Valor Líquido,INSS,IRRF,FGTS\n")
            
            for emp in report_data['detalhamento_funcionarios']:
                output.write(f"{emp['nome']},{emp['cpf']},{emp['departamento']},")
                output.write(f"{emp['salario_base']},{emp['valor_bruto']},{emp['valor_liquido']},")
                output.write(f"{emp['inss']},{emp['irrf']},{emp['fgts']}\n")
            
            return output.getvalue().encode('utf-8')
            
        except Exception as e:
            raise ValidationError(f"Erro na geração do relatório CSV: {str(e)}")
    
    def _generate_excel_report(self, report_data: Dict[str, Any]) -> bytes:
        """Gera relatório em formato Excel"""
        try:
            # Implementação básica usando openpyxl (se disponível)
            try:
                from openpyxl import Workbook
                from openpyxl.styles import Font, Alignment
                
                wb = Workbook()
                
                # Aba de resumo
                ws_resumo = wb.active
                ws_resumo.title = "Resumo Geral"
                
                # Cabeçalho
                ws_resumo['A1'] = f"RELATÓRIO CONTÁBIL - {report_data['periodo']['nome']}"
                ws_resumo['A1'].font = Font(bold=True, size=14)
                ws_resumo['A2'] = f"Período: {report_data['periodo']['mes']:02d}/{report_data['periodo']['ano']}"
                
                # Dados do resumo
                row = 4
                resumo = report_data['resumo_geral']
                for key, value in resumo.items():
                    ws_resumo[f'A{row}'] = key
                    ws_resumo[f'B{row}'] = value
                    row += 1
                
                # Aba de funcionários
                ws_funcionarios = wb.create_sheet("Funcionários")
                headers = ['Nome', 'CPF', 'Departamento', 'Salário Base', 'Valor Bruto', 'Valor Líquido', 'INSS', 'IRRF', 'FGTS']
                
                for col, header in enumerate(headers, 1):
                    ws_funcionarios.cell(row=1, column=col, value=header).font = Font(bold=True)
                
                for row, emp in enumerate(report_data['detalhamento_funcionarios'], 2):
                    ws_funcionarios.cell(row=row, column=1, value=emp['nome'])
                    ws_funcionarios.cell(row=row, column=2, value=emp['cpf'])
                    ws_funcionarios.cell(row=row, column=3, value=emp['departamento'])
                    ws_funcionarios.cell(row=row, column=4, value=float(emp['salario_base']))
                    ws_funcionarios.cell(row=row, column=5, value=float(emp['valor_bruto']))
                    ws_funcionarios.cell(row=row, column=6, value=float(emp['valor_liquido']))
                    ws_funcionarios.cell(row=row, column=7, value=float(emp['inss']))
                    ws_funcionarios.cell(row=row, column=8, value=float(emp['irrf']))
                    ws_funcionarios.cell(row=row, column=9, value=float(emp['fgts']))
                
                # Salva em bytes
                output = io.BytesIO()
                wb.save(output)
                return output.getvalue()
                
            except ImportError:
                # Se openpyxl não estiver disponível, retorna CSV
                return self._generate_csv_report(report_data)
                
        except Exception as e:
            raise ValidationError(f"Erro na geração do relatório Excel: {str(e)}")
    
    def generate_sped_ecf_data(self, period: PayrollPeriod) -> Dict[str, Any]:
        """Gera dados para SPED ECF (Escrituração Contábil Fiscal)"""
        calculations = period.calculations.filter(status__in=['calculado', 'aprovado', 'pago'])
        
        totals = calculations.aggregate(
            total_bruto=Sum('gross_amount'),
            total_inss=Sum('inss_amount'),
            total_irrf=Sum('irrf_amount'),
            total_fgts=Sum('fgts_amount')
        )
        
        sped_data = {
            'registro_0000': {
                'tipo_registro': '0000',
                'cod_ver': '1000',
                'tipo_escrit': '0',  # Original
                'ind_sit_esp': '0',  # Situação normal
                'num_rec_anterior': '',
                'dt_ini': period.start_date.strftime('%d%m%Y'),
                'dt_fin': period.end_date.strftime('%d%m%Y'),
                'nome': 'EMPRESA EXEMPLO LTDA',
                'cnpj': '00000000000000',
                'uf': 'SP',
                'ie': '',
                'cod_mun': '3550308',  # São Paulo
                'im': '',
                'suframa': '',
                'ind_perfil': 'A',
                'ind_ativ': '0'
            },
            'registro_j001': {
                'tipo_registro': 'J001',
                'ind_mov': '0' if calculations.exists() else '1'
            },
            'registro_j005': {
                'tipo_registro': 'J005',
                'dt_ini': period.start_date.strftime('%d%m%Y'),
                'dt_fin': period.end_date.strftime('%d%m%Y'),
                'id_dem': 'FOLHA_PAGAMENTO',
                'cab_dem': f'Folha de Pagamento {period.reference_month:02d}/{period.reference_year}'
            }
        }
        
        return sped_data
    
    def get_report_log(self) -> List[Dict[str, Any]]:
        """Retorna log das operações de relatório"""
        return self.report_log


class PayrollIntegrationService:
    """Serviço para integração com sistemas contábeis externos"""
    
    def __init__(self):
        self.integration_log = []
    
    def export_to_dominio_sistemas(self, period: PayrollPeriod) -> Dict[str, Any]:
        """Exporta dados para sistema Domínio"""
        # Implementação específica para Domínio Sistemas
        pass
    
    def export_to_alterdata(self, period: PayrollPeriod) -> Dict[str, Any]:
        """Exporta dados para sistema Alterdata"""
        # Implementação específica para Alterdata
        pass
    
    def export_to_senior(self, period: PayrollPeriod) -> Dict[str, Any]:
        """Exporta dados para sistema Senior"""
        # Implementação específica para Senior
        pass