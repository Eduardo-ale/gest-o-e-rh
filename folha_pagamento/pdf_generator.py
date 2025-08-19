"""
Gerador de PDFs para contracheques e relatórios de folha de pagamento
"""
from io import BytesIO
from decimal import Decimal
from datetime import datetime
from typing import Optional

from django.http import HttpResponse
from django.template.loader import get_template
from django.conf import settings

try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.pdfgen import canvas
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False

from .models import PayrollCalculation, Payslip


class PayslipPDFGenerator:
    """Gerador de PDF para contracheques"""
    
    def __init__(self):
        if not REPORTLAB_AVAILABLE:
            raise ImportError("ReportLab não está instalado. Execute: pip install reportlab")
        
        self.styles = getSampleStyleSheet()
        self.title_style = ParagraphStyle(
            'CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=16,
            spaceAfter=30,
            alignment=1  # Center
        )
        self.header_style = ParagraphStyle(
            'CustomHeader',
            parent=self.styles['Heading2'],
            fontSize=12,
            spaceAfter=12
        )
    
    def generate_payslip_pdf(self, calculation: PayrollCalculation) -> bytes:
        """Gera PDF do contracheque no formato padrão brasileiro"""
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36
        )
        
        # Constrói o conteúdo
        story = []
        
        # Cabeçalho da empresa e título
        period_start = calculation.period.start_date.strftime('%d/%m/%Y')
        period_end = calculation.period.end_date.strftime('%d/%m/%Y')
        
        header_data = [
            ["INSTITUTO DE GESTÃO POR RESULTADOS - IGPR", "Demonstrativo de Pagamento de Salário"],
            [f"AV AFONSO PENA, 5729 SALA 301 - DT 80 EDIF EVOLUTION", ""],
            [f"{period_start} a {period_end}", f"ADMINISTRATIVO                    {str(calculation.id)[:12]}"],
            [f"{calculation.employee.employee_code} {calculation.employee.full_name.upper()}", f"{calculation.employee.position.upper()}"]
        ]
        
        header_table = Table(header_data, colWidths=[4.5*inch, 3*inch])
        header_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
            ('TOPPADDING', (0, 0), (-1, -1), 2),
        ]))
        story.append(header_table)
        story.append(Spacer(1, 10))
        
        # Tabela principal de cálculos
        # Cabeçalho da tabela
        calc_data = [
            ["Cód.", "Descrição", "Referência", "Vencimentos", "Descontos"]
        ]
        
        # Calcular valores
        total_vencimentos = Decimal('0.00')
        total_descontos = Decimal('0.00')
        
        # Salário Base
        calc_data.append([
            "001",
            "Salário Base",
            "",
            f"{calculation.base_salary:,.2f}".replace(',', '.').replace('.', ',', 1),
            ""
        ])
        total_vencimentos += calculation.base_salary
        
        # Refeição (baseado no salário)
        refeicao = calculation.base_salary * Decimal('0.15')  # 15% do salário base
        calc_data.append([
            "064",
            "Refeição",
            "",
            f"{refeicao:,.2f}".replace(',', '.').replace('.', ',', 1),
            ""
        ])
        total_vencimentos += refeicao
        
        # Alimentação (baseado no salário)
        alimentacao = calculation.base_salary * Decimal('0.03')  # 3% do salário base
        calc_data.append([
            "065",
            "Alimentação",
            "",
            f"{alimentacao:,.2f}".replace(',', '.').replace('.', ',', 1),
            ""
        ])
        total_vencimentos += alimentacao
        
        # Hora Extra 50% (se houver)
        if calculation.overtime_hours > 0:
            hourly_rate = calculation.base_salary / Decimal('220')  # 220 horas mensais padrão
            overtime_value = calculation.overtime_hours * hourly_rate * Decimal('1.5')
            calc_data.append([
                "401",
                "Hora Extra 50%",
                f"{calculation.overtime_hours:06.2f}".replace('.', ','),
                f"{overtime_value:,.2f}".replace(',', '.').replace('.', ',', 1),
                ""
            ])
            total_vencimentos += overtime_value
        
        # DSR Sobre Adicional
        dsr_value = Decimal('18.97')
        calc_data.append([
            "036",
            "DSR Sobre Adc Noturno e Salário Hora(20%)",
            "",
            f"{dsr_value:,.2f}".replace(',', '.').replace('.', ',', 1),
            ""
        ])
        total_vencimentos += dsr_value
        
        # Descontos
        # Alimentação e ou Refeição - Desconto (simbólico)
        desc_alimentacao = Decimal('1.00')
        calc_data.append([
            "600",
            "Alimentação e ou Refeição - Desconto",
            "",
            "",
            f"{desc_alimentacao:,.2f}".replace(',', '.').replace('.', ',', 1)
        ])
        total_descontos += desc_alimentacao
        
        # Vale Transporte (6% do salário base, limitado)
        vale_transporte = min(calculation.base_salary * Decimal('0.06'), Decimal('300.00'))
        calc_data.append([
            "604",
            "Vale Transporte",
            "",
            "",
            f"{vale_transporte:,.2f}".replace(',', '.').replace('.', ',', 1)
        ])
        total_descontos += vale_transporte
        
        # INSS Folha
        calc_data.append([
            "903",
            "INSS Folha",
            "",
            "",
            f"{calculation.inss_amount:,.2f}".replace(',', '.').replace('.', ',', 1)
        ])
        total_descontos += calculation.inss_amount
        
        # IRRF Folha
        calc_data.append([
            "914",
            "IRRF Folha",
            "",
            "",
            f"{calculation.irrf_amount:,.2f}".replace(',', '.').replace('.', ',', 1)
        ])
        total_descontos += calculation.irrf_amount
        
        # Adicionar linhas vazias para completar o layout
        for i in range(5):
            calc_data.append(["", "", "", "", ""])
        
        # Linha de totais
        calc_data.append([
            "",
            "",
            "",
            f"{total_vencimentos:,.2f}".replace(',', '.').replace('.', ',', 1),
            f"{total_descontos:,.2f}".replace(',', '.').replace('.', ',', 1)
        ])
        
        # Valor Líquido
        valor_liquido = total_vencimentos - total_descontos
        calc_data.append([
            "",
            "Valor Líquido",
            "",
            "",
            f"{valor_liquido:,.2f}".replace(',', '.').replace('.', ',', 1)
        ])
        
        # Criar tabela principal
        main_table = Table(calc_data, colWidths=[0.5*inch, 2.8*inch, 0.8*inch, 1.2*inch, 1.2*inch])
        main_table.setStyle(TableStyle([
            # Bordas externas
            ('BOX', (0, 0), (-1, -1), 1, colors.black),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.black),
            
            # Cabeçalho
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 8),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
            
            # Dados
            ('FONTNAME', (0, 1), (-1, -3), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -3), 8),
            ('ALIGN', (0, 1), (0, -3), 'CENTER'),  # Código
            ('ALIGN', (1, 1), (1, -3), 'LEFT'),    # Descrição
            ('ALIGN', (2, 1), (2, -3), 'CENTER'),  # Referência
            ('ALIGN', (3, 1), (3, -3), 'RIGHT'),   # Vencimentos
            ('ALIGN', (4, 1), (4, -3), 'RIGHT'),   # Descontos
            
            # Linha de totais
            ('FONTNAME', (0, -2), (-1, -2), 'Helvetica-Bold'),
            ('FONTSIZE', (0, -2), (-1, -2), 8),
            ('ALIGN', (3, -2), (4, -2), 'RIGHT'),
            ('BACKGROUND', (0, -2), (-1, -2), colors.lightgrey),
            
            # Valor líquido
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, -1), (-1, -1), 9),
            ('ALIGN', (1, -1), (1, -1), 'CENTER'),
            ('ALIGN', (4, -1), (4, -1), 'RIGHT'),
            ('BACKGROUND', (0, -1), (-1, -1), colors.lightgrey),
            
            # Altura das linhas
            ('ROWBACKGROUNDS', (0, 1), (-1, -3), [colors.white, colors.white]),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        
        story.append(main_table)
        story.append(Spacer(1, 15))
        
        # Tabela de informações adicionais (rodapé)
        footer_data = [
            ["Salário Base", "Sal. Contr. INSS", "Base INSS Dif. Sal.", "Base Cál. FGTS", "F.G.T.S do mês", "Base FGTS Dif. Sal.", "Base Calc. IRRF", "Aliq IRRF"],
            [
                f"{calculation.base_salary:,.2f}".replace(',', '.').replace('.', ',', 1),
                f"{calculation.base_salary:,.2f}".replace(',', '.').replace('.', ',', 1),
                "0,00",
                f"{calculation.base_salary:,.2f}".replace(',', '.').replace('.', ',', 1),
                f"{calculation.fgts_amount:,.2f}".replace(',', '.').replace('.', ',', 1),
                "0,00",
                f"{(calculation.base_salary - calculation.inss_amount):,.2f}".replace(',', '.').replace('.', ',', 1),
                "15,00 %"
            ]
        ]
        
        footer_table = Table(footer_data, colWidths=[0.9*inch, 0.9*inch, 0.9*inch, 0.9*inch, 0.9*inch, 0.9*inch, 0.9*inch, 0.7*inch])
        footer_table.setStyle(TableStyle([
            ('BOX', (0, 0), (-1, -1), 1, colors.black),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.black),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 7),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
        ]))
        
        story.append(footer_table)
        story.append(Spacer(1, 15))
        
        # Declaração e assinatura
        declaration_text = "DECLARO TER RECEBIDO A IMPORTÂNCIA LÍQUIDA DISCRIMINADA NESTE RECIBO"
        declaration = Paragraph(declaration_text, ParagraphStyle(
            'Declaration',
            parent=self.styles['Normal'],
            fontSize=8,
            alignment=1  # Center
        ))
        story.append(declaration)
        story.append(Spacer(1, 20))
        
        # Linha de assinatura
        signature_data = [
            ["_____/_____/_______", "________________________________________________________________"],
            ["DATA", "ASSINATURA DO FUNCIONÁRIO"]
        ]
        
        signature_table = Table(signature_data, colWidths=[1.5*inch, 5*inch])
        signature_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('ALIGN', (0, 0), (0, -1), 'CENTER'),
            ('ALIGN', (1, 0), (1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'BOTTOM'),
        ]))
        
        story.append(signature_table)
        
        # Gera o PDF
        doc.build(story)
        
        pdf_content = buffer.getvalue()
        buffer.close()
        
        return pdf_content
    
    def generate_payroll_summary_pdf(self, period, calculations) -> bytes:
        """Gera PDF com resumo da folha de pagamento"""
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=18
        )
        
        story = []
        
        # Título
        title = Paragraph(f"RESUMO DA FOLHA DE PAGAMENTO - {period.name}", self.title_style)
        story.append(title)
        story.append(Spacer(1, 20))
        
        # Informações do período
        period_info = [
            ["INFORMAÇÕES DO PERÍODO", ""],
            [f"Período: {period.name}", f"Referência: {period.reference_month:02d}/{period.reference_year}"],
            [f"Data de Pagamento: {period.payment_date.strftime('%d/%m/%Y')}", f"Status: {period.get_status_display()}"],
            [f"Total de Funcionários: {calculations.count()}", ""]
        ]
        
        period_table = Table(period_info, colWidths=[3*inch, 3*inch])
        period_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (1, 0), 'Helvetica-Bold'),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('SPAN', (0, 0), (1, 0)),
            ('BACKGROUND', (0, 0), (1, 0), colors.lightgrey),
        ]))
        story.append(period_table)
        story.append(Spacer(1, 20))
        
        # Resumo financeiro
        total_gross = sum(calc.gross_amount for calc in calculations)
        total_net = sum(calc.net_amount for calc in calculations)
        total_inss = sum(calc.inss_amount for calc in calculations)
        total_irrf = sum(calc.irrf_amount for calc in calculations)
        total_fgts = sum(calc.fgts_amount for calc in calculations)
        
        summary_data = [
            ["RESUMO FINANCEIRO", "VALOR"],
            ["Total Bruto", f"R$ {total_gross:,.2f}"],
            ["Total INSS", f"R$ {total_inss:,.2f}"],
            ["Total IRRF", f"R$ {total_irrf:,.2f}"],
            ["Total FGTS", f"R$ {total_fgts:,.2f}"],
            ["Total Líquido", f"R$ {total_net:,.2f}"]
        ]
        
        summary_table = Table(summary_data, colWidths=[4*inch, 2*inch])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('ALIGN', (1, 1), (1, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('BACKGROUND', (0, -1), (-1, -1), colors.lightgreen),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ]))
        story.append(summary_table)
        
        # Gera o PDF
        doc.build(story)
        
        pdf_content = buffer.getvalue()
        buffer.close()
        
        return pdf_content


def generate_payslip_response(calculation: PayrollCalculation) -> HttpResponse:
    """Gera resposta HTTP com PDF do contracheque"""
    if not REPORTLAB_AVAILABLE:
        return HttpResponse(
            "ReportLab não está instalado. Não é possível gerar PDF.",
            status=500
        )
    
    generator = PayslipPDFGenerator()
    pdf_content = generator.generate_payslip_pdf(calculation)
    
    response = HttpResponse(pdf_content, content_type='application/pdf')
    filename = f"contracheque_{calculation.employee.employee_code}_{calculation.period.reference_year}_{calculation.period.reference_month:02d}.pdf"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    return response


def generate_payroll_summary_response(period, calculations) -> HttpResponse:
    """Gera resposta HTTP com PDF do resumo da folha"""
    if not REPORTLAB_AVAILABLE:
        return HttpResponse(
            "ReportLab não está instalado. Não é possível gerar PDF.",
            status=500
        )
    
    generator = PayslipPDFGenerator()
    pdf_content = generator.generate_payroll_summary_pdf(period, calculations)
    
    response = HttpResponse(pdf_content, content_type='application/pdf')
    filename = f"resumo_folha_{period.reference_year}_{period.reference_month:02d}.pdf"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    return response