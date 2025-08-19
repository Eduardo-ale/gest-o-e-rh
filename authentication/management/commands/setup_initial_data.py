from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from authentication.models import Role, Permission, RolePermission, UserProfile


class Command(BaseCommand):
    help = 'Configura dados iniciais do sistema (roles e permissions)'

    def handle(self, *args, **options):
        self.stdout.write('Configurando dados iniciais...')
        
        # Criar permissões básicas
        permissions_data = [
            # Autenticação e Administração
            {'name': 'Visualizar Próprio Perfil', 'codename': 'view_own_profile', 'module': 'authentication'},
            {'name': 'Editar Próprio Perfil', 'codename': 'edit_own_profile', 'module': 'authentication'},
            {'name': 'Gerenciar Usuários', 'codename': 'manage_users', 'module': 'authentication'},
            {'name': 'Visualizar Logs de Auditoria', 'codename': 'view_audit_logs', 'module': 'authentication'},
            {'name': 'Gerenciar Papéis', 'codename': 'admin.manage_roles', 'module': 'authentication'},
            {'name': 'Atribuir Papéis', 'codename': 'admin.assign_roles', 'module': 'authentication'},
            {'name': 'Acesso Administrativo', 'codename': 'admin.access', 'module': 'authentication'},
            
            # Folha de Pagamento
            {'name': 'Visualizar Folha', 'codename': 'view_payroll', 'module': 'folha_pagamento'},
            {'name': 'Processar Folha', 'codename': 'process_payroll', 'module': 'folha_pagamento'},
            {'name': 'Exportar Folha', 'codename': 'export_payroll', 'module': 'folha_pagamento'},
            {'name': 'Visualizar Próprio Contracheque', 'codename': 'view_own_payslip', 'module': 'folha_pagamento'},
            
            # Controle de Ponto
            {'name': 'Registrar Ponto', 'codename': 'record_time', 'module': 'controle_ponto'},
            {'name': 'Visualizar Próprio Ponto', 'codename': 'view_own_timesheet', 'module': 'controle_ponto'},
            {'name': 'Gerenciar Ponto', 'codename': 'manage_timesheet', 'module': 'controle_ponto'},
            {'name': 'Gerar Relatórios de Ponto', 'codename': 'generate_time_reports', 'module': 'controle_ponto'},
            
            # Gestão de Férias
            {'name': 'Solicitar Férias', 'codename': 'request_vacation', 'module': 'gestao_ferias'},
            {'name': 'Visualizar Próprias Férias', 'codename': 'view_own_vacation', 'module': 'gestao_ferias'},
            {'name': 'Aprovar Férias', 'codename': 'approve_vacation', 'module': 'gestao_ferias'},
            {'name': 'Gerenciar Férias', 'codename': 'manage_vacation', 'module': 'gestao_ferias'},
            
            # Admissão
            {'name': 'Criar Processo de Admissão', 'codename': 'create_hiring', 'module': 'admissao'},
            {'name': 'Gerenciar Admissões', 'codename': 'manage_hiring', 'module': 'admissao'},
            {'name': 'Validar Documentos', 'codename': 'validate_documents', 'module': 'admissao'},
            
            # Relatórios
            {'name': 'Visualizar Relatórios Gerenciais', 'codename': 'view_reports', 'module': 'relatorios'},
            {'name': 'Exportar Relatórios', 'codename': 'export_reports', 'module': 'relatorios'},
        ]
        
        created_permissions = []
        for perm_data in permissions_data:
            permission, created = Permission.objects.get_or_create(
                codename=perm_data['codename'],
                defaults=perm_data
            )
            if created:
                created_permissions.append(permission)
                self.stdout.write(f'  Permissão criada: {permission.name}')
        
        # Criar papéis básicos
        roles_data = [
            {
                'name': 'Administrador',
                'description': 'Acesso total ao sistema',
                'permissions': [p.codename for p in Permission.objects.all()]
            },
            {
                'name': 'RH',
                'description': 'Acesso completo aos módulos de RH',
                'permissions': [
                    'view_own_profile', 'edit_own_profile', 'manage_users', 'view_audit_logs',
                    'admin.manage_roles', 'admin.assign_roles',
                    'view_payroll', 'process_payroll', 'export_payroll',
                    'manage_timesheet', 'generate_time_reports',
                    'manage_vacation', 'approve_vacation',
                    'create_hiring', 'manage_hiring', 'validate_documents',
                    'view_reports', 'export_reports'
                ]
            },
            {
                'name': 'Gestor',
                'description': 'Acesso para aprovações e relatórios da equipe',
                'permissions': [
                    'view_own_profile', 'edit_own_profile',
                    'view_own_payslip', 'view_own_timesheet', 'view_own_vacation',
                    'approve_vacation', 'generate_time_reports',
                    'view_reports'
                ]
            },
            {
                'name': 'Colaborador',
                'description': 'Acesso básico para funcionários',
                'permissions': [
                    'view_own_profile', 'edit_own_profile',
                    'record_time', 'view_own_timesheet',
                    'view_own_payslip',
                    'request_vacation', 'view_own_vacation'
                ]
            }
        ]
        
        for role_data in roles_data:
            role, created = Role.objects.get_or_create(
                name=role_data['name'],
                defaults={'description': role_data['description']}
            )
            
            if created:
                self.stdout.write(f'  Papel criado: {role.name}')
                
                # Associar permissões ao papel
                for perm_codename in role_data['permissions']:
                    try:
                        permission = Permission.objects.get(codename=perm_codename)
                        RolePermission.objects.get_or_create(
                            role=role,
                            permission=permission
                        )
                    except Permission.DoesNotExist:
                        self.stdout.write(
                            self.style.WARNING(f'    Permissão não encontrada: {perm_codename}')
                        )
        
        self.stdout.write(
            self.style.SUCCESS('Dados iniciais configurados com sucesso!')
        )