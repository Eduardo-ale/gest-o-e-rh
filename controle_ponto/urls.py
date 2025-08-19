from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    TimeRecordViewSet, WorkScheduleViewSet, EmployeeScheduleViewSet,
    WorkedHoursViewSet, TimeReportAPIView, DeviceSyncAPIView,
    EmployeeReportAPIView, DepartmentReportAPIView, 
    BankHoursReportAPIView, InconsistenciesReportAPIView,
    # Views de dispositivos
    DeviceViewSet, DeviceEmployeeViewSet, DeviceSyncLogViewSet,
    DeviceMonitoringAPIView, DeviceHealthAPIView, OfflineRecordsAPIView,
    DeviceHeartbeatAPIView, DeviceRecordsAPIView,
    # Views offline
    OfflineTimecardView, ConnectivityTestAPIView
)
from . import web_views

# Configurar router para ViewSets
router = DefaultRouter()
router.register(r'time-records', TimeRecordViewSet, basename='timerecord')
router.register(r'work-schedules', WorkScheduleViewSet, basename='workschedule')
router.register(r'employee-schedules', EmployeeScheduleViewSet, basename='employeeschedule')
router.register(r'worked-hours', WorkedHoursViewSet, basename='workedhours')
# Dispositivos
router.register(r'devices', DeviceViewSet, basename='device')
router.register(r'device-employees', DeviceEmployeeViewSet, basename='deviceemployee')
router.register(r'device-sync-logs', DeviceSyncLogViewSet, basename='devicesynclog')

app_name = 'controle_ponto'

urlpatterns = [
    # Views web
    path('', web_views.ponto_dashboard, name='dashboard'),
    path('registros/', web_views.time_records_list, name='records_list'),
    path('meus-registros/', web_views.meus_registros, name='meus_registros'),
    path('bater-ponto/', web_views.quick_punch, name='quick_punch'),
    
    # API endpoints via router
    path('api/', include(router.urls)),
    
    # Endpoints customizados - Relatórios
    path('api/reports/', TimeReportAPIView.as_view(), name='time-report'),
    path('api/reports/employee/<uuid:employee_id>/', EmployeeReportAPIView.as_view(), name='employee-report'),
    path('api/reports/department/<str:department>/', DepartmentReportAPIView.as_view(), name='department-report'),
    path('api/reports/bank-hours/<uuid:employee_id>/', BankHoursReportAPIView.as_view(), name='bank-hours-report'),
    path('api/reports/inconsistencies/', InconsistenciesReportAPIView.as_view(), name='inconsistencies-report'),
    
    # Endpoints customizados - Dispositivos
    path('api/device-monitoring/', DeviceMonitoringAPIView.as_view(), name='device-monitoring'),
    path('api/device-health/<str:device_id>/', DeviceHealthAPIView.as_view(), name='device-health'),
    path('api/offline-records/', OfflineRecordsAPIView.as_view(), name='offline-records'),
    path('api/device-heartbeat/', DeviceHeartbeatAPIView.as_view(), name='device-heartbeat'),
    path('api/device-records/', DeviceRecordsAPIView.as_view(), name='device-records'),
    path('api/device-sync/', DeviceSyncAPIView.as_view(), name='device-sync'),  # Mantido para compatibilidade
    
    # Endpoints de conveniência
    path('api/quick-record/', TimeRecordViewSet.as_view({'post': 'quick_record'}), name='quick-record'),
    path('api/daily-summary/', TimeRecordViewSet.as_view({'get': 'daily_summary'}), name='daily-summary'),
    path('api/recalculate-hours/', WorkedHoursViewSet.as_view({'post': 'recalculate'}), name='recalculate-hours'),
    
    # Endpoints offline
    path('offline/', OfflineTimecardView.as_view(), name='offline-timecard'),
    path('api/connectivity-test/', ConnectivityTestAPIView.as_view(), name='connectivity-test'),
]