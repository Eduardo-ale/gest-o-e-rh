from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from authentication.models import Role, UserProfile


class Command(BaseCommand):
    help = 'Cria usuários de teste para o sistema'

    def handle(self, *args, **options):
        self.stdout.write('Criando usuários de teste...')
        
        # Usuário Admin
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@sistema-rh.com',
                'first_name': 'Administrador',
                'last_name': 'Sistema',
                'is_staff': True,
                'is_superuser': True,
            }
        )
        if created:
            admin_user.set_password('admin123')
            admin_user.save()
            self.stdout.write(f'  Usuário criado: {admin_user.username}')
        
        # Usuário RH
        rh_user, created = User.objects.get_or_create(
            username='rh_user',
            defaults={
                'email': 'rh@sistema-rh.com',
                'first_name': 'Usuário',
                'last_name': 'RH',
                'is_staff': True,
            }
        )
        if created:
            rh_user.set_password('rh123')
            rh_user.save()
            self.stdout.write(f'  Usuário criado: {rh_user.username}')
        
        # Usuário Funcionário
        func_user, created = User.objects.get_or_create(
            username='funcionario',
            defaults={
                'email': 'funcionario@sistema-rh.com',
                'first_name': 'João',
                'last_name': 'Silva',
            }
        )
        if created:
            func_user.set_password('func123')
            func_user.save()
            self.stdout.write(f'  Usuário criado: {func_user.username}')
        
        # Criar perfis se não existirem
        for user in [admin_user, rh_user, func_user]:
            profile, created = UserProfile.objects.get_or_create(
                user=user,
                defaults={
                    'phone': '(11) 99999-9999',
                    'department': 'TI' if user.username == 'admin' else 'RH' if user.username == 'rh_user' else 'Operacional'
                }
            )
            if created:
                self.stdout.write(f'  Perfil criado para: {user.username}')
        
        # Atribuir papéis se existirem
        try:
            admin_role = Role.objects.get(name='Administrador')
            admin_profile, _ = UserProfile.objects.get_or_create(user=admin_user)
            admin_profile.roles.add(admin_role)
            
            rh_role = Role.objects.get(name='RH')
            rh_profile, _ = UserProfile.objects.get_or_create(user=rh_user)
            rh_profile.roles.add(rh_role)
            
            colaborador_role = Role.objects.get(name='Colaborador')
            func_profile, _ = UserProfile.objects.get_or_create(user=func_user)
            func_profile.roles.add(colaborador_role)
            
            self.stdout.write('  Papéis atribuídos com sucesso!')
        except Role.DoesNotExist:
            self.stdout.write(
                self.style.WARNING('  Papéis não encontrados. Execute primeiro: python manage.py setup_initial_data')
            )
        
        self.stdout.write(
            self.style.SUCCESS('Usuários de teste criados com sucesso!')
        )
        self.stdout.write('')
        self.stdout.write('Credenciais de acesso:')
        self.stdout.write('  Admin: admin / admin123')
        self.stdout.write('  RH: rh_user / rh123')
        self.stdout.write('  Funcionário: funcionario / func123')