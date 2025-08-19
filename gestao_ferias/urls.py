"""
URLs para o módulo de gestão de férias
"""
from django.urls import path
from . import web_views

app_name = 'gestao_ferias'

urlpatterns = [
    # Dashboard
    path('', web_views.ferias_dashboard, name='dashboard'),
    
    # Solicitações
    path('solicitacoes/', web_views.vacation_requests, name='requests'),
    path('solicitacoes/<uuid:request_id>/', web_views.vacation_request_detail, name='request_detail'),
    path('solicitacoes/<uuid:request_id>/aprovar/', web_views.approve_vacation_request, name='approve_request'),
    path('solicitacoes/<uuid:request_id>/rejeitar/', web_views.reject_vacation_request, name='reject_request'),
    
    # Calendário
    path('calendario/', web_views.vacation_calendar, name='calendar'),
    
    # Períodos Aquisitivos
    path('periodos/', web_views.vacation_periods, name='periods'),
    path('periodos/<uuid:period_id>/', web_views.vacation_period_detail, name='period_detail'),
    path('periodos/criar/', web_views.create_vacation_period, name='create_period'),
    path('periodos/<uuid:period_id>/editar/', web_views.edit_vacation_period, name='edit_period'),
    
    # Relatórios de Férias
    path('relatorios/', web_views.vacation_reports, name='reports'),
    path('relatorios/exportar/', web_views.vacation_reports_export, name='reports_export'),
]