import uuid
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime, date
from typing import Dict, List, Optional, Tuple
from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.contrib.auth.models import User

from .models import (
    PayrollPeriod, PayrollCalculation, PayrollCalculationItem,
    SalaryComponent, Payslip
)
from authentication.models import Employee, AuditLog


class SalaryCalculator:
    """Classe responsável pelos cálculos salariais"""
    
    # Tabelas de INSS 2024 (valores de exemplo - devem ser atualizados conforme legislação)
    INSS_TABLE = [
        (Decimal('1412.00'), Decimal('0.075')),  # 7.5%
        (Decimal('2666.68'), Decimal('0.09')),   # 9%
        (Decimal('4000.03'), Decimal('0.12')),   # 12%
        (Decimal('7786.02'), Decimal('0.14')),   # 14%
    ]
    
    # Tabela de IRRF 2024 (valores de exemplo)
    IRRF_TABLE = [
        (Decimal('2112.00'), Decimal('0.00'), Decimal('0.00')),      # Isento
        (Decimal('2826.65'), Decimal('0.075'), Decimal('158.40')),   # 7.5%
        (Decimal('3751.05'), Decimal('0.15'), Decimal('370.40')),    # 15%
        (Decimal('4664.68'), Decimal('0.225'), Decimal('651.73')),   # 22.5%
        (float('inf'), Decimal('0.275'), Decimal('884.96')),         # 27.5%
    ]
    
    # FGTS
    FGTS_RATE = Decimal('0.08')  # 8%
    
    def __init__(self):
        self.calculation_log = []
    
    def calculate_base_salary(self, employee: Employee, worked_hours: Decimal, 
                            expected_hours: Decimal = Decimal('220')) -> Decimal:
        """Calcula o salário base proporcional às horas trabalhadas"""
        if expected_hours == 0:
            return Decimal('0.00')
        
        proportion = worked_hours / expected_hours
        base_amount = employee.base_salary * proportion
        
        self.calculation_log.append({
            'step': 'base_salary',
            'formula': f'{employee.base_salary} * ({worked_hours} / {expected_hours})',
            'result': base_amount
        })
        
        return self._round_currency(base_amount)
    
    def calculate_overtime(self, employee: Employee, overtime_hours: Decimal,
                         overtime_rate: Decimal = Decimal('1.5')) -> Decimal:
        """Calcula horas extras"""
        if overtime_hours <= 0:
            return Decimal('0.00')
        
        # Valor da hora normal (salário base / 220 horas)
        hourly_rate = employee.base_salary / Decimal('220')
        overtime_amount = overtime_hours * hourly_rate * overtime_rate
        
        self.calculation_log.append({
            'step': 'overtime',
            'formula': f'{overtime_hours} * {hourly_rate} * {overtime_rate}',
            'result': overtime_amount
        })
        
        return self._round_currency(overtime_amount)
    
    def calculate_inss(self, gross_salary: Decimal) -> Decimal:
        """Calcula desconto do INSS baseado na tabela progressiva"""
        if gross_salary <= 0:
            return Decimal('0.00')
        
        inss_amount = Decimal('0.00')
        previous_limit = Decimal('0.00')
        
        for limit, rate in self.INSS_TABLE:
            if gross_salary <= previous_limit:
                break
            
            taxable_amount = min(gross_salary, limit) - previous_limit
            inss_portion = taxable_amount * rate
            inss_amount += inss_portion
            
            self.calculation_log.append({
                'step': f'inss_bracket_{rate}',
                'formula': f'{taxable_amount} * {rate}',
                'result': inss_portion
            })
            
            previous_limit = limit
            
            if gross_salary <= limit:
                break
        
        return self._round_currency(inss_amount)
    
    def calculate_irrf(self, gross_salary: Decimal, inss_amount: Decimal,
                      dependents: int = 0) -> Decimal:
        """Calcula Imposto de Renda Retido na Fonte"""
        # Base de cálculo = salário bruto - INSS - (dependentes * valor por dependente)
        dependent_deduction = Decimal('189.59') * dependents  # Valor 2024
        taxable_income = gross_salary - inss_amount - dependent_deduction
        
        if taxable_income <= 0:
            return Decimal('0.00')
        
        for limit, rate, deduction in self.IRRF_TABLE:
            if taxable_income <= limit:
                if rate == 0:
                    irrf_amount = Decimal('0.00')
                else:
                    irrf_amount = (taxable_income * rate) - deduction
                    irrf_amount = max(irrf_amount, Decimal('0.00'))
                
                self.calculation_log.append({
                    'step': 'irrf',
                    'formula': f'({taxable_income} * {rate}) - {deduction}',
                    'result': irrf_amount
                })
                
                return self._round_currency(irrf_amount)
        
        return Decimal('0.00')
    
    def calculate_fgts(self, gross_salary: Decimal) -> Decimal:
        """Calcula FGTS (não é desconto, mas informativo)"""
        fgts_amount = gross_salary * self.FGTS_RATE
        
        self.calculation_log.append({
            'step': 'fgts',
            'formula': f'{gross_salary} * {self.FGTS_RATE}',
            'result': fgts_amount
        })
        
        return self._round_currency(fgts_amount)
    
    def calculate_component_value(self, component: SalaryComponent, 
                                reference_value: Decimal,
                                quantity: Decimal = Decimal('1.00')) -> Tuple[Decimal, str]:
        """Calcula o valor de um componente salarial específico"""
        if component.calculation_type == 'fixo':
            value = component.default_value * quantity
            formula = f'{component.default_value} * {quantity}'
        
        elif component.calculation_type == 'percentual':
            rate = component.default_value / Decimal('100')
            value = reference_value * rate * quantity
            formula = f'{reference_value} * {rate} * {quantity}'
        
        elif component.calculation_type == 'formula':
            # Implementação básica de fórmulas - pode ser expandida
            try:
                # Substitui variáveis na fórmula
                formula_str = component.formula.replace('base_salary', str(reference_value))
                formula_str = formula_str.replace('quantity', str(quantity))
                
                # Avalia a fórmula (cuidado com segurança em produção)
                value = Decimal(str(eval(formula_str)))
                formula = formula_str
            except:
                value = Decimal('0.00')
                formula = f'Erro na fórmula: {component.formula}'
        
        else:
            value = Decimal('0.00')
            formula = 'Tipo de cálculo não reconhecido'
        
        return self._round_currency(value), formula
    
    def _round_currency(self, value: Decimal) -> Decimal:
        """Arredonda valores monetários para 2 casas decimais"""
        return value.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


