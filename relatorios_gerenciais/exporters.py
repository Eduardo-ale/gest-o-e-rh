from io import BytesIO
from datetime import date
from typing import List, Optional, Tuple
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.chart import LineChart, Reference
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.units import inch
from django.utils import timezone

from .services import CalculadoraIndicadores, GeradorRelatorios


class ExportadorRelatorios:
    """Serviço para exportação de relatórios em diferentes formatos"""
    
    def __init__(self):
        self.calculadora = CalculadoraIndicadores()
        self.gerador = GeradorRelatorios()
    
    def exportar_excel(self, data_inicio: date, data_fim: date, 
                      indicadores: List[str], departamento: str = None) -> Tuple[bytes, str]:
        """
        Exporta relatório para Excel com gráficos e formatação
        """
        # Criar workbook
        wb = openpyxl.Workbook()
        
        # Remover planilha padrão
        wb.remove(wb.active)
        
        # Criar planilha de resumo
        ws_resumo = wb.create_sheet("Resumo Executivo")
        self._criar_planilha_resumo(ws_resumo, data_inicio, data_fim, indicadores, departamento)
        
        # Criar planilhas específicas para cada indicador
        for indicador in indicadores:
            ws = wb.create_sheet(indicador.title())
            self._criar_planilha_indicador(ws, indicador, data_inicio, data_fim, departamento)
        
        # Criar planilha de dados históricos
        ws_historico = wb.create_sheet("Histórico")
        self._criar_planilha_historico(ws_historico, indicadores, departamento)
        
        # Salvar em BytesIO
        buffer = BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        
        # Nome do arquivo
        dept_suffix = f"_{departamento}" if departamento else ""
        nome_arquivo = f"relatorio_gerencial_{data_inicio}_{data_fim}{dept_suffix}.xlsx"
        
        return buffer.getvalue(), nome_arquivo
    
    def exportar_pdf(self, data_inicio: date, data_fim: date,
                    indicadores: List[str], departamento: str = None) -> Tuple[bytes, str]:
        """
        Exporta relatório para PDF com formatação profissional
        """
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=landscape(A4))
        
        # Estilos
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=18,
            spaceAfter=30,
            alignment=1  # Centro
        )
        
        # Conteúdo
        story = []
        
        # Título
        titulo = f"Relatório Gerencial de RH - {data_inicio.strftime('%d/%m/%Y')} a {data_fim.strftime('%d/%m/%Y')}"
        if departamento:
            titulo += f" - {departamento}"
        
        story.append(Paragraph(titulo, title_style))
        story.append(Spacer(1, 20))
        
        # Obter dados dos indicadores
        dados_indicadores = {}
        for indicador in indicadores:
            if indicador == 'absenteismo':
                dados_indicadores[indicador] = self.calculadora.calcular_absenteismo(
                    data_inicio, data_fim, departamento
                )
            elif indicador == 'turnover':
                dados_indicadores[indicador] = self.calculadora.calcular_turnover(
                    data_inicio, data_fim, departamento
                )
            elif indicador == 'produtividade':
                dados_indicadores[indicador] = self.calculadora.calcular_produtividade(
                    data_inicio, data_fim, departamento
                )
            elif indicador == 'custo_folha':
                dados_indicadores[indicador] = self.calculadora.calcular_custo_folha(
                    data_inicio, data_fim, departamento
                )
        
        # Criar tabela resumo
        dados_tabela = [['Indicador', 'Valor', 'Status']]
        
        for indicador, dados in dados_indicadores.items():
            valor = dados.get('percentual', dados.get('produtividade_media', dados.get('custo_total_bruto', 0)))
            status = self._avaliar_status_indicador(indicador, valor)
            
            dados_tabela.append([
                indicador.replace('_', ' ').title(),
                f"{valor}%" if 'percentual' in dados else f"R$ {valor:,.2f}",
                status
            ])
        
        # Estilizar tabela
        tabela = Table(dados_tabela)
        tabela.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 14),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(tabela)
        story.append(Spacer(1, 30))
        
        # Adicionar detalhes de cada indicador
        for indicador, dados in dados_indicadores.items():
            story.append(Paragraph(f"Detalhes - {indicador.replace('_', ' ').title()}", styles['Heading2']))
            
            detalhes = self._formatar_detalhes_indicador(indicador, dados)
            for detalhe in detalhes:
                story.append(Paragraph(detalhe, styles['Normal']))
            
            story.append(Spacer(1, 20))
        
        # Rodapé
        story.append(Spacer(1, 30))
        story.append(Paragraph(
            f"Relatório gerado em {timezone.now().strftime('%d/%m/%Y às %H:%M')}",
            styles['Normal']
        ))
        
        # Gerar PDF
        doc.build(story)
        buffer.seek(0)
        
        # Nome do arquivo
        dept_suffix = f"_{departamento}" if departamento else ""
        nome_arquivo = f"relatorio_gerencial_{data_inicio}_{data_fim}{dept_suffix}.pdf"
        
        return buffer.getvalue(), nome_arquivo
    
    def _criar_planilha_resumo(self, ws, data_inicio: date, data_fim: date,
                              indicadores: List[str], departamento: str = None):
        """Cria planilha de resumo executivo"""
        # Título
        ws['A1'] = 'Relatório Gerencial de RH - Resumo Executivo'
        ws['A1'].font = Font(size=16, bold=True)
        ws.merge_cells('A1:E1')
        
        # Período
        ws['A3'] = f'Período: {data_inicio.strftime("%d/%m/%Y")} a {data_fim.strftime("%d/%m/%Y")}'
        if departamento:
            ws['A4'] = f'Departamento: {departamento}'
        
        # Cabeçalhos
        row = 6
        headers = ['Indicador', 'Valor Atual', 'Meta', 'Status', 'Variação']
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=row, column=col, value=header)
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color="CCCCCC", end_color="CCCCCC", fill_type="solid")
        
        # Dados dos indicadores
        row += 1
        for indicador in indicadores:
            if indicador == 'absenteismo':
                dados = self.calculadora.calcular_absenteismo(data_inicio, data_fim, departamento)
                valor = dados['percentual']
                nome = 'Absenteísmo'
            elif indicador == 'turnover':
                dados = self.calculadora.calcular_turnover(data_inicio, data_fim, departamento)
                valor = dados['percentual']
                nome = 'Turnover'
            elif indicador == 'produtividade':
                dados = self.calculadora.calcular_produtividade(data_inicio, data_fim, departamento)
                valor = dados['produtividade_media']
                nome = 'Produtividade'
            elif indicador == 'custo_folha':
                dados = self.calculadora.calcular_custo_folha(data_inicio, data_fim, departamento)
                valor = dados['custo_total_bruto']
                nome = 'Custo da Folha'
            
            ws.cell(row=row, column=1, value=nome)
            ws.cell(row=row, column=2, value=float(valor))
            ws.cell(row=row, column=4, value=self._avaliar_status_indicador(indicador, valor))
            
            row += 1
        
        # Ajustar largura das colunas
        for col in range(1, 6):
            ws.column_dimensions[openpyxl.utils.get_column_letter(col)].width = 15
    
    def _criar_planilha_indicador(self, ws, indicador: str, data_inicio: date, 
                                 data_fim: date, departamento: str = None):
        """Cria planilha específica para um indicador"""
        # Título
        ws['A1'] = f'Detalhamento - {indicador.replace("_", " ").title()}'
        ws['A1'].font = Font(size=14, bold=True)
        
        # Obter dados
        if indicador == 'absenteismo':
            dados = self.calculadora.calcular_absenteismo(data_inicio, data_fim, departamento)
        elif indicador == 'turnover':
            dados = self.calculadora.calcular_turnover(data_inicio, data_fim, departamento)
        elif indicador == 'produtividade':
            dados = self.calculadora.calcular_produtividade(data_inicio, data_fim, departamento)
        elif indicador == 'custo_folha':
            dados = self.calculadora.calcular_custo_folha(data_inicio, data_fim, departamento)
        
        # Adicionar dados específicos baseado no tipo de indicador
        row = 3
        for chave, valor in dados.items():
            ws.cell(row=row, column=1, value=chave.replace('_', ' ').title())
            ws.cell(row=row, column=2, value=str(valor))
            row += 1
    
    def _criar_planilha_historico(self, ws, indicadores: List[str], departamento: str = None):
        """Cria planilha com histórico dos indicadores"""
        from .models import IndicadorGerencial
        from django.db.models import Q
        
        # Título
        ws['A1'] = 'Histórico de Indicadores'
        ws['A1'].font = Font(size=14, bold=True)
        
        # Filtros
        filtros = Q(tipo__in=indicadores)
        if departamento:
            filtros &= Q(departamento=departamento)
        
        # Buscar dados históricos
        historico = IndicadorGerencial.objects.filter(filtros).order_by(
            'tipo', '-data_referencia'
        )[:50]  # Últimos 50 registros
        
        # Cabeçalhos
        headers = ['Tipo', 'Data', 'Valor', 'Meta', 'Departamento']
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=3, column=col, value=header)
            cell.font = Font(bold=True)
        
        # Dados
        row = 4
        for item in historico:
            ws.cell(row=row, column=1, value=item.get_tipo_display())
            ws.cell(row=row, column=2, value=item.data_referencia)
            ws.cell(row=row, column=3, value=float(item.valor))
            ws.cell(row=row, column=4, value=float(item.meta) if item.meta else '')
            ws.cell(row=row, column=5, value=item.departamento or 'Geral')
            row += 1
    
    def _avaliar_status_indicador(self, indicador: str, valor: float) -> str:
        """Avalia o status de um indicador baseado em seu valor"""
        # Definir limites baseados no tipo de indicador
        if indicador in ['absenteismo', 'turnover']:
            if valor <= 3:
                return 'Excelente'
            elif valor <= 5:
                return 'Bom'
            elif valor <= 8:
                return 'Atenção'
            else:
                return 'Crítico'
        elif indicador == 'produtividade':
            if valor >= 8:
                return 'Excelente'
            elif valor >= 7:
                return 'Bom'
            elif valor >= 6:
                return 'Atenção'
            else:
                return 'Crítico'
        else:
            return 'Normal'
    
    def _formatar_detalhes_indicador(self, indicador: str, dados: dict) -> List[str]:
        """Formata detalhes de um indicador para exibição"""
        detalhes = []
        
        if indicador == 'absenteismo':
            detalhes.append(f"• Percentual de absenteísmo: {dados['percentual']}%")
            detalhes.append(f"• Horas perdidas: {dados['horas_perdidas']}")
            detalhes.append(f"• Funcionários ativos: {dados['funcionarios_ativos']}")
            detalhes.append(f"• Dias úteis no período: {dados['dias_uteis']}")
            
        elif indicador == 'turnover':
            detalhes.append(f"• Taxa de turnover: {dados['percentual']}%")
            detalhes.append(f"• Admissões: {dados['admissoes']}")
            detalhes.append(f"• Demissões: {dados['demissoes']}")
            detalhes.append(f"• Funcionários médio: {dados['funcionarios_medio']}")
            
        elif indicador == 'produtividade':
            detalhes.append(f"• Produtividade média: {dados['produtividade_media']} horas")
            detalhes.append(f"• Total de funcionários: {dados['total_funcionarios']}")
            detalhes.append(f"• Horas extras total: {dados['horas_extras_total']}")
            
        elif indicador == 'custo_folha':
            detalhes.append(f"• Custo total bruto: R$ {dados['custo_total_bruto']:,.2f}")
            detalhes.append(f"• Custo total líquido: R$ {dados['custo_total_liquido']:,.2f}")
            detalhes.append(f"• Custo médio por funcionário: R$ {dados['custo_medio_funcionario']:,.2f}")
        
        return detalhes