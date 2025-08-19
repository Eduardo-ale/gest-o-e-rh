"""
Gerador de documentos PDF para férias
"""
from io import BytesIO
from decimal import Decimal
from datetime import datetime, date
from typing import Optional, List

from django.http import HttpResponse
from django.template.loader import get_template
from django.conf import settings
from django.utils import timezone

try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch, cm
    from reportlab.pdfgen import canvas
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False

from .models import VacationRequest, VacationApproval


class VacationDocumentGenerator:
    """Gerador de documentos PDF para férias"""
    
    def __init__(self):
        if not REPORTLAB_AVAILABLE:
            raise ImportError("ReportLab não está instalado. Execute: pip install reportlab")
        
        self.styles = getSampleStyleSheet()
        
        # Estilos customizados
        self.title_style = ParagraphStyle(
            'VacationTitle',
            parent=self.styles['Heading1'],
            fontSize=18,
            spaceAfter=20,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        )
        
        self.subtitle_style = ParagraphStyle(
            'VacationSubtitle',
            parent=self.styles['Heading2'],
            fontSize=14,
            spaceAfter=15,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        )
        
        self.header_style = ParagraphStyle(
            'VacationHeader',
            parent=self.styles['Heading3'],
            fontSize=12,
            spaceAfter=10,
            fontName='Helvetica-Bold'
        )
        
        self.normal_style = ParagraphStyle(
            'VacationNormal',
            parent=self.styles['Normal'],
            fontSize=11,
            spaceAfter=8,
            alignment=TA_JUSTIFY
        )
        
        self.signature_style = ParagraphStyle(
            'VacationSignature',
            parent=self.styles['Normal'],
            fontSize=10,
            spaceAfter=30,
            alignment=TA_CENTER
        )

    def generate_vacation_notice(self, approval: VacationApproval) -> bytes:
        """Gera aviso de férias em PDF"""
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=2*cm,
            leftMargin=2*cm,
            topMargin=2*cm,
            bottomMargin=2*cm
        )
        
        story = []
        vacation_request = approval.vacation_request
        employee = vacation_request.employee
        
        # Cabeçalho da empresa
        story.extend(self._add_company_header())
        
        # Título
        title = Paragraph("AVISO DE FÉRIAS", self.title_style)
        story.append(title)
        story.append(Spacer(1, 20))
        
        # Informações do funcionário
        employee_info = f"""
        <b>DADOS DO FUNCIONÁRIO</b><br/>
        Nome: {employee.full_name}<br/>
        Código: {employee.employee_code}<br/>
        CPF: {employee.cpf}<br/>
        PIS: {employee.pis}<br/>
        Cargo: {employee.position}<br/>
        Departamento: {employee.department}<br/>
        Data de Admissão: {employee.hire_date.strftime('%d/%m/%Y')}<br/>
        """
        
        story.append(Paragraph(employee_info, self.normal_style))
        story.append(Spacer(1, 15))
        
        # Informações das férias
        vacation_info = f"""
        <b>DADOS DAS FÉRIAS</b><br/>
        Período Aquisitivo: {vacation_request.vacation_period.reference_date.year}/{vacation_request.vacation_period.reference_date.year + 1}<br/>
        Data de Início: {approval.approved_start_date.strftime('%d/%m/%Y')}<br/>
        Data de Término: {approval.approved_end_date.strftime('%d/%m/%Y')}<br/>
        Quantidade de Dias: {approval.approved_days} dias<br/>
        Tipo: {vacation_request.get_request_type_display()}<br/>
        """
        
        if vacation_request.advance_payment:
            vacation_info += f"Adiantamento 13º Salário: R$ {vacation_request.advance_amount:,.2f}<br/>"
        
        story.append(Paragraph(vacation_info, self.normal_style))
        story.append(Spacer(1, 15))
        
        # Cálculos financeiros
        financial_data = [
            ["DISCRIMINAÇÃO", "VALOR"],
            ["Salário Base", f"R$ {employee.base_salary:,.2f}"],
            ["Valor das Férias", f"R$ {approval.vacation_pay:,.2f}"],
            ["1/3 Constitucional", f"R$ {approval.one_third_bonus:,.2f}"],
        ]
        
        if vacation_request.advance_payment:
            financial_data.append(["Adiantamento 13º", f"R$ {vacation_request.advance_amount:,.2f}"])
        
        financial_data.append(["TOTAL A RECEBER", f"R$ {approval.total_amount + vacation_request.advance_amount:,.2f}"])
        
        financial_table = Table(financial_data, colWidths=[4*cm, 3*cm])
        financial_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTNAME', (0, 1), (-1, -2), 'Helvetica'),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('BACKGROUND', (0, -1), (-1, -1), colors.lightgreen),
        ]))
        
        story.append(financial_table)
        story.append(Spacer(1, 20))
        
        # Observações legais
        legal_text = """
        <b>OBSERVAÇÕES IMPORTANTES:</b><br/>
        • O funcionário deverá retornar ao trabalho no primeiro dia útil após o término das férias.<br/>
        • O pagamento das férias será efetuado até 2 (dois) dias antes do início do período de gozo.<br/>
        • Este aviso deve ser entregue ao funcionário com antecedência mínima de 30 (trinta) dias.<br/>
        • Conforme Art. 135 da CLT, as férias serão concedidas por ato do empregador.<br/>
        """
        
        story.append(Paragraph(legal_text, self.normal_style))
        story.append(Spacer(1, 30))
        
        # Assinaturas
        story.extend(self._add_signatures(approval))
        
        # Rodapé
        story.extend(self._add_footer())
        
        doc.build(story)
        pdf_content = buffer.getvalue()
        buffer.close()
        
        return pdf_content

    def generate_vacation_receipt(self, approval: VacationApproval) -> bytes:
        """Gera recibo de férias em PDF"""
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=2*cm,
            leftMargin=2*cm,
            topMargin=2*cm,
            bottomMargin=2*cm
        )
        
        story = []
        vacation_request = approval.vacation_request
        employee = vacation_request.employee
        
        # Cabeçalho da empresa
        story.extend(self._add_company_header())
        
        # Título
        title = Paragraph("RECIBO DE FÉRIAS", self.title_style)
        story.append(title)
        story.append(Spacer(1, 20))
        
        # Texto do recibo
        receipt_text = f"""
        Eu, <b>{employee.full_name}</b>, portador(a) do CPF nº <b>{employee.cpf}</b>, 
        funcionário(a) desta empresa, ocupante do cargo de <b>{employee.position}</b>, 
        declaro ter recebido o aviso de férias referente ao período aquisitivo 
        <b>{vacation_request.vacation_period.reference_date.year}/{vacation_request.vacation_period.reference_date.year + 1}</b>, 
        para gozo de <b>{approval.approved_days} ({self._number_to_words(approval.approved_days)}) dias</b> 
        de férias, no período de <b>{approval.approved_start_date.strftime('%d/%m/%Y')}</b> 
        a <b>{approval.approved_end_date.strftime('%d/%m/%Y')}</b>.
        """
        
        story.append(Paragraph(receipt_text, self.normal_style))
        story.append(Spacer(1, 20))
        
        # Valores recebidos
        values_text = f"""
        <b>VALORES A RECEBER:</b><br/>
        • Valor das férias: R$ {approval.vacation_pay:,.2f}<br/>
        • 1/3 Constitucional: R$ {approval.one_third_bonus:,.2f}<br/>
        """
        
        if vacation_request.advance_payment:
            values_text += f"• Adiantamento 13º Salário: R$ {vacation_request.advance_amount:,.2f}<br/>"
        
        total_amount = approval.total_amount + vacation_request.advance_amount
        values_text += f"<b>• TOTAL: R$ {total_amount:,.2f}</b>"
        
        story.append(Paragraph(values_text, self.normal_style))
        story.append(Spacer(1, 30))
        
        # Declaração de ciência
        awareness_text = """
        Declaro estar ciente de que devo retornar ao trabalho no primeiro dia útil 
        após o término das férias, sob pena de ser considerado em abandono de emprego.
        """
        
        story.append(Paragraph(awareness_text, self.normal_style))
        story.append(Spacer(1, 40))
        
        # Data e local
        location_date = f"""
        _________________, {datetime.now().strftime('%d de %B de %Y')}.
        """
        
        story.append(Paragraph(location_date, self.normal_style))
        story.append(Spacer(1, 40))
        
        # Assinatura do funcionário
        signature_text = f"""
        _________________________________________________<br/>
        <b>{employee.full_name}</b><br/>
        CPF: {employee.cpf}
        """
        
        story.append(Paragraph(signature_text, self.signature_style))
        story.append(Spacer(1, 20))
        
        # Testemunhas
        witnesses_text = """
        <b>TESTEMUNHAS:</b><br/><br/>
        1ª Testemunha: _________________________________<br/>
        Nome: _________________________________________<br/>
        CPF: __________________________________________<br/><br/>
        
        2ª Testemunha: _________________________________<br/>
        Nome: _________________________________________<br/>
        CPF: __________________________________________
        """
        
        story.append(Paragraph(witnesses_text, self.normal_style))
        
        # Rodapé
        story.extend(self._add_footer())
        
        doc.build(story)
        pdf_content = buffer.getvalue()
        buffer.close()
        
        return pdf_content

    def generate_vacation_communication(self, approval: VacationApproval) -> bytes:
        """Gera comunicação oficial de férias em PDF"""
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=2*cm,
            leftMargin=2*cm,
            topMargin=2*cm,
            bottomMargin=2*cm
        )
        
        story = []
        vacation_request = approval.vacation_request
        employee = vacation_request.employee
        
        # Cabeçalho da empresa
        story.extend(self._add_company_header())
        
        # Título
        title = Paragraph("COMUNICAÇÃO DE FÉRIAS", self.title_style)
        story.append(title)
        story.append(Spacer(1, 20))
        
        # Destinatário (pode ser personalizado)
        recipient_text = """
        <b>AO DEPARTAMENTO DE RECURSOS HUMANOS</b><br/>
        <b>AO DEPARTAMENTO FINANCEIRO</b><br/>
        <b>À GERÊNCIA IMEDIATA</b>
        """
        
        story.append(Paragraph(recipient_text, self.normal_style))
        story.append(Spacer(1, 20))
        
        # Corpo da comunicação
        communication_text = f"""
        Comunicamos que o(a) funcionário(a) <b>{employee.full_name}</b>, 
        código <b>{employee.employee_code}</b>, do departamento <b>{employee.department}</b>, 
        cargo <b>{employee.position}</b>, entrará em gozo de férias conforme detalhado abaixo:
        """
        
        story.append(Paragraph(communication_text, self.normal_style))
        story.append(Spacer(1, 15))
        
        # Detalhes das férias em tabela
        details_data = [
            ["ITEM", "INFORMAÇÃO"],
            ["Período Aquisitivo", f"{vacation_request.vacation_period.reference_date.year}/{vacation_request.vacation_period.reference_date.year + 1}"],
            ["Data de Início", approval.approved_start_date.strftime('%d/%m/%Y')],
            ["Data de Término", approval.approved_end_date.strftime('%d/%m/%Y')],
            ["Quantidade de Dias", f"{approval.approved_days} dias"],
            ["Tipo de Férias", vacation_request.get_request_type_display()],
            ["Data de Retorno", self._calculate_return_date(approval.approved_end_date).strftime('%d/%m/%Y')],
            ["Valor das Férias", f"R$ {approval.vacation_pay:,.2f}"],
            ["1/3 Constitucional", f"R$ {approval.one_third_bonus:,.2f}"],
            ["Total a Pagar", f"R$ {approval.total_amount:,.2f}"],
        ]
        
        if vacation_request.advance_payment:
            details_data.append(["Adiantamento 13º", f"R$ {vacation_request.advance_amount:,.2f}"])
        
        details_table = Table(details_data, colWidths=[4*cm, 6*cm])
        details_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey]),
        ]))
        
        story.append(details_table)
        story.append(Spacer(1, 20))
        
        # Instruções para os departamentos
        instructions_text = """
        <b>INSTRUÇÕES:</b><br/>
        • <b>RH:</b> Providenciar o pagamento das férias até 2 dias antes do início do gozo.<br/>
        • <b>Financeiro:</b> Efetuar o pagamento conforme valores discriminados acima.<br/>
        • <b>Gerência:</b> Organizar a cobertura das atividades durante a ausência do funcionário.<br/>
        • <b>Ponto:</b> Registrar o período de férias no sistema de controle de ponto.<br/>
        """
        
        story.append(Paragraph(instructions_text, self.normal_style))
        story.append(Spacer(1, 20))
        
        # Observações
        if approval.comments:
            observations_text = f"""
            <b>OBSERVAÇÕES:</b><br/>
            {approval.comments}
            """
            story.append(Paragraph(observations_text, self.normal_style))
            story.append(Spacer(1, 20))
        
        # Data da comunicação
        communication_date = f"""
        Data da comunicação: {approval.approved_at.strftime('%d/%m/%Y às %H:%M')}
        """
        
        story.append(Paragraph(communication_date, self.normal_style))
        story.append(Spacer(1, 30))
        
        # Assinatura do responsável
        responsible_signature = f"""
        _________________________________________________<br/>
        <b>{approval.approved_by.get_full_name()}</b><br/>
        Recursos Humanos
        """
        
        story.append(Paragraph(responsible_signature, self.signature_style))
        
        # Rodapé
        story.extend(self._add_footer())
        
        doc.build(story)
        pdf_content = buffer.getvalue()
        buffer.close()
        
        return pdf_content

    def generate_vacation_bundle(self, approval: VacationApproval) -> bytes:
        """Gera um PDF com todos os documentos de férias"""
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=2*cm,
            leftMargin=2*cm,
            topMargin=2*cm,
            bottomMargin=2*cm
        )
        
        story = []
        
        # Página de capa
        story.extend(self._add_cover_page(approval))
        story.append(PageBreak())
        
        # Aviso de férias
        story.extend(self._get_vacation_notice_content(approval))
        story.append(PageBreak())
        
        # Recibo de férias
        story.extend(self._get_vacation_receipt_content(approval))
        story.append(PageBreak())
        
        # Comunicação oficial
        story.extend(self._get_vacation_communication_content(approval))
        
        doc.build(story)
        pdf_content = buffer.getvalue()
        buffer.close()
        
        return pdf_content

    def _add_company_header(self) -> List:
        """Adiciona cabeçalho da empresa"""
        header_data = [
            ["EMPRESA EXEMPLO LTDA", ""],
            ["CNPJ: 12.345.678/0001-90", ""],
            ["Endereço: Rua Exemplo, 123 - Centro", ""],
            ["Cidade: São Paulo - SP - CEP: 01234-567", ""],
            ["Telefone: (11) 1234-5678", "E-mail: rh@empresa.com.br"]
        ]
        
        header_table = Table(header_data, colWidths=[8*cm, 8*cm])
        header_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ]))
        
        return [header_table, Spacer(1, 20)]

    def _add_signatures(self, approval: VacationApproval) -> List:
        """Adiciona área de assinaturas"""
        signatures = []
        
        # Data e local
        location_date = f"""
        _________________, {approval.approved_at.strftime('%d de %B de %Y')}.
        """
        signatures.append(Paragraph(location_date, self.normal_style))
        signatures.append(Spacer(1, 30))
        
        # Assinaturas lado a lado
        signature_data = [
            ["_________________________________", "_________________________________"],
            [f"{approval.approved_by.get_full_name()}", f"{approval.vacation_request.employee.full_name}"],
            ["Recursos Humanos", "Funcionário"]
        ]
        
        signature_table = Table(signature_data, colWidths=[8*cm, 8*cm])
        signature_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('TOPPADDING', (0, 1), (-1, -1), 10),
        ]))
        
        signatures.append(signature_table)
        
        return signatures

    def _add_footer(self) -> List:
        """Adiciona rodapé do documento"""
        footer_text = f"""
        Documento gerado automaticamente pelo Sistema de RH em {timezone.now().strftime('%d/%m/%Y às %H:%M')}.
        """
        
        footer_style = ParagraphStyle(
            'Footer',
            parent=self.styles['Normal'],
            fontSize=8,
            alignment=TA_CENTER,
            textColor=colors.grey
        )
        
        return [Spacer(1, 30), Paragraph(footer_text, footer_style)]

    def _number_to_words(self, number: int) -> str:
        """Converte número para extenso (implementação básica)"""
        numbers = {
            1: 'um', 2: 'dois', 3: 'três', 4: 'quatro', 5: 'cinco',
            6: 'seis', 7: 'sete', 8: 'oito', 9: 'nove', 10: 'dez',
            11: 'onze', 12: 'doze', 13: 'treze', 14: 'quatorze', 15: 'quinze',
            16: 'dezesseis', 17: 'dezessete', 18: 'dezoito', 19: 'dezenove', 20: 'vinte',
            21: 'vinte e um', 22: 'vinte e dois', 23: 'vinte e três', 24: 'vinte e quatro',
            25: 'vinte e cinco', 26: 'vinte e seis', 27: 'vinte e sete', 28: 'vinte e oito',
            29: 'vinte e nove', 30: 'trinta'
        }
        
        return numbers.get(number, str(number))

    def _calculate_return_date(self, end_date: date) -> date:
        """Calcula data de retorno (primeiro dia útil após as férias)"""
        from datetime import timedelta
        
        return_date = end_date + timedelta(days=1)
        
        # Se cair no fim de semana, avança para segunda-feira
        while return_date.weekday() >= 5:  # 5=sábado, 6=domingo
            return_date += timedelta(days=1)
        
        return return_date

    def _add_cover_page(self, approval: VacationApproval) -> List:
        """Adiciona página de capa para o bundle"""
        cover = []
        vacation_request = approval.vacation_request
        employee = vacation_request.employee
        
        cover.extend(self._add_company_header())
        
        # Título da capa
        cover_title = Paragraph("DOCUMENTOS DE FÉRIAS", self.title_style)
        cover.append(cover_title)
        cover.append(Spacer(1, 40))
        
        # Informações principais
        main_info = f"""
        <b>FUNCIONÁRIO:</b> {employee.full_name}<br/>
        <b>CÓDIGO:</b> {employee.employee_code}<br/>
        <b>DEPARTAMENTO:</b> {employee.department}<br/>
        <b>CARGO:</b> {employee.position}<br/><br/>
        
        <b>PERÍODO DE FÉRIAS:</b><br/>
        {approval.approved_start_date.strftime('%d/%m/%Y')} a {approval.approved_end_date.strftime('%d/%m/%Y')}<br/>
        <b>DIAS:</b> {approval.approved_days}<br/>
        <b>PERÍODO AQUISITIVO:</b> {vacation_request.vacation_period.reference_date.year}/{vacation_request.vacation_period.reference_date.year + 1}
        """
        
        cover.append(Paragraph(main_info, self.normal_style))
        cover.append(Spacer(1, 40))
        
        # Índice
        index_text = """
        <b>DOCUMENTOS INCLUSOS:</b><br/>
        1. Aviso de Férias<br/>
        2. Recibo de Férias<br/>
        3. Comunicação Oficial
        """
        
        cover.append(Paragraph(index_text, self.normal_style))
        
        return cover

    def _get_vacation_notice_content(self, approval: VacationApproval) -> List:
        """Retorna conteúdo do aviso de férias para o bundle"""
        # Reutiliza a lógica do generate_vacation_notice, mas retorna lista ao invés de PDF
        # Implementação similar ao método generate_vacation_notice
        pass

    def _get_vacation_receipt_content(self, approval: VacationApproval) -> List:
        """Retorna conteúdo do recibo de férias para o bundle"""
        # Reutiliza a lógica do generate_vacation_receipt, mas retorna lista ao invés de PDF
        pass

    def _get_vacation_communication_content(self, approval: VacationApproval) -> List:
        """Retorna conteúdo da comunicação oficial para o bundle"""
        # Reutiliza a lógica do generate_vacation_communication, mas retorna lista ao invés de PDF
        pass


