"""
Cliente para integração com APIs governamentais (eSocial, Receita Federal, etc.)
"""
import requests
import logging
from typing import Dict, Optional, List
from datetime import datetime, date
from django.conf import settings
from django.core.cache import cache
from .base_client import BaseAPIClient
from .exceptions import GovernmentAPIError, ValidationError

logger = logging.getLogger(__name__)


class eSocialClient(BaseAPIClient):
    """Cliente para integração com eSocial"""
    
    def __init__(self):
        super().__init__(
            base_url=getattr(settings, 'ESOCIAL_API_URL', 'https://webservices.producaorestrita.esocial.gov.br'),
            timeout=60,
            max_retries=3
        )
        self.certificate_path = getattr(settings, 'ESOCIAL_CERTIFICATE_PATH', '')
        self.certificate_password = getattr(settings, 'ESOCIAL_CERTIFICATE_PASSWORD', '')
        self.employer_id = getattr(settings, 'ESOCIAL_EMPLOYER_ID', '')
    
    def get_headers(self) -> Dict[str, str]:
        """Headers padrão para requisições eSocial"""
        return {
            'Content-Type': 'application/xml',
            'Accept': 'application/xml',
            'User-Agent': 'SistemaRH-eSocial/1.0'
        }
    
    def send_employee_admission(self, employee_data: Dict) -> Dict:
        """
        Envia evento S-2200 (Cadastramento Inicial do Vínculo)
        
        Args:
            employee_data: Dados do funcionário para admissão
            
        Returns:
            Dict com resultado do envio
        """
        try:
            xml_payload = self._build_s2200_xml(employee_data)
            
            response = self.post('/eventos', xml_payload, headers={
                **self.get_headers(),
                'Content-Type': 'application/xml'
            })
            
            result = self._parse_esocial_response(response)
            
            logger.info(f"Admissão enviada ao eSocial: CPF {employee_data.get('cpf')}")
            return result
            
        except Exception as e:
            logger.error(f"Erro ao enviar admissão eSocial: {str(e)}")
            raise GovernmentAPIError(f"Falha no envio eSocial: {str(e)}")
    
    def send_payroll_data(self, payroll_data: Dict) -> Dict:
        """
        Envia evento S-1200 (Remuneração de trabalhador)
        
        Args:
            payroll_data: Dados da folha de pagamento
            
        Returns:
            Dict com resultado do envio
        """
        try:
            xml_payload = self._build_s1200_xml(payroll_data)
            
            response = self.post('/eventos', xml_payload, headers=self.get_headers())
            result = self._parse_esocial_response(response)
            
            logger.info(f"Folha enviada ao eSocial: período {payroll_data.get('period')}")
            return result
            
        except Exception as e:
            logger.error(f"Erro ao enviar folha eSocial: {str(e)}")
            raise GovernmentAPIError(f"Falha no envio folha eSocial: {str(e)}")
    
    def get_event_status(self, receipt_id: str) -> Dict:
        """
        Consulta status de evento enviado
        
        Args:
            receipt_id: ID do recibo do evento
            
        Returns:
            Dict com status do evento
        """
        cache_key = f"esocial_status_{receipt_id}"
        cached_status = cache.get(cache_key)
        
        if cached_status:
            return cached_status
            
        try:
            response = self.get(f'/consulta/{receipt_id}')
            status = self._parse_status_response(response)
            
            # Cache por 30 minutos se processado, 5 minutos se pendente
            cache_time = 1800 if status.get('processed') else 300
            cache.set(cache_key, status, cache_time)
            
            return status
            
        except Exception as e:
            logger.error(f"Erro ao consultar status eSocial: {str(e)}")
            raise GovernmentAPIError(f"Falha na consulta eSocial: {str(e)}")
    
    def _build_s2200_xml(self, employee_data: Dict) -> str:
        """Constrói XML para evento S-2200"""
        return f"""<?xml version="1.0" encoding="UTF-8"?>
        <eSocial xmlns="http://www.esocial.gov.br/schema/evt/evtAdmissao/v_S_01_02_00">
            <evtAdmissao Id="ID1{self.employer_id}{datetime.now().strftime('%Y%m%d%H%M%S')}">
                <ideEvento>
                    <indRetif>1</indRetif>
                    <tpAmb>2</tpAmb>
                    <procEmi>1</procEmi>
                    <verProc>1.0</verProc>
                </ideEvento>
                <ideEmpregador>
                    <tpInsc>1</tpInsc>
                    <nrInsc>{self.employer_id}</nrInsc>
                </ideEmpregador>
                <trabalhador>
                    <cpfTrab>{employee_data.get('cpf', '').replace('.', '').replace('-', '')}</cpfTrab>
                    <nmTrab>{employee_data.get('full_name', '')}</nmTrab>
                    <sexo>{employee_data.get('gender', 'M')}</sexo>
                    <racaCor>{employee_data.get('race', '1')}</racaCor>
                    <estCiv>{employee_data.get('marital_status', '1')}</estCiv>
                    <grauInstr>{employee_data.get('education_level', '08')}</grauInstr>
                    <nmSoc>{employee_data.get('social_name', '')}</nmSoc>
                    <nascimento>
                        <dtNascto>{employee_data.get('birth_date', '').strftime('%Y-%m-%d') if employee_data.get('birth_date') else ''}</dtNascto>
                        <paisNascto>105</paisNascto>
                        <paisNac>105</paisNac>
                    </nascimento>
                </trabalhador>
                <vinculo>
                    <matricula>{employee_data.get('employee_code', '')}</matricula>
                    <tpRegTrab>1</tpRegTrab>
                    <tpRegPrev>1</tpRegPrev>
                    <dtAdm>{employee_data.get('hire_date', '').strftime('%Y-%m-%d') if employee_data.get('hire_date') else ''}</dtAdm>
                    <codCateg>{employee_data.get('category_code', '101')}</codCateg>
                </vinculo>
            </evtAdmissao>
        </eSocial>"""
    
    def _build_s1200_xml(self, payroll_data: Dict) -> str:
        """Constrói XML para evento S-1200"""
        return f"""<?xml version="1.0" encoding="UTF-8"?>
        <eSocial xmlns="http://www.esocial.gov.br/schema/evt/evtRemun/v_S_01_02_00">
            <evtRemun Id="ID1{self.employer_id}{datetime.now().strftime('%Y%m%d%H%M%S')}">
                <ideEvento>
                    <indRetif>1</indRetif>
                    <tpAmb>2</tpAmb>
                    <procEmi>1</procEmi>
                    <verProc>1.0</verProc>
                </ideEvento>
                <ideEmpregador>
                    <tpInsc>1</tpInsc>
                    <nrInsc>{self.employer_id}</nrInsc>
                </ideEmpregador>
                <ideTrabalhador>
                    <cpfTrab>{payroll_data.get('cpf', '').replace('.', '').replace('-', '')}</cpfTrab>
                </ideTrabalhador>
                <dmDev>
                    <ideDmDev>{payroll_data.get('period', '')}</ideDmDev>
                    <codCateg>{payroll_data.get('category_code', '101')}</codCateg>
                    <infoPerApur>
                        <ideEstabLot>
                            <tpInsc>1</tpInsc>
                            <nrInsc>{self.employer_id}</nrInsc>
                            <codLotacao>001</codLotacao>
                            <detVerbas>
                                <codRubr>1000</codRubr>
                                <ideTabRubr>001</ideTabRubr>
                                <qtdRubr>1</qtdRubr>
                                <fatorRubr>1</fatorRubr>
                                <vrUnit>{payroll_data.get('base_salary', 0)}</vrUnit>
                                <vrRubr>{payroll_data.get('total_amount', 0)}</vrRubr>
                            </detVerbas>
                        </ideEstabLot>
                    </infoPerApur>
                </dmDev>
            </evtRemun>
        </eSocial>"""
    
    def _parse_esocial_response(self, response: Dict) -> Dict:
        """Parse da resposta do eSocial"""
        return {
            'success': response.get('status') == 'success',
            'receipt_id': response.get('receipt_id'),
            'protocol': response.get('protocol'),
            'errors': response.get('errors', []),
            'warnings': response.get('warnings', [])
        }
    
    def _parse_status_response(self, response: Dict) -> Dict:
        """Parse da resposta de status"""
        return {
            'processed': response.get('processed', False),
            'status': response.get('status'),
            'errors': response.get('errors', []),
            'processing_date': response.get('processing_date')
        }


