from io import BytesIO
from datetime import date
from typing import List, Optional, Tuple
import json
import csv
from django.http import HttpResponse
from django.utils import timezone

from .services import CalculadoraIndicadores, GeradorRelatorios


class ExportadorRelatorios:
    """Serviço simplificado para exportação de relatórios"""
    
    def __init__(self):
        self.calculadora = CalculadoraIndicadores()
        self.gerador = GeradorRelatorios()
    
    def exportar_excel(self, data_inicio: date, data_fim: date, 
                      indicadores: List[str], departamento: str = None) -> Tuple[bytes, str]:
        """
        Exporta relatório para CSV (compatível com Excel)
        """
        # Criar dados CSV
        output = BytesIO()
        
        # Cabeçalho
        csv_data = []
        csv_data.append(['Relatório Gerencial de RH'])
        csv_data.append([f'Período: {data_inicio} a {data_fim}'])
        if departamento:
            csv_data.append([f'Departamento: {departamento}'])
        csv_data.append([])  # Linha vazia
        
        # Cabeçalhos dos dados
        csv_data.append(['Indicador', 'Valor', 'Unidade', 'Detalhes'])
        
        # Obter dados dos indicadores
        for indicador in indicadores:
            try:
                if indicador == 'absenteismo':
                    dados = self.calculadora.calcular_absenteismo(data_inicio, data_fim, departamento)
                    csv_data.append([
                        'Absenteísmo',
                        dados.get('percentual', 0),
                        '%',
                        f"Horas perdidas: {dados.get('horas_perdidas', 0)}"
                    ])
                elif indicador == 'turnover':
                    dados = self.calculadora.calcular_turnover(data_inicio, data_fim, departamento)
                    csv_data.append([
                        'Turnover',
                        dados.get('percentual', 0),
                        '%',
                        f"Admissões: {dados.get('admissoes', 0)}, Demissões: {dados.get('demissoes', 0)}"
                    ])
                elif indicador == 'produtividade':
                    dados = self.calculadora.calcular_produtividade(data_inicio, data_fim, departamento)
                    csv_data.append([
                        'Produtividade',
                        dados.get('produtividade_media', 0),
                        'horas',
                        f"Total funcionários: {dados.get('total_funcionarios', 0)}"
                    ])
                elif indicador == 'custo_folha':
                    dados = self.calculadora.calcular_custo_folha(data_inicio, data_fim, departamento)
                    csv_data.append([
                        'Custo da Folha',
                        dados.get('custo_total_bruto', 0),
                        'R$',
                        f"Custo médio: R$ {dados.get('custo_medio_funcionario', 0)}"
                    ])
            except Exception as e:
                csv_data.append([indicador, 'Erro', '', str(e)])
        
        # Escrever CSV
        import io
        output = io.StringIO()
        writer = csv.writer(output)
        for row in csv_data:
            writer.writerow(row)
        
        # Converter para bytes
        csv_content = output.getvalue().encode('utf-8-sig')  # BOM para Excel
        
        # Nome do arquivo
        dept_suffix = f"_{departamento}" if departamento else ""
        nome_arquivo = f"relatorio_gerencial_{data_inicio}_{data_fim}{dept_suffix}.csv"
        
        return csv_content, nome_arquivo
    
    def exportar_pdf(self, data_inicio: date, data_fim: date,
                    indicadores: List[str], departamento: str = None) -> Tuple[bytes, str]:
        """
        Exporta relatório para JSON (temporário até implementar PDF)
        """
        # Obter dados dos indicadores
        dados_relatorio = {
            'titulo': 'Relatório Gerencial de RH',
            'periodo': {
                'inicio': data_inicio.isoformat(),
                'fim': data_fim.isoformat()
            },
            'departamento': departamento,
            'gerado_em': timezone.now().isoformat(),
            'indicadores': {}
        }
        
        for indicador in indicadores:
            try:
                if indicador == 'absenteismo':
                    dados_relatorio['indicadores'][indicador] = self.calculadora.calcular_absenteismo(
                        data_inicio, data_fim, departamento
                    )
                elif indicador == 'turnover':
                    dados_relatorio['indicadores'][indicador] = self.calculadora.calcular_turnover(
                        data_inicio, data_fim, departamento
                    )
                elif indicador == 'produtividade':
                    dados_relatorio['indicadores'][indicador] = self.calculadora.calcular_produtividade(
                        data_inicio, data_fim, departamento
                    )
                elif indicador == 'custo_folha':
                    dados_relatorio['indicadores'][indicador] = self.calculadora.calcular_custo_folha(
                        data_inicio, data_fim, departamento
                    )
            except Exception as e:
                dados_relatorio['indicadores'][indicador] = {'erro': str(e)}
        
        # Converter para JSON
        json_content = json.dumps(dados_relatorio, indent=2, default=str).encode('utf-8')
        
        # Nome do arquivo
        dept_suffix = f"_{departamento}" if departamento else ""
        nome_arquivo = f"relatorio_gerencial_{data_inicio}_{data_fim}{dept_suffix}.json"
        
        return json_content, nome_arquivo