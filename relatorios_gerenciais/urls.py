from django.urls import path
from . import views

app_name = 'relatorios_gerenciais'

urlpatterns = [
    # Dashboard principal
    path('', views.dashboard_gerencial, name='dashboard'),
    
    # APIs para dados
    path('api/indicadores/', views.api_indicadores, name='api_indicadores'),
    path('api/comparativo/', views.api_comparativo, name='api_comparativo'),
    
    # Relatórios personalizados
    path('salvar/', views.salvar_relatorio, name='salvar_relatorio'),
    path('carregar/<uuid:relatorio_id>/', views.carregar_relatorio, name='carregar_relatorio'),
    
    # Configuração de metas
    path('metas/', views.configurar_metas, name='configurar_metas'),
    
    # Exportação
    path('exportar/', views.exportar_relatorio, name='exportar_relatorio'),
    
    # Histórico
    path('historico/', views.historico_indicadores, name='historico_indicadores'),
]