class ReceitaFederalClient(BaseAPIClient):
    """Cliente para integração com Receita Federal"""
    
    def __init__(self):
        super().__init__(
            base_url=getattr(settings, 'RECEITA_API_URL', 'https://servicos.receita.fazenda.gov.br'),
            timeout=30,
            max_retries=3
        )
    
    def get_headers(self) -> Dict[str, str]:
        """Headers padrão para requisições da Receita Federal"""
        return {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'User-Agent': 'SistemaRH/1.0'
        }
    
    def validate_cpf(self, cpf: str) -> Dict:
        """
        Valida CPF na Receita Federal
        
        Args:
            cpf: CPF para validação
            
        Returns:
            Dict com resultado da validação
        """
        cache_key = f"cpf_validation_{cpf}"
        cached_result = cache.get(cache_key)
        
        if cached_result:
            return cached_result
            
        try:
            clean_cpf = cpf.replace('.', '').replace('-', '')
            
            response = self.get(f'/cpf/consulta/{clean_cpf}')
            
            result = {
                'valid': response.get('valid', False),
                'name': response.get('name', ''),
                'birth_date': response.get('birth_date'),
                'status': response.get('status', ''),
                'validation_date': datetime.now().isoformat()
            }
            
            # Cache por 24 horas
            cache.set(cache_key, result, 86400)
            
            logger.info(f"CPF validado na Receita: {cpf}")
            return result
            
        except Exception as e:
            logger.error(f"Erro ao validar CPF: {str(e)}")
            raise GovernmentAPIError(f"Falha na validação CPF: {str(e)}")
    
    def validate_cnpj(self, cnpj: str) -> Dict:
        """
        Valida CNPJ na Receita Federal
        
        Args:
            cnpj: CNPJ para validação
            
        Returns:
            Dict com resultado da validação
        """
        cache_key = f"cnpj_validation_{cnpj}"
        cached_result = cache.get(cache_key)
        
        if cached_result:
            return cached_result
            
        try:
            clean_cnpj = cnpj.replace('.', '').replace('/', '').replace('-', '')
            
            response = self.get(f'/cnpj/consulta/{clean_cnpj}')
            
            result = {
                'valid': response.get('valid', False),
                'company_name': response.get('company_name', ''),
                'trade_name': response.get('trade_name', ''),
                'status': response.get('status', ''),
                'activity_code': response.get('activity_code', ''),
                'validation_date': datetime.now().isoformat()
            }
            
            # Cache por 24 horas
            cache.set(cache_key, result, 86400)
            
            logger.info(f"CNPJ validado na Receita: {cnpj}")
            return result
            
        except Exception as e:
            logger.error(f"Erro ao validar CNPJ: {str(e)}")
            raise GovernmentAPIError(f"Falha na validação CNPJ: {str(e)}")