# Funções de conveniência para gerar respostas HTTP
def generate_vacation_notice_response(approval: VacationApproval, user=None, store_document=True) -> HttpResponse:
    """Gera resposta HTTP com PDF do aviso de férias"""
    if not REPORTLAB_AVAILABLE:
        return HttpResponse(
            "ReportLab não está instalado. Não é possível gerar PDF.",
            status=500
        )
    
    generator = VacationDocumentGenerator()
    pdf_content = generator.generate_vacation_notice(approval)
    
    # Armazenar documento se solicitado
    if store_document and user:
        from .document_storage import document_storage
        document_storage.store_document(approval, 'aviso', pdf_content, user)
    
    response = HttpResponse(pdf_content, content_type='application/pdf')
    filename = f"aviso_ferias_{approval.vacation_request.employee.employee_code}_{approval.approved_start_date.strftime('%Y%m%d')}.pdf"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    return response


def generate_vacation_receipt_response(approval: VacationApproval, user=None, store_document=True) -> HttpResponse:
    """Gera resposta HTTP com PDF do recibo de férias"""
    if not REPORTLAB_AVAILABLE:
        return HttpResponse(
            "ReportLab não está instalado. Não é possível gerar PDF.",
            status=500
        )
    
    generator = VacationDocumentGenerator()
    pdf_content = generator.generate_vacation_receipt(approval)
    
    # Armazenar documento se solicitado
    if store_document and user:
        from .document_storage import document_storage
        document_storage.store_document(approval, 'recibo', pdf_content, user)
    
    response = HttpResponse(pdf_content, content_type='application/pdf')
    filename = f"recibo_ferias_{approval.vacation_request.employee.employee_code}_{approval.approved_start_date.strftime('%Y%m%d')}.pdf"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    return response


