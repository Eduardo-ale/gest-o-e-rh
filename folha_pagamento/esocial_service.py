"""
Serviço para exportação de dados para eSocial
"""
import json
import xml.etree.ElementTree as ET
from datetime import datetime, date
from decimal import Decimal
from typing import Dict, List, Optional, Any
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.conf import settings
import logging

from .models import PayrollPeriod, PayrollCalculation
from authentication.models import Employee

logger = logging.getLogger(__name__)


class ESocialExportService:
    """Serviço para exportação de dados para eSocial"""
    
    def __init__(self):
        self.validation_errors = []
        self.export_log = []
    
    def export_payroll_to_esocial(self, period: PayrollPeriod) -> Dict[str, Any]:
        """
        Exporta dados da folha de pagamento para formato eSocial
        
        Args:
            period: Período da folha de pagamento
            
        Returns:
            Dict contendo os dados formatados para eSocial
        """
        if not period.is_closed:
            raise ValidationError("Período deve estar fechado para exportação eSocial")
        
        self.validation_errors = []
        self.export_log = []
        
        try:
            # Valida dados antes da exportação
            self._validate_period_data(period)
            
            if self.validation_errors:
                raise ValidationError(f"Erros de validação encontrados: {self.validation_errors}")
            
            # Gera estrutura eSocial
            esocial_data = self._generate_esocial_structure(period)
            
            # Log da exportação
            self.export_log.append({
                'timestamp': timezone.now().isoformat(),
                'action': 'export_generated',
                'period': f"{period.reference_month:02d}/{period.reference_year}",
                'total_employees': len(esocial_data.get('funcionarios', []))
            })
            
            logger.info(f"Exportação eSocial gerada para período {period}")
            
            return esocial_data
            
        except Exception as e:
            logger.error(f"Erro na exportação eSocial: {str(e)}")
            raise
    
    def _validate_period_data(self, period: PayrollPeriod) -> None:
        """Valida dados do período antes da exportação"""
        calculations = period.calculations.filter(status__in=['calculado', 'aprovado', 'pago'])
        
        if not calculations.exists():
            self.validation_errors.append("Nenhum cálculo válido encontrado no período")
            return
        
        for calc in calculations:
            employee = calc.employee
            
            # Validações obrigatórias para eSocial
            if not employee.cpf:
                self.validation_errors.append(f"CPF obrigatório para funcionário {employee.full_name}")
            
            if not employee.pis:
                self.validation_errors.append(f"PIS obrigatório para funcionário {employee.full_name}")
            
            if not employee.full_name:
                self.validation_errors.append(f"Nome completo obrigatório para funcionário {employee.employee_code}")
            
            if not employee.birth_date:
                self.validation_errors.append(f"Data de nascimento obrigatória para funcionário {employee.full_name}")
            
            if not employee.hire_date:
                self.validation_errors.append(f"Data de admissão obrigatória para funcionário {employee.full_name}")
            
            # Validações de valores
            if calc.gross_amount <= 0:
                self.validation_errors.append(f"Valor bruto inválido para funcionário {employee.full_name}")
    
    def _generate_esocial_structure(self, period: PayrollPeriod) -> Dict[str, Any]:
        """Gera estrutura de dados no formato eSocial"""
        calculations = period.calculations.filter(status__in=['calculado', 'aprovado', 'pago'])
        
        # Cabeçalho do evento
        esocial_data = {
            'evento': 'S-1200',  # Remuneração de trabalhador
            'versao': '1.0',
            'id': f"ID{period.reference_year}{period.reference_month:02d}{period.id}",
            'periodo': {
                'iniValid': f"{period.reference_year}-{period.reference_month:02d}",
                'fimValid': None
            },
            'ideEmpregador': {
                'tpInsc': '1',  # CNPJ
                'nrInsc': settings.COMPANY_CNPJ if hasattr(settings, 'COMPANY_CNPJ') else '00000000000000'
            },
            'infoComplem': {
                'dtTrans11096': period.payment_date.strftime('%Y-%m-%d'),
                'infoProcJud': []
            },
            'funcionarios': []
        }
        
        # Dados dos funcionários
        for calc in calculations:
            employee_data = self._generate_employee_esocial_data(calc)
            esocial_data['funcionarios'].append(employee_data)
        
        return esocial_data
    
    def _generate_employee_esocial_data(self, calculation: PayrollCalculation) -> Dict[str, Any]:
        """Gera dados do funcionário no formato eSocial"""
        employee = calculation.employee
        
        # Informações do trabalhador
        employee_data = {
            'cpfTrab': employee.cpf.replace('.', '').replace('-', ''),
            'nisTrab': employee.pis.replace('.', '').replace('-', ''),
            'nmTrab': employee.full_name,
            'dtNascto': employee.birth_date.strftime('%Y-%m-%d') if employee.birth_date else None,
            'codCateg': '101',  # Empregado - CLT
            'natAtividade': '1',  # Trabalho urbano
            'dtInicio': employee.hire_date.strftime('%Y-%m-%d') if employee.hire_date else None,
            
            # Remuneração
            'infoMV': {
                'indMV': '3',  # Remuneração mensal
                'remunOutrEmpr': []
            },
            
            # Informações de remuneração
            'dmDev': [{
                'ideDmDev': f"FOLHA{calculation.period.reference_month:02d}{calculation.period.reference_year}",
                'codCateg': '101',
                
                # Informações de remuneração
                'infoRRA': {
                    'tpProcRRA': None,
                    'nrProcRRA': None,
                    'descRRA': None,
                    'qtdMesesRRA': None,
                    'despProcJud': None,
                    'ideAdv': []
                },
                
                # Rubricas
                'infoPerApur': {
                    'ideEstabLot': [{
                        'tpInsc': '1',
                        'nrInsc': settings.COMPANY_CNPJ if hasattr(settings, 'COMPANY_CNPJ') else '00000000000000',
                        'codLotacao': 'GERAL',
                        
                        # Detalhamento das rubricas
                        'detVerbas': self._generate_rubricas_esocial(calculation),
                        
                        # Informações de agentes nocivos
                        'infoAgNocivo': {
                            'grauExp': '1'  # Não exposição
                        },
                        
                        # Informações simples
                        'infoSimples': {
                            'indSimples': '1'  # Não optante pelo Simples
                        }
                    }]
                }
            }],
            
            # Informações complementares
            'infoComplem': {
                'nmTrab': employee.full_name,
                'dtNascto': employee.birth_date.strftime('%Y-%m-%d') if employee.birth_date else None,
                'sucessaoVinc': {
                    'tpInsc': None,
                    'nrInsc': None,
                    'matricAnt': None,
                    'dtTransf': None,
                    'observacao': None
                }
            }
        }
        
        return employee_data
    
    def _generate_rubricas_esocial(self, calculation: PayrollCalculation) -> List[Dict[str, Any]]:
        """Gera rubricas no formato eSocial"""
        rubricas = []
        
        # Adiciona itens do cálculo
        for item in calculation.items.all():
            rubrica = {
                'codRubr': item.component.code,
                'ideTabRubr': 'EMPRESA',
                'qtdRubr': str(item.quantity),
                'fatorRubr': str(item.rate),
                'vrUnit': str(item.reference_value),
                'vrRubr': str(item.calculated_value)
            }
            rubricas.append(rubrica)
        
        # Adiciona rubricas obrigatórias (INSS, IRRF, FGTS)
        if calculation.inss_amount > 0:
            rubricas.append({
                'codRubr': 'INSS',
                'ideTabRubr': 'GOVERNO',
                'qtdRubr': '1.0000',
                'fatorRubr': '1.0000',
                'vrUnit': str(calculation.inss_amount),
                'vrRubr': str(calculation.inss_amount)
            })
        
        if calculation.irrf_amount > 0:
            rubricas.append({
                'codRubr': 'IRRF',
                'ideTabRubr': 'GOVERNO',
                'qtdRubr': '1.0000',
                'fatorRubr': '1.0000',
                'vrUnit': str(calculation.irrf_amount),
                'vrRubr': str(calculation.irrf_amount)
            })
        
        if calculation.fgts_amount > 0:
            rubricas.append({
                'codRubr': 'FGTS',
                'ideTabRubr': 'GOVERNO',
                'qtdRubr': '1.0000',
                'fatorRubr': '1.0000',
                'vrUnit': str(calculation.fgts_amount),
                'vrRubr': str(calculation.fgts_amount)
            })
        
        return rubricas
    
    def export_to_xml(self, esocial_data: Dict[str, Any]) -> str:
        """Converte dados eSocial para formato XML"""
        try:
            # Cria elemento raiz
            root = ET.Element('eSocial', xmlns='http://www.esocial.gov.br/schema/evt/evtRemun/v_S_01_02_00')
            
            # Evento
            evento = ET.SubElement(root, 'evtRemun', Id=esocial_data['id'])
            
            # IDE Evento
            ide_evento = ET.SubElement(evento, 'ideEvento')
            ET.SubElement(ide_evento, 'indRetif').text = '1'  # Arquivo original
            ET.SubElement(ide_evento, 'nrRecibo').text = ''
            ET.SubElement(ide_evento, 'indGuia').text = '1'  # Guia de recolhimento mensal
            ET.SubElement(ide_evento, 'perApur').text = esocial_data['periodo']['iniValid']
            
            # IDE Empregador
            ide_empregador = ET.SubElement(evento, 'ideEmpregador')
            ET.SubElement(ide_empregador, 'tpInsc').text = esocial_data['ideEmpregador']['tpInsc']
            ET.SubElement(ide_empregador, 'nrInsc').text = esocial_data['ideEmpregador']['nrInsc']
            
            # IDE Trabalhador (para cada funcionário)
            for funcionario in esocial_data['funcionarios']:
                ide_trabalhador = ET.SubElement(evento, 'ideTrabalhador')
                ET.SubElement(ide_trabalhador, 'cpfTrab').text = funcionario['cpfTrab']
                ET.SubElement(ide_trabalhador, 'nisTrab').text = funcionario['nisTrab']
                
                # Adiciona demais elementos conforme estrutura eSocial
                # (implementação simplificada)
            
            # Converte para string XML
            xml_str = ET.tostring(root, encoding='unicode', method='xml')
            
            # Adiciona declaração XML
            xml_declaration = '<?xml version="1.0" encoding="UTF-8"?>\n'
            return xml_declaration + xml_str
            
        except Exception as e:
            logger.error(f"Erro na conversão para XML: {str(e)}")
            raise ValidationError(f"Erro na geração do XML eSocial: {str(e)}")
    
    def export_to_json(self, esocial_data: Dict[str, Any]) -> str:
        """Converte dados eSocial para formato JSON"""
        try:
            return json.dumps(esocial_data, indent=2, ensure_ascii=False, default=str)
        except Exception as e:
            logger.error(f"Erro na conversão para JSON: {str(e)}")
            raise ValidationError(f"Erro na geração do JSON eSocial: {str(e)}")
    
    def get_validation_errors(self) -> List[str]:
        """Retorna erros de validação encontrados"""
        return self.validation_errors
    
    def get_export_log(self) -> List[Dict[str, Any]]:
        """Retorna log das operações de exportação"""
        return self.export_log


