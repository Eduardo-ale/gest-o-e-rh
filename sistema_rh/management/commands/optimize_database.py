"""
Comando para otimização do banco de dados
"""
from django.core.management.base import BaseCommand
from django.db import connection
from sistema_rh.query_optimizer import DatabaseIndexManager
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Otimiza o banco de dados com índices e análises'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--create-indexes',
            action='store_true',
            help='Cria índices recomendados'
        )
        
        parser.add_argument(
            '--analyze-tables',
            action='store_true',
            help='Analisa tabelas para otimização'
        )
        
        parser.add_argument(
            '--vacuum',
            action='store_true',
            help='Executa VACUUM nas tabelas (PostgreSQL)'
        )
    
    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS('Iniciando otimização do banco de dados...')
        )
        
        if options['create_indexes']:
            self._create_indexes()
        
        if options['analyze_tables']:
            self._analyze_tables()
        
        if options['vacuum']:
            self._vacuum_tables()
        
        self.stdout.write(
            self.style.SUCCESS('Otimização do banco de dados concluída!')
        )
    
    def _create_indexes(self):
        """Cria índices recomendados"""
        self.stdout.write('Criando índices recomendados...')
        
        index_manager = DatabaseIndexManager()
        suggestions = index_manager.suggest_composite_indexes()
        
        with connection.cursor() as cursor:
            for sql in suggestions:
                try:
                    self.stdout.write(f'Executando: {sql}')
                    cursor.execute(sql)
                    self.stdout.write(
                        self.style.SUCCESS('✓ Índice criado com sucesso')
                    )
                except Exception as e:
                    self.stdout.write(
                        self.style.WARNING(f'⚠ Erro ao criar índice: {e}')
                    )
    
    def _analyze_tables(self):
        """Analisa tabelas para otimização"""
        self.stdout.write('Analisando tabelas...')
        
        tables = [
            'authentication_employee',
            'controle_ponto_timerecord',
            'folha_pagamento_payrollcalculation',
            'gestao_ferias_vacationrequest',
        ]
        
        with connection.cursor() as cursor:
            for table in tables:
                try:
                    # Para PostgreSQL
                    cursor.execute(f'ANALYZE {table};')
                    self.stdout.write(f'✓ Tabela {table} analisada')
                except Exception as e:
                    self.stdout.write(
                        self.style.WARNING(f'⚠ Erro ao analisar {table}: {e}')
                    )
    
    def _vacuum_tables(self):
        """Executa VACUUM nas tabelas"""
        self.stdout.write('Executando VACUUM...')
        
        tables = [
            'authentication_employee',
            'controle_ponto_timerecord',
            'folha_pagamento_payrollcalculation',
            'gestao_ferias_vacationrequest',
        ]
        
        with connection.cursor() as cursor:
            for table in tables:
                try:
                    # Para PostgreSQL
                    cursor.execute(f'VACUUM ANALYZE {table};')
                    self.stdout.write(f'✓ VACUUM executado em {table}')
                except Exception as e:
                    self.stdout.write(
                        self.style.WARNING(f'⚠ Erro no VACUUM de {table}: {e}')
                    )