class GovernmentSyncService:
    """Serviço de sincronização com dados governamentais"""
    
    def __init__(self):
        self.esocial_client = eSocialClient()
        self.receita_client = ReceitaFederalClient()
    
    def sync_employee_admission(self, employee_data: Dict) -> Dict:
        """
        Sincroniza admissão de funcionário com eSocial
        
        Args:
            employee_data: Dados do funcionário
            
        Returns:
            Dict com resultado da sincronização
        """
        try:
            # Validar CPF primeiro
            cpf_validation = self.receita_client.validate_cpf(employee_data['cpf'])
            
            if not cpf_validation['valid']:
                return {
                    'success': False,
                    'error': 'CPF inválido na Receita Federal',
                    'details': cpf_validation
                }
            
            # Enviar para eSocial
            esocial_result = self.esocial_client.send_employee_admission(employee_data)
            
            return {
                'success': esocial_result['success'],
                'esocial_receipt': esocial_result.get('receipt_id'),
                'cpf_validation': cpf_validation,
                'errors': esocial_result.get('errors', [])
            }
            
        except Exception as e:
            logger.error(f"Erro na sincronização de admissão: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def sync_payroll_period(self, payroll_data: List[Dict]) -> Dict:
        """
        Sincroniza período de folha com eSocial
        
        Args:
            payroll_data: Lista com dados da folha de todos os funcionários
            
        Returns:
            Dict com resultado da sincronização
        """
        results = {
            'success': True,
            'total_employees': len(payroll_data),
            'successful_sends': 0,
            'failed_sends': 0,
            'receipts': [],
            'errors': []
        }
        
        for employee_payroll in payroll_data:
            try:
                result = self.esocial_client.send_payroll_data(employee_payroll)
                
                if result['success']:
                    results['successful_sends'] += 1
                    results['receipts'].append(result.get('receipt_id'))
                else:
                    results['failed_sends'] += 1
                    results['errors'].extend(result.get('errors', []))
                    
            except Exception as e:
                results['failed_sends'] += 1
                results['errors'].append(f"Erro no CPF {employee_payroll.get('cpf')}: {str(e)}")
        
        results['success'] = results['failed_sends'] == 0
        
        logger.info(f"Sincronização folha: {results['successful_sends']}/{results['total_employees']} enviados")
        return results