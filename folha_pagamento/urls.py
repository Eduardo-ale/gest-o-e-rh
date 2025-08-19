from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views, web_views

# Router para API REST
router = DefaultRouter()
router.register(r'periods', views.PayrollPeriodViewSet, basename='payrollperiod')
router.register(r'calculations', views.PayrollCalculationViewSet, basename='payrollcalculation')
router.register(r'components', views.SalaryComponentViewSet, basename='salarycomponent')
router.register(r'payslips', views.PayslipViewSet, basename='payslip')
router.register(r'retry-tasks', views.RetryTaskViewSet, basename='retrytask')

app_name = 'folha_pagamento'

urlpatterns = [
    # Views web
    path('', web_views.folha_dashboard, name='dashboard'),
    path('periodos/', web_views.payroll_periods, name='periods'),
    path('calculos/', web_views.payroll_calculations, name='calculations'),
    path('calculos/<uuid:calculation_id>/', web_views.calculation_detail, name='calculation_detail'),
    path('calculos/<uuid:calculation_id>/aprovar/', web_views.approve_calculation, name='approve_calculation'),
    path('periodos/<uuid:period_id>/', web_views.period_detail, name='period_detail'),
    path('holerites/<uuid:calculation_id>/', web_views.payslip_view, name='payslip_view'),
    path('holerites/<uuid:calculation_id>/download/', web_views.payslip_download, name='payslip_download'),
    path('holerites/', web_views.payslips_list, name='payslips'),
    path('relatorios/', web_views.financial_reports, name='financial_reports'),
    
    # API REST
    path('api/', include(router.urls)),
    
    # Views funcionais (mantidas para compatibilidade)
    path('calculation/<uuid:calculation_id>/', views.calculation_detail, name='calculation_detail'),
]