def generate_vacation_communication_response(approval: VacationApproval, user=None, store_document=True) -> HttpResponse:
    """Gera resposta HTTP com PDF da comunicação de férias"""
    if not REPORTLAB_AVAILABLE:
        return HttpResponse(
            "ReportLab não está instalado. Não é possível gerar PDF.",
            status=500
        )
    
    generator = VacationDocumentGenerator()
    pdf_content = generator.generate_vacation_communication(approval)
    
    # Armazenar documento se solicitado
    if store_document and user:
        from .document_storage import document_storage
        document_storage.store_document(approval, 'comunicacao', pdf_content, user)
    
    response = HttpResponse(pdf_content, content_type='application/pdf')
    filename = f"comunicacao_ferias_{approval.vacation_request.employee.employee_code}_{approval.approved_start_date.strftime('%Y%m%d')}.pdf"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    return response


def generate_vacation_bundle_response(approval: VacationApproval, user=None, store_document=True) -> HttpResponse:
    """Gera resposta HTTP com PDF completo dos documentos de férias"""
    if not REPORTLAB_AVAILABLE:
        return HttpResponse(
            "ReportLab não está instalado. Não é possível gerar PDF.",
            status=500
        )
    
    generator = VacationDocumentGenerator()
    pdf_content = generator.generate_vacation_bundle(approval)
    
    # Armazenar documento se solicitado
    if store_document and user:
        from .document_storage import document_storage
        document_storage.store_document(approval, 'bundle', pdf_content, user)
    
    response = HttpResponse(pdf_content, content_type='application/pdf')
    filename = f"documentos_ferias_{approval.vacation_request.employee.employee_code}_{approval.approved_start_date.strftime('%Y%m%d')}.pdf"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    return response