class ESocialValidationService:
    """Serviço para validação de dados eSocial"""
    
    @staticmethod
    def validate_cpf(cpf: str) -> bool:
        """Valida CPF"""
        if not cpf:
            return False
        
        # Remove formatação
        cpf = cpf.replace('.', '').replace('-', '')
        
        # Verifica se tem 11 dígitos
        if len(cpf) != 11:
            return False
        
        # Verifica se não são todos iguais
        if cpf == cpf[0] * 11:
            return False
        
        # Calcula primeiro dígito verificador
        soma = sum(int(cpf[i]) * (10 - i) for i in range(9))
        resto = soma % 11
        digito1 = 0 if resto < 2 else 11 - resto
        
        # Calcula segundo dígito verificador
        soma = sum(int(cpf[i]) * (11 - i) for i in range(10))
        resto = soma % 11
        digito2 = 0 if resto < 2 else 11 - resto
        
        # Verifica se os dígitos estão corretos
        return cpf[9] == str(digito1) and cpf[10] == str(digito2)
    
    @staticmethod
    def validate_pis(pis: str) -> bool:
        """Valida PIS/PASEP"""
        if not pis:
            return False
        
        # Remove formatação
        pis = pis.replace('.', '').replace('-', '')
        
        # Verifica se tem 11 dígitos
        if len(pis) != 11:
            return False
        
        # Sequência de multiplicadores
        multiplicadores = [3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        
        # Calcula dígito verificador
        soma = sum(int(pis[i]) * multiplicadores[i] for i in range(10))
        resto = soma % 11
        
        if resto < 2:
            digito = 0
        else:
            digito = 11 - resto
        
        return int(pis[10]) == digito
    
    @staticmethod
    def validate_cnpj(cnpj: str) -> bool:
        """Valida CNPJ"""
        if not cnpj:
            return False
        
        # Remove formatação
        cnpj = cnpj.replace('.', '').replace('/', '').replace('-', '')
        
        # Verifica se tem 14 dígitos
        if len(cnpj) != 14:
            return False
        
        # Verifica se não são todos iguais
        if cnpj == cnpj[0] * 14:
            return False
        
        # Calcula primeiro dígito verificador
        multiplicadores1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        soma = sum(int(cnpj[i]) * multiplicadores1[i] for i in range(12))
        resto = soma % 11
        digito1 = 0 if resto < 2 else 11 - resto
        
        # Calcula segundo dígito verificador
        multiplicadores2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        soma = sum(int(cnpj[i]) * multiplicadores2[i] for i in range(13))
        resto = soma % 11
        digito2 = 0 if resto < 2 else 11 - resto
        
        # Verifica se os dígitos estão corretos
        return cnpj[12] == str(digito1) and cnpj[13] == str(digito2)