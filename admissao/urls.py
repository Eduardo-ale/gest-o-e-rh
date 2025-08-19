"""
URLs para o módulo de admissão
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views, web_views

app_name = 'admissao'

# Router para API REST
router = DefaultRouter()
router.register(r'hiring-processes', views.HiringProcessViewSet)
router.register(r'document-checklists', views.DocumentChecklistViewSet)

urlpatterns = [
    # API REST
    path('api/', include(router.urls)),
    
    # Views web
    path('', web_views.admissao_dashboard, name='dashboard'),
    path('processos/', web_views.processos_list, name='processos_list'),
    path('processos-ativos/', web_views.processos_ativos, name='processos_ativos'),
    path('processos/<uuid:processo_id>/', web_views.processo_detail, name='processo_detail'),
    path('processos/<uuid:processo_id>/update-documento/', web_views.update_documento_status, name='update_documento_status'),
    path('processos/<uuid:processo_id>/update-status/', web_views.update_processo_status, name='update_processo_status'),
    path('checklist/', web_views.checklist_documentos, name='checklist'),
    path('dashboard/', views.onboarding_dashboard, name='onboarding_dashboard'),
    path('create/', views.hiring_process_create, name='hiring_process_create'),
    path('create-test/', views.test_create_view, name='test_create'),
    path('<uuid:process_id>/', views.hiring_process_detail, name='hiring_process_detail'),
    path('<uuid:process_id>/checklist/', views.update_document_checklist, name='update_document_checklist'),
    path('<uuid:process_id>/interactive-checklist/', views.interactive_checklist, name='interactive_checklist'),
    path('reports/documents/', views.documents_report, name='documents_report'),
    path('tasks/<uuid:task_id>/update/', views.update_onboarding_task, name='update_onboarding_task'),
]