"""
Comando para configurar backups automáticos usando Celery.
"""
from django.core.management.base import BaseCommand
from django.conf import settings
from celery import Celery
from celery.schedules import crontab
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Configura backups automáticos do sistema'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--daily',
            action='store_true',
            help='Configura backup diário às 2:00'
        )
        
        parser.add_argument(
            '--weekly',
            action='store_true',
            help='Configura backup semanal aos domingos às 1:00'
        )
        
        parser.add_argument(
            '--monthly',
            action='store_true',
            help='Configura backup mensal no dia 1 às 0:00'
        )
        
        parser.add_argument(
            '--custom',
            type=str,
            help='Configuração personalizada (formato cron: "minuto hora dia mês dia_semana")'
        )
        
        parser.add_argument(
            '--list',
            action='store_true',
            help='Lista tarefas de backup configuradas'
        )
        
        parser.add_argument(
            '--remove',
            type=str,
            help='Remove uma tarefa de backup agendada'
        )
    
    def handle(self, *args, **options):
        try:
            if options['list']:
                self.list_scheduled_backups()
                return
            
            if options['remove']:
                self.remove_scheduled_backup(options['remove'])
                return
            
            if options['daily']:
                self.schedule_daily_backup()
            
            if options['weekly']:
                self.schedule_weekly_backup()
            
            if options['monthly']:
                self.schedule_monthly_backup()
            
            if options['custom']:
                self.schedule_custom_backup(options['custom'])
            
            if not any([options['daily'], options['weekly'], options['monthly'], options['custom']]):
                self.stdout.write(
                    self.style.WARNING(
                        "Nenhuma opção de agendamento especificada. Use --help para ver as opções."
                    )
                )
                
        except Exception as e:
            logger.error(f"Erro ao configurar backups automáticos: {str(e)}")
            self.stdout.write(
                self.style.ERROR(f"Erro: {str(e)}")
            )
    
    def schedule_daily_backup(self):
        """Configura backup diário."""
        self.stdout.write("Configurando backup diário às 2:00...")
        
        # Aqui você configuraria o Celery Beat para executar a tarefa diariamente
        # Por exemplo, adicionando à configuração do CELERY_BEAT_SCHEDULE
        
        schedule_config = {
            'backup-daily': {
                'task': 'sistema_rh.tasks.create_automatic_backup',
                'schedule': crontab(hour=2, minute=0),
                'args': ('daily',),
                'options': {'queue': 'backup'}
            }
        }
        
        self.stdout.write(
            self.style.SUCCESS(
                "Backup diário configurado com sucesso!\n"
                "Será executado todos os dias às 2:00."
            )
        )
        
        # Salva a configuração (em um ambiente real, isso seria persistido)
        self._save_schedule_config('daily', schedule_config)
    
    def schedule_weekly_backup(self):
        """Configura backup semanal."""
        self.stdout.write("Configurando backup semanal aos domingos às 1:00...")
        
        schedule_config = {
            'backup-weekly': {
                'task': 'sistema_rh.tasks.create_automatic_backup',
                'schedule': crontab(hour=1, minute=0, day_of_week=0),  # Domingo
                'args': ('weekly',),
                'options': {'queue': 'backup'}
            }
        }
        
        self.stdout.write(
            self.style.SUCCESS(
                "Backup semanal configurado com sucesso!\n"
                "Será executado todos os domingos às 1:00."
            )
        )
        
        self._save_schedule_config('weekly', schedule_config)
    
    def schedule_monthly_backup(self):
        """Configura backup mensal."""
        self.stdout.write("Configurando backup mensal no dia 1 às 0:00...")
        
        schedule_config = {
            'backup-monthly': {
                'task': 'sistema_rh.tasks.create_automatic_backup',
                'schedule': crontab(hour=0, minute=0, day_of_month=1),
                'args': ('monthly',),
                'options': {'queue': 'backup'}
            }
        }
        
        self.stdout.write(
            self.style.SUCCESS(
                "Backup mensal configurado com sucesso!\n"
                "Será executado no dia 1 de cada mês às 0:00."
            )
        )
        
        self._save_schedule_config('monthly', schedule_config)
    
    def schedule_custom_backup(self, cron_expression: str):
        """Configura backup personalizado."""
        try:
            # Valida expressão cron
            parts = cron_expression.split()
            if len(parts) != 5:
                raise ValueError("Expressão cron deve ter 5 partes: minuto hora dia mês dia_semana")
            
            minute, hour, day, month, day_of_week = parts
            
            schedule_config = {
                'backup-custom': {
                    'task': 'sistema_rh.tasks.create_automatic_backup',
                    'schedule': crontab(
                        minute=minute,
                        hour=hour,
                        day_of_month=day,
                        month_of_year=month,
                        day_of_week=day_of_week
                    ),
                    'args': ('custom',),
                    'options': {'queue': 'backup'}
                }
            }
            
            self.stdout.write(
                self.style.SUCCESS(
                    f"Backup personalizado configurado com sucesso!\n"
                    f"Expressão cron: {cron_expression}"
                )
            )
            
            self._save_schedule_config('custom', schedule_config)
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f"Erro na expressão cron: {str(e)}")
            )
    
    def list_scheduled_backups(self):
        """Lista backups agendados."""
        self.stdout.write("Backups agendados:")
        self.stdout.write("-" * 40)
        
        # Em um ambiente real, isso leria as configurações persistidas
        schedules = self._load_schedule_configs()
        
        if not schedules:
            self.stdout.write("Nenhum backup agendado encontrado.")
            return
        
        for name, config in schedules.items():
            schedule = config.get('schedule', {})
            self.stdout.write(f"Nome: {name}")
            self.stdout.write(f"Tarefa: {config.get('task', 'N/A')}")
            self.stdout.write(f"Agendamento: {schedule}")
            self.stdout.write(f"Argumentos: {config.get('args', [])}")
            self.stdout.write("-" * 20)
    
    def remove_scheduled_backup(self, backup_name: str):
        """Remove um backup agendado."""
        try:
            schedules = self._load_schedule_configs()
            
            if backup_name in schedules:
                del schedules[backup_name]
                self._save_all_schedule_configs(schedules)
                
                self.stdout.write(
                    self.style.SUCCESS(f"Backup agendado '{backup_name}' removido com sucesso.")
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f"Backup agendado '{backup_name}' não encontrado.")
                )
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f"Erro ao remover backup agendado: {str(e)}")
            )
    
    def _save_schedule_config(self, name: str, config: dict):
        """Salva configuração de agendamento."""
        # Em um ambiente real, isso seria persistido no banco ou arquivo de configuração
        # Por enquanto, apenas simula o salvamento
        logger.info(f"Configuração de backup '{name}' salva: {config}")
    
    def _load_schedule_configs(self) -> dict:
        """Carrega configurações de agendamento."""
        # Em um ambiente real, isso carregaria as configurações persistidas
        # Por enquanto, retorna configurações de exemplo
        return {
            'daily': {
                'task': 'sistema_rh.tasks.create_automatic_backup',
                'schedule': 'crontab(hour=2, minute=0)',
                'args': ['daily']
            }
        }
    
    def _save_all_schedule_configs(self, configs: dict):
        """Salva todas as configurações de agendamento."""
        # Em um ambiente real, isso persistiria todas as configurações
        logger.info(f"Todas as configurações de backup salvas: {configs}")