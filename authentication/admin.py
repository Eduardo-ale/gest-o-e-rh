from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from .models import Role, Permission, RolePermission, UserProfile, Employee, AuditLog


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ['name', 'description', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name', 'description']
    ordering = ['name']


@admin.register(Permission)
class PermissionAdmin(admin.ModelAdmin):
    list_display = ['name', 'codename', 'module', 'is_active', 'created_at']
    list_filter = ['module', 'is_active', 'created_at']
    search_fields = ['name', 'codename', 'description']
    ordering = ['module', 'name']


@admin.register(RolePermission)
class RolePermissionAdmin(admin.ModelAdmin):
    list_display = ['role', 'permission', 'created_at']
    list_filter = ['role', 'permission__module', 'created_at']
    search_fields = ['role__name', 'permission__name']


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = 'Perfil'
    fields = ['employee_code', 'profile_type', 'phone', 'avatar', 'is_active']


class UserAdmin(BaseUserAdmin):
    inlines = (UserProfileInline,)


# Re-register UserAdmin
admin.site.unregister(User)
admin.site.register(User, UserAdmin)


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'employee_code', 'profile_type', 'phone', 'is_active', 'created_at']
    list_filter = ['profile_type', 'is_active', 'created_at']
    search_fields = ['user__username', 'user__first_name', 'user__last_name', 'employee_code']
    filter_horizontal = ['roles']
    ordering = ['user__first_name', 'user__last_name']


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ['employee_code', 'full_name', 'department', 'position', 'status', 'hire_date']
    list_filter = ['status', 'department', 'position', 'gender', 'marital_status', 'hire_date']
    search_fields = ['employee_code', 'full_name', 'cpf', 'email']
    readonly_fields = ['age', 'years_of_service', 'created_at', 'updated_at']
    ordering = ['full_name']
    
    fieldsets = (
        ('Informações Básicas', {
            'fields': ('user_profile', 'employee_code', 'full_name', 'status')
        }),
        ('Documentos', {
            'fields': ('cpf', 'pis', 'email')
        }),
        ('Dados Pessoais', {
            'fields': ('birth_date', 'gender', 'marital_status', 'phone', 'address', 'emergency_contact')
        }),
        ('Dados Profissionais', {
            'fields': ('hire_date', 'termination_date', 'department', 'position', 'base_salary', 'bank_details')
        }),
        ('Informações Calculadas', {
            'fields': ('age', 'years_of_service'),
            'classes': ('collapse',)
        }),
        ('Metadados', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ['user', 'action', 'model_name', 'object_repr', 'ip_address', 'timestamp']
    list_filter = ['action', 'model_name', 'timestamp']
    search_fields = ['user__username', 'object_repr', 'ip_address']
    readonly_fields = ['user', 'action', 'model_name', 'object_id', 'object_repr', 
                      'changes', 'ip_address', 'user_agent', 'timestamp', 'content_type']
    ordering = ['-timestamp']
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser
