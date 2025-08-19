from django.core.management.base import BaseCommand
from django.utils import timezone
from gestao_ferias.services import VacationService


class Command(BaseCommand):
    """Comando para processar férias vencidas e enviar lembretes"""
    
    help = 'Processa férias vencidas e envia lembretes de vencimento'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--send-reminders',
            action='store_true',
            help='Envia lembretes de férias próximas do vencimento'
        )
        
        parser.add_argument(
            '--process-expired',
            action='store_true',
            help='Processa períodos de férias vencidos'
        )
        
        parser.add_argument(
            '--all',
            action='store_true',
            help='Executa todas as operações (lembretes e vencimentos)'
        )
    
    def handle(self, *args, **options):
        """Executa o comando"""
        self.stdout.write(
            self.style.SUCCESS(
                f'Iniciando processamento de férias - {timezone.now()}'
            )
        )
        
        if options['all'] or options['send_reminders']:
            self.send_vacation_reminders()
        
        if options['all'] or options['process_expired']:
            self.process_expired_vacations()
        
        if not any([options['all'], options['send_reminders'], options['process_expired']]):
            self.stdout.write(
                self.style.WARNING(
                    'Nenhuma operação especificada. Use --help para ver as opções.'
                )
            )
    
    def send_vacation_reminders(self):
        """Envia lembretes de férias próximas do vencimento"""
        self.stdout.write('Enviando lembretes de férias...')
        
        try:
            VacationService.send_vacation_reminders()
            self.stdout.write(
                self.style.SUCCESS('Lembretes enviados com sucesso!')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Erro ao enviar lembretes: {str(e)}')
            )
    
    def process_expired_vacations(self):
        """Processa férias vencidas"""
        self.stdout.write('Processando férias vencidas...')
        
        try:
            VacationService.process_expired_vacations()
            self.stdout.write(
                self.style.SUCCESS('Férias vencidas processadas com sucesso!')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Erro ao processar férias vencidas: {str(e)}')
            )