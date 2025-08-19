from django.urls import path
from rest_framework_simplejwt.views import TokenVerifyView
from . import views

app_name = 'authentication'

urlpatterns = [
    # Autenticação
    path('login/', views.LoginView.as_view(), name='login'),
    path('refresh/', views.RefreshTokenView.as_view(), name='refresh'),
    path('verify/', TokenVerifyView.as_view(), name='token_verify'),
    path('logout/', views.LogoutView.as_view(), name='logout'),
    
    # Perfil do usuário
    path('profile/', views.UserProfileView.as_view(), name='profile'),
    path('change-password/', views.ChangePasswordView.as_view(), name='change_password'),
    path('password-reset/', views.PasswordResetView.as_view(), name='password_reset'),
    
    # Permissões
    path('permissions/', views.UserPermissionsView.as_view(), name='user_permissions'),
    
    # Gerenciamento de papéis (admin)
    path('roles/', views.RoleManagementView.as_view(), name='role_management'),
    path('assign-role/', views.UserRoleAssignmentView.as_view(), name='assign_role'),
]