class PayrollService:
    """Serviço principal para processamento de folha de pagamento"""
    
    def __init__(self):
        self.calculator = SalaryCalculator()
    
    @transaction.atomic
    def calculate_payroll(self, period: PayrollPeriod, 
                         employee_ids: Optional[List[str]] = None,
                         user: Optional[User] = None) -> List[PayrollCalculation]:
        """Calcula a folha de pagamento para um período"""
        if period.is_closed:
            raise ValidationError("Não é possível calcular folha para período fechado")
        
        # Atualiza status do período
        period.status = 'processando'
        period.save()
        
        try:
            # Define quais funcionários calcular
            if employee_ids:
                employees = Employee.objects.filter(
                    id__in=employee_ids,
                    status='ativo'
                )
            else:
                employees = Employee.objects.filter(status='ativo')
            
            calculations = []
            
            for employee in employees:
                try:
                    calculation = self._calculate_employee_payroll(period, employee, user)
                    calculations.append(calculation)
                    
                    # Log da ação
                    if user:
                        AuditLog.log_action(
                            user=user,
                            action='create',
                            obj=calculation,
                            changes={'status': 'calculated'}
                        )
                
                except Exception as e:
                    # Cria registro com erro
                    calculation = PayrollCalculation.objects.create(
                        period=period,
                        employee=employee,
                        base_salary=employee.base_salary,
                        status='erro',
                        error_message=str(e),
                        calculated_by=user
                    )
                    calculations.append(calculation)
            
            # Atualiza status do período se todos os cálculos foram bem-sucedidos
            if all(calc.status != 'erro' for calc in calculations):
                period.status = 'fechado'
                period.closed_at = timezone.now()
                period.closed_by = user
            else:
                period.status = 'aberto'
            
            period.save()
            
            return calculations
        
        except Exception as e:
            period.status = 'aberto'
            period.save()
            raise e
    
    def _calculate_employee_payroll(self, period: PayrollPeriod, 
                                  employee: Employee, user: Optional[User]) -> PayrollCalculation:
        """Calcula a folha para um funcionário específico"""
        # Busca ou cria o cálculo
        calculation, created = PayrollCalculation.objects.get_or_create(
            period=period,
            employee=employee,
            defaults={
                'base_salary': employee.base_salary,
                'status': 'calculando',
                'calculated_by': user
            }
        )
        
        if not created and calculation.is_calculated:
            return calculation
        
        try:
            # Limpa cálculos anteriores
            calculation.items.all().delete()
            self.calculator.calculation_log = []
            
            # Obtém dados de ponto (simulado - deve integrar com módulo de ponto)
            worked_hours, overtime_hours = self._get_employee_hours(employee, period)
            
            # Cálculos base
            base_amount = self.calculator.calculate_base_salary(employee, worked_hours)
            overtime_amount = self.calculator.calculate_overtime(employee, overtime_hours)
            
            # Atualiza dados básicos
            calculation.worked_hours = worked_hours
            calculation.overtime_hours = overtime_hours
            calculation.base_salary = employee.base_salary
            
            # Processa componentes salariais
            total_earnings = base_amount + overtime_amount
            total_deductions = Decimal('0.00')
            
            # Adiciona componentes automáticos
            self._add_automatic_components(calculation, base_amount, overtime_amount)
            
            # Processa componentes configurados
            components = SalaryComponent.objects.filter(is_active=True).order_by('order')
            
            for component in components:
                if component.is_mandatory or self._should_apply_component(component, employee):
                    reference_value = self._get_reference_value(component, calculation)
                    value, formula = self.calculator.calculate_component_value(
                        component, reference_value
                    )
                    
                    # Cria item do cálculo
                    PayrollCalculationItem.objects.create(
                        calculation=calculation,
                        component=component,
                        reference_value=reference_value,
                        calculated_value=value,
                        calculation_formula=formula
                    )
                    
                    if component.type == 'provento':
                        total_earnings += value
                    else:
                        total_deductions += value
            
            # Cálculos de impostos
            gross_amount = total_earnings
            inss_amount = self.calculator.calculate_inss(gross_amount)
            irrf_amount = self.calculator.calculate_irrf(gross_amount, inss_amount)
            fgts_amount = self.calculator.calculate_fgts(gross_amount)
            
            # Adiciona descontos obrigatórios
            total_deductions += inss_amount + irrf_amount
            
            # Calcula valor líquido
            net_amount = gross_amount - total_deductions
            
            # Atualiza cálculo
            calculation.gross_amount = gross_amount
            calculation.total_earnings = total_earnings
            calculation.total_deductions = total_deductions
            calculation.net_amount = net_amount
            calculation.inss_amount = inss_amount
            calculation.irrf_amount = irrf_amount
            calculation.fgts_amount = fgts_amount
            calculation.status = 'calculado'
            calculation.calculated_at = timezone.now()
            calculation.calculation_details = {
                'log': self.calculator.calculation_log,
                'calculated_at': timezone.now().isoformat()
            }
            calculation.save()
            
            return calculation
        
        except Exception as e:
            calculation.status = 'erro'
            calculation.error_message = str(e)
            calculation.save()
            raise e
    
    def _get_employee_hours(self, employee: Employee, period: PayrollPeriod) -> Tuple[Decimal, Decimal]:
        """Obtém horas trabalhadas e extras do funcionário no período"""
        # TODO: Integrar com módulo de controle de ponto
        # Por enquanto, retorna valores padrão
        return Decimal('220.00'), Decimal('0.00')
    
    def _add_automatic_components(self, calculation: PayrollCalculation, 
                                base_amount: Decimal, overtime_amount: Decimal):
        """Adiciona componentes automáticos (salário base e horas extras)"""
        # Componente de salário base
        if base_amount > 0:
            base_component, _ = SalaryComponent.objects.get_or_create(
                code='SAL_BASE',
                defaults={
                    'name': 'Salário Base',
                    'type': 'provento',
                    'calculation_type': 'fixo',
                    'is_mandatory': True,
                    'order': 1
                }
            )
            
            PayrollCalculationItem.objects.create(
                calculation=calculation,
                component=base_component,
                reference_value=base_amount,
                calculated_value=base_amount,
                calculation_formula='Salário base proporcional'
            )
        
        # Componente de horas extras
        if overtime_amount > 0:
            overtime_component, _ = SalaryComponent.objects.get_or_create(
                code='HORA_EXTRA',
                defaults={
                    'name': 'Horas Extras',
                    'type': 'provento',
                    'calculation_type': 'fixo',
                    'is_mandatory': False,
                    'order': 2
                }
            )
            
            PayrollCalculationItem.objects.create(
                calculation=calculation,
                component=overtime_component,
                reference_value=overtime_amount,
                calculated_value=overtime_amount,
                calculation_formula='Horas extras 50%'
            )
    
    def _should_apply_component(self, component: SalaryComponent, employee: Employee) -> bool:
        """Verifica se um componente deve ser aplicado ao funcionário"""
        # TODO: Implementar lógica de regras de negócio
        # Por exemplo, vale transporte apenas para quem ganha até X
        return True
    
    def _get_reference_value(self, component: SalaryComponent, 
                           calculation: PayrollCalculation) -> Decimal:
        """Obtém valor de referência para cálculo do componente"""
        if component.calculation_type == 'percentual':
            return calculation.base_salary
        return component.default_value
    
    def generate_payslip(self, calculation: PayrollCalculation, 
                        user: Optional[User] = None) -> Payslip:
        """Gera contracheque para um cálculo"""
        if not calculation.is_calculated:
            raise ValidationError("Cálculo deve estar finalizado para gerar contracheque")
        
        # Verifica se já existe contracheque
        if hasattr(calculation, 'payslip'):
            return calculation.payslip
        
        payslip = Payslip.objects.create(
            calculation=calculation,
            generated_by=user or calculation.calculated_by
        )
        
        # Gera PDF do contracheque
        try:
            from .pdf_generator import PayslipPDFGenerator
            generator = PayslipPDFGenerator()
            pdf_content = generator.generate_payslip_pdf(calculation)
            
            # Salva o PDF no campo do modelo
            from django.core.files.base import ContentFile
            pdf_file = ContentFile(pdf_content)
            payslip.pdf_file.save(
                f"contracheque_{calculation.employee.employee_code}_{calculation.period.reference_year}_{calculation.period.reference_month:02d}.pdf",
                pdf_file,
                save=True
            )
        except ImportError:
            # ReportLab não está instalado
            pass
        
        return payslip
    
    def export_to_esocial(self, period: PayrollPeriod, format_type: str = 'json',
                         use_retry: bool = True, user: Optional[User] = None) -> bytes:
        """Exporta dados da folha para formato eSocial"""
        if not period.is_closed:
            raise ValidationError("Período deve estar fechado para exportação eSocial")
        
        try:
            from .esocial_service import ESocialExportService
            
            service = ESocialExportService()
            esocial_data = service.export_payroll_to_esocial(period)
            
            if format_type.lower() == 'xml':
                content = service.export_to_xml(esocial_data)
            else:
                content = service.export_to_json(esocial_data)
            
            return content.encode('utf-8')
            
        except Exception as e:
            if use_retry:
                # Cria tarefa para retry
                from .retry_service import RetryService
                retry_service = RetryService()
                
                task = retry_service.create_task(
                    task_name=f"Exportação eSocial - {period.name}",
                    task_type='esocial_export',
                    parameters={
                        'period_id': str(period.id),
                        'format': format_type
                    },
                    user=user
                )
                
                logger.warning(f"Erro na exportação eSocial, tarefa de retry criada: {task.id}")
            
            raise e
    
    def generate_accounting_report(self, period: PayrollPeriod, format_type: str = 'json',
                                 use_retry: bool = True, user: Optional[User] = None) -> bytes:
        """Gera relatório contábil da folha"""
        if not period.is_closed:
            raise ValidationError("Período deve estar fechado para gerar relatório contábil")
        
        try:
            from .accounting_service import AccountingReportService
            
            service = AccountingReportService()
            return service.generate_accounting_report(period, format_type)
            
        except Exception as e:
            if use_retry:
                # Cria tarefa para retry
                from .retry_service import RetryService
                retry_service = RetryService()
                
                task = retry_service.create_task(
                    task_name=f"Relatório Contábil - {period.name}",
                    task_type='accounting_report',
                    parameters={
                        'period_id': str(period.id),
                        'format': format_type
                    },
                    user=user
                )
                
                logger.warning(f"Erro na geração do relatório, tarefa de retry criada: {task.id}")
            
            raise e