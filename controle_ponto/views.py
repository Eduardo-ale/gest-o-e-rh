from datetime import datetime, date, timedelta
from django.utils import timezone
from django.db import transaction
from django.core.exceptions import ValidationError
from rest_framework import status, viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from authentication.models import Employee
from .models import TimeRecord, WorkSchedule, EmployeeSchedule, WorkedHours
from .device_models import Device, DeviceEmployee, DeviceSyncLog, OfflineRecord
from .services import TimeTrackingService
from .device_services import DeviceIntegrationService, DeviceFallbackService, DeviceMonitoringService
from .report_services import TimeReportService
from .serializers import (
    TimeRecordSerializer, WorkScheduleSerializer, 
    EmployeeScheduleSerializer, WorkedHoursSerializer,
    TimeRecordCreateSerializer, TimeReportFilterSerializer
)


class TimeRecordViewSet(viewsets.ModelViewSet):
    """ViewSet para registros de ponto"""
    serializer_class = TimeRecordSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        queryset = TimeRecord.objects.all()
        
        # Filtrar por funcionário se não for admin/RH
        user_profile = getattr(self.request.user, 'profile', None)
        if user_profile and user_profile.profile_type == 'colaborador':
            if hasattr(user_profile, 'employee'):
                queryset = queryset.filter(employee=user_profile.employee)
            else:
                queryset = queryset.none()
        
        # Aplicar filtros da query string
        employee_id = self.request.query_params.get('employee_id')
        if employee_id:
            queryset = queryset.filter(employee_id=employee_id)
        
        start_date = self.request.query_params.get('start_date')
        if start_date:
            try:
                start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
                queryset = queryset.filter(timestamp__date__gte=start_date)
            except ValueError:
                pass
        
        end_date = self.request.query_params.get('end_date')
        if end_date:
            try:
                end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
                queryset = queryset.filter(timestamp__date__lte=end_date)
            except ValueError:
                pass
        
        record_type = self.request.query_params.get('record_type')
        if record_type:
            queryset = queryset.filter(record_type=record_type)
        
        return queryset.select_related('employee').order_by('-timestamp')
    
    def get_serializer_class(self):
        if self.action == 'create':
            return TimeRecordCreateSerializer
        return TimeRecordSerializer
    
    def create(self, request, *args, **kwargs):
        """Criar novo registro de ponto"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            # Usar o serviço para criar o registro
            service = TimeTrackingService()
            
            # Determinar funcionário
            employee_id = serializer.validated_data.get('employee_id')
            if not employee_id:
                # Se não especificado, usar funcionário do usuário logado
                user_profile = getattr(request.user, 'profile', None)
                if user_profile and hasattr(user_profile, 'employee'):
                    employee = user_profile.employee
                else:
                    return Response(
                        {'error': 'Funcionário não encontrado para o usuário'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
            else:
                try:
                    employee = Employee.objects.get(id=employee_id)
                except Employee.DoesNotExist:
                    return Response(
                        {'error': 'Funcionário não encontrado'},
                        status=status.HTTP_404_NOT_FOUND
                    )
            
            # Criar registro usando o serviço
            time_record = service.record_time(
                employee=employee,
                timestamp=serializer.validated_data.get('timestamp'),
                record_type=serializer.validated_data.get('record_type'),
                source=serializer.validated_data.get('source', 'web'),
                location=serializer.validated_data.get('location', ''),
                device_id=serializer.validated_data.get('device_id', ''),
                ip_address=self._get_client_ip(request),
                user=request.user,
                metadata=serializer.validated_data.get('metadata', {})
            )
            
            # Serializar resposta
            response_serializer = TimeRecordSerializer(time_record)
            return Response(response_serializer.data, status=status.HTTP_201_CREATED)
            
        except ValidationError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {'error': f'Erro interno: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=False, methods=['post'])
    def quick_record(self, request):
        """Registro rápido de ponto (determina tipo automaticamente)"""
        try:
            # Determinar funcionário
            user_profile = getattr(request.user, 'profile', None)
            if not user_profile or not hasattr(user_profile, 'employee'):
                return Response(
                    {'error': 'Funcionário não encontrado para o usuário'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            employee = user_profile.employee
            service = TimeTrackingService()
            
            # Criar registro (tipo será determinado automaticamente)
            time_record = service.record_time(
                employee=employee,
                source='web',
                location=request.data.get('location', ''),
                ip_address=self._get_client_ip(request),
                user=request.user
            )
            
            serializer = TimeRecordSerializer(time_record)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=False, methods=['get'])
    def daily_summary(self, request):
        """Resumo diário de registros"""
        employee_id = request.query_params.get('employee_id')
        date_str = request.query_params.get('date', timezone.now().date().isoformat())
        
        try:
            target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            return Response(
                {'error': 'Formato de data inválido. Use YYYY-MM-DD'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Determinar funcionário
        if employee_id:
            try:
                employee = Employee.objects.get(id=employee_id)
            except Employee.DoesNotExist:
                return Response(
                    {'error': 'Funcionário não encontrado'},
                    status=status.HTTP_404_NOT_FOUND
                )
        else:
            user_profile = getattr(request.user, 'profile', None)
            if not user_profile or not hasattr(user_profile, 'employee'):
                return Response(
                    {'error': 'Funcionário não encontrado'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            employee = user_profile.employee
        
        # Buscar registros do dia
        records = TimeRecord.objects.filter(
            employee=employee,
            timestamp__date=target_date
        ).order_by('timestamp')
        
        # Buscar horas calculadas
        worked_hours = WorkedHours.objects.filter(
            employee=employee,
            date=target_date
        ).first()
        
        return Response({
            'employee': {
                'id': str(employee.id),
                'name': employee.full_name,
                'employee_code': employee.employee_code
            },
            'date': target_date,
            'records': TimeRecordSerializer(records, many=True).data,
            'worked_hours': WorkedHoursSerializer(worked_hours).data if worked_hours else None,
            'summary': {
                'total_records': records.count(),
                'is_complete': worked_hours.is_complete if worked_hours else False,
                'has_inconsistencies': worked_hours.has_inconsistencies if worked_hours else False
            }
        })
    
    def _get_client_ip(self, request):
        """Obtém o IP do cliente"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip


class WorkScheduleViewSet(viewsets.ModelViewSet):
    """ViewSet para jornadas de trabalho"""
    queryset = WorkSchedule.objects.all()
    serializer_class = WorkScheduleSerializer
    permission_classes = [permissions.IsAuthenticated]


class EmployeeScheduleViewSet(viewsets.ModelViewSet):
    """ViewSet para jornadas dos funcionários"""
    queryset = EmployeeSchedule.objects.all()
    serializer_class = EmployeeScheduleSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filtrar por funcionário se especificado
        employee_id = self.request.query_params.get('employee_id')
        if employee_id:
            queryset = queryset.filter(employee_id=employee_id)
        
        return queryset.select_related('employee', 'work_schedule')


class TimeReportAPIView(APIView):
    """API para geração de relatórios de ponto por período"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        """Gerar relatório de ponto por período"""
        # Validar filtros
        filter_serializer = TimeReportFilterSerializer(data=request.query_params)
        if not filter_serializer.is_valid():
            return Response(
                {'error': 'Filtros inválidos', 'details': filter_serializer.errors},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        filters = filter_serializer.validated_data
        
        # Definir período padrão se não fornecido
        if not filters.get('start_date'):
            filters['start_date'] = timezone.now().date().replace(day=1)
        
        if not filters.get('end_date'):
            filters['end_date'] = timezone.now().date()
        
        try:
            # Gerar relatório usando o novo serviço
            report_service = TimeReportService()
            report = report_service.generate_period_report(
                start_date=filters['start_date'],
                end_date=filters['end_date'],
                employee_id=filters.get('employee_id'),
                department=filters.get('department'),
                include_details=True
            )
            
            return Response(report, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response(
                {'error': f'Erro ao gerar relatório: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class DeviceSyncAPIView(APIView):
    """API para sincronização com dispositivos de ponto"""
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        """Sincronizar registros de dispositivo"""
        device_id = request.data.get('device_id')
        if not device_id:
            return Response(
                {'error': 'device_id é obrigatório'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        records_data = request.data.get('records', [])
        if not records_data:
            return Response(
                {'error': 'Lista de registros é obrigatória'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validar formato dos registros
        required_fields = ['employee_id', 'timestamp']
        for i, record in enumerate(records_data):
            for field in required_fields:
                if field not in record:
                    return Response(
                        {'error': f'Campo {field} obrigatório no registro {i}'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
        
        # Sincronizar usando o serviço
        service = TimeTrackingService()
        result = service.sync_with_device(device_id, records_data)
        
        return Response(result, status=status.HTTP_200_OK)


class EmployeeReportAPIView(APIView):
    """API para relatório detalhado de funcionário"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request, employee_id):
        """Gerar relatório detalhado de um funcionário"""
        # Validar parâmetros
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        
        if not start_date or not end_date:
            return Response(
                {'error': 'start_date e end_date são obrigatórios'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        except ValueError:
            return Response(
                {'error': 'Formato de data inválido. Use YYYY-MM-DD'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            report_service = TimeReportService()
            report = report_service.generate_employee_report(
                employee_id=employee_id,
                start_date=start_date,
                end_date=end_date
            )
            
            return Response(report, status=status.HTTP_200_OK)
            
        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {'error': f'Erro ao gerar relatório: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class DepartmentReportAPIView(APIView):
    """API para relatório por departamento"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request, department):
        """Gerar relatório por departamento"""
        # Validar parâmetros
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        
        if not start_date or not end_date:
            return Response(
                {'error': 'start_date e end_date são obrigatórios'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        except ValueError:
            return Response(
                {'error': 'Formato de data inválido. Use YYYY-MM-DD'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            report_service = TimeReportService()
            report = report_service.generate_department_report(
                department=department,
                start_date=start_date,
                end_date=end_date
            )
            
            return Response(report, status=status.HTTP_200_OK)
            
        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {'error': f'Erro ao gerar relatório: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class BankHoursReportAPIView(APIView):
    """API para relatório de banco de horas"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request, employee_id):
        """Gerar relatório de banco de horas"""
        # Validar parâmetros
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        
        if not start_date or not end_date:
            return Response(
                {'error': 'start_date e end_date são obrigatórios'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        except ValueError:
            return Response(
                {'error': 'Formato de data inválido. Use YYYY-MM-DD'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            report_service = TimeReportService()
            report = report_service.apply_bank_hours_rules(
                employee_id=employee_id,
                start_date=start_date,
                end_date=end_date
            )
            
            return Response(report, status=status.HTTP_200_OK)
            
        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {'error': f'Erro ao gerar relatório: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class InconsistenciesReportAPIView(APIView):
    """API para relatório de inconsistências"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        """Gerar relatório de inconsistências"""
        # Validar filtros
        filter_serializer = TimeReportFilterSerializer(data=request.query_params)
        if not filter_serializer.is_valid():
            return Response(
                {'error': 'Filtros inválidos', 'details': filter_serializer.errors},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        filters = filter_serializer.validated_data
        
        # Definir período padrão se não fornecido
        if not filters.get('start_date'):
            filters['start_date'] = timezone.now().date().replace(day=1)
        
        if not filters.get('end_date'):
            filters['end_date'] = timezone.now().date()
        
        try:
            report_service = TimeReportService()
            report = report_service.detect_inconsistencies(
                start_date=filters['start_date'],
                end_date=filters['end_date'],
                employee_id=filters.get('employee_id'),
                department=filters.get('department')
            )
            
            return Response(report, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response(
                {'error': f'Erro ao gerar relatório: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class WorkedHoursViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet para consulta de horas trabalhadas"""
    queryset = WorkedHours.objects.all()
    serializer_class = WorkedHoursSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filtrar por funcionário se não for admin/RH
        user_profile = getattr(self.request.user, 'profile', None)
        if user_profile and user_profile.profile_type == 'colaborador':
            if hasattr(user_profile, 'employee'):
                queryset = queryset.filter(employee=user_profile.employee)
            else:
                queryset = queryset.none()
        
        # Aplicar filtros
        employee_id = self.request.query_params.get('employee_id')
        if employee_id:
            queryset = queryset.filter(employee_id=employee_id)
        
        start_date = self.request.query_params.get('start_date')
        if start_date:
            try:
                start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
                queryset = queryset.filter(date__gte=start_date)
            except ValueError:
                pass
        
        end_date = self.request.query_params.get('end_date')
        if end_date:
            try:
                end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
                queryset = queryset.filter(date__lte=end_date)
            except ValueError:
                pass
        
        return queryset.select_related('employee').order_by('-date')
    
    @action(detail=False, methods=['post'])
    def recalculate(self, request):
        """Recalcular horas trabalhadas para um período"""
        employee_id = request.data.get('employee_id')
        start_date = request.data.get('start_date')
        end_date = request.data.get('end_date')
        
        if not all([employee_id, start_date, end_date]):
            return Response(
                {'error': 'employee_id, start_date e end_date são obrigatórios'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            employee = Employee.objects.get(id=employee_id)
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        except (Employee.DoesNotExist, ValueError) as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Recalcular para cada dia do período
        service = TimeTrackingService()
        recalculated_days = []
        
        current_date = start_date
        while current_date <= end_date:
            worked_hours = service.calculate_daily_hours(employee, current_date)
            recalculated_days.append({
                'date': current_date,
                'total_hours': float(worked_hours.total_hours),
                'regular_hours': float(worked_hours.regular_hours),
                'overtime_hours': float(worked_hours.overtime_hours)
            })
            current_date += timedelta(days=1)
        
        return Response({
            'message': f'Horas recalculadas para {len(recalculated_days)} dias',
            'employee': {
                'id': str(employee.id),
                'name': employee.full_name
            },
            'period': {
                'start_date': start_date,
                'end_date': end_date
            },
            'recalculated_days': recalculated_days
        })


# ===== VIEWS PARA INTEGRAÇÃO COM DISPOSITIVOS =====

class DeviceViewSet(viewsets.ModelViewSet):
    """ViewSet para gerenciamento de dispositivos"""
    queryset = Device.objects.all()
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        # TODO: Criar serializers específicos para dispositivos
        from rest_framework import serializers
        
        class DeviceSerializer(serializers.ModelSerializer):
            class Meta:
                model = Device
                fields = '__all__'
        
        return DeviceSerializer
    
    @action(detail=True, methods=['post'])
    def test_connection(self, request, pk=None):
        """Testa conexão com o dispositivo"""
        device = self.get_object()
        
        try:
            integration_service = DeviceIntegrationService()
            result = integration_service.test_device_connection(device)
            
            return Response(result, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response(
                {'error': f'Erro ao testar conexão: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=True, methods=['post'])
    def sync_records(self, request, pk=None):
        """Sincroniza registros do dispositivo"""
        device = self.get_object()
        
        # Parâmetros opcionais
        start_time_str = request.data.get('start_time')
        end_time_str = request.data.get('end_time')
        
        start_time = None
        end_time = None
        
        if start_time_str:
            try:
                start_time = datetime.fromisoformat(start_time_str.replace('Z', '+00:00'))
            except ValueError:
                return Response(
                    {'error': 'Formato de start_time inválido. Use ISO 8601'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        if end_time_str:
            try:
                end_time = datetime.fromisoformat(end_time_str.replace('Z', '+00:00'))
            except ValueError:
                return Response(
                    {'error': 'Formato de end_time inválido. Use ISO 8601'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        try:
            integration_service = DeviceIntegrationService()
            sync_log = integration_service.sync_device_records(device, start_time, end_time)
            
            return Response({
                'sync_id': str(sync_log.id),
                'status': sync_log.status,
                'records_received': sync_log.records_received,
                'records_processed': sync_log.records_processed,
                'records_failed': sync_log.records_failed,
                'duration_seconds': sync_log.duration_seconds,
                'error_message': sync_log.error_message
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response(
                {'error': f'Erro na sincronização: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=True, methods=['post'])
    def sync_employee(self, request, pk=None):
        """Sincroniza funcionário para o dispositivo"""
        device = self.get_object()
        employee_id = request.data.get('employee_id')
        
        if not employee_id:
            return Response(
                {'error': 'employee_id é obrigatório'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            employee = Employee.objects.get(id=employee_id)
        except Employee.DoesNotExist:
            return Response(
                {'error': 'Funcionário não encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        try:
            integration_service = DeviceIntegrationService()
            success = integration_service.sync_employee_to_device(device, employee)
            
            if success:
                return Response({
                    'message': f'Funcionário {employee.full_name} sincronizado com sucesso',
                    'employee_id': str(employee.id),
                    'device_id': device.device_id
                }, status=status.HTTP_200_OK)
            else:
                return Response(
                    {'error': 'Falha na sincronização do funcionário'},
                    status=status.HTTP_400_BAD_REQUEST
                )
                
        except Exception as e:
            return Response(
                {'error': f'Erro na sincronização: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=True, methods=['delete'])
    def remove_employee(self, request, pk=None):
        """Remove funcionário do dispositivo"""
        device = self.get_object()
        employee_id = request.data.get('employee_id')
        
        if not employee_id:
            return Response(
                {'error': 'employee_id é obrigatório'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            employee = Employee.objects.get(id=employee_id)
        except Employee.DoesNotExist:
            return Response(
                {'error': 'Funcionário não encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        try:
            integration_service = DeviceIntegrationService()
            success = integration_service.remove_employee_from_device(device, employee)
            
            if success:
                return Response({
                    'message': f'Funcionário {employee.full_name} removido com sucesso',
                    'employee_id': str(employee.id),
                    'device_id': device.device_id
                }, status=status.HTTP_200_OK)
            else:
                return Response(
                    {'error': 'Falha na remoção do funcionário'},
                    status=status.HTTP_400_BAD_REQUEST
                )
                
        except Exception as e:
            return Response(
                {'error': f'Erro na remoção: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=False, methods=['post'])
    def sync_all(self, request):
        """Sincroniza todos os dispositivos ativos"""
        try:
            integration_service = DeviceIntegrationService()
            sync_logs = integration_service.sync_all_active_devices()
            
            summary = {
                'total_devices': len(sync_logs),
                'successful_syncs': len([log for log in sync_logs if log.status == 'success']),
                'partial_syncs': len([log for log in sync_logs if log.status == 'partial']),
                'failed_syncs': len([log for log in sync_logs if log.status == 'failed']),
                'total_records_processed': sum(log.records_processed for log in sync_logs),
                'sync_details': [
                    {
                        'device_id': log.device.device_id,
                        'device_name': log.device.name,
                        'status': log.status,
                        'records_processed': log.records_processed,
                        'records_failed': log.records_failed,
                        'duration_seconds': log.duration_seconds
                    }
                    for log in sync_logs
                ]
            }
            
            return Response(summary, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response(
                {'error': f'Erro na sincronização geral: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class DeviceEmployeeViewSet(viewsets.ModelViewSet):
    """ViewSet para gerenciamento de funcionários nos dispositivos"""
    queryset = DeviceEmployee.objects.all()
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        # TODO: Criar serializer específico
        from rest_framework import serializers
        
        class DeviceEmployeeSerializer(serializers.ModelSerializer):
            employee_name = serializers.CharField(source='employee.full_name', read_only=True)
            device_name = serializers.CharField(source='device.name', read_only=True)
            
            class Meta:
                model = DeviceEmployee
                fields = '__all__'
        
        return DeviceEmployeeSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filtros
        device_id = self.request.query_params.get('device_id')
        if device_id:
            queryset = queryset.filter(device_id=device_id)
        
        employee_id = self.request.query_params.get('employee_id')
        if employee_id:
            queryset = queryset.filter(employee_id=employee_id)
        
        is_active = self.request.query_params.get('is_active')
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')
        
        return queryset.select_related('device', 'employee')


class DeviceSyncLogViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet para consulta de logs de sincronização"""
    queryset = DeviceSyncLog.objects.all()
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        # TODO: Criar serializer específico
        from rest_framework import serializers
        
        class DeviceSyncLogSerializer(serializers.ModelSerializer):
            device_name = serializers.CharField(source='device.name', read_only=True)
            
            class Meta:
                model = DeviceSyncLog
                fields = '__all__'
        
        return DeviceSyncLogSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filtros
        device_id = self.request.query_params.get('device_id')
        if device_id:
            queryset = queryset.filter(device_id=device_id)
        
        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        sync_type = self.request.query_params.get('sync_type')
        if sync_type:
            queryset = queryset.filter(sync_type=sync_type)
        
        # Filtro por data
        start_date = self.request.query_params.get('start_date')
        if start_date:
            try:
                start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
                queryset = queryset.filter(started_at__date__gte=start_date)
            except ValueError:
                pass
        
        end_date = self.request.query_params.get('end_date')
        if end_date:
            try:
                end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
                queryset = queryset.filter(started_at__date__lte=end_date)
            except ValueError:
                pass
        
        return queryset.select_related('device').order_by('-started_at')


class DeviceMonitoringAPIView(APIView):
    """API para monitoramento de dispositivos"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        """Retorna status de monitoramento de todos os dispositivos"""
        try:
            monitoring_service = DeviceMonitoringService()
            summary = monitoring_service.get_devices_summary()
            
            return Response(summary, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response(
                {'error': f'Erro no monitoramento: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class DeviceHealthAPIView(APIView):
    """API para verificação de saúde de dispositivo específico"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request, device_id):
        """Retorna status de saúde de um dispositivo específico"""
        try:
            device = Device.objects.get(device_id=device_id)
        except Device.DoesNotExist:
            return Response(
                {'error': 'Dispositivo não encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        try:
            monitoring_service = DeviceMonitoringService()
            health_status = monitoring_service.check_device_health(device)
            
            return Response(health_status, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response(
                {'error': f'Erro na verificação de saúde: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class OfflineRecordsAPIView(APIView):
    """API para gerenciamento de registros offline"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        """Lista registros offline pendentes"""
        device_id = request.query_params.get('device_id')
        status_filter = request.query_params.get('status', 'pending')
        
        queryset = OfflineRecord.objects.filter(status=status_filter)
        
        if device_id:
            queryset = queryset.filter(device__device_id=device_id)
        
        # TODO: Criar serializer específico
        from rest_framework import serializers
        
        class OfflineRecordSerializer(serializers.ModelSerializer):
            device_name = serializers.CharField(source='device.name', read_only=True)
            
            class Meta:
                model = OfflineRecord
                fields = '__all__'
        
        serializer = OfflineRecordSerializer(queryset.order_by('-created_at')[:100], many=True)
        
        return Response({
            'total_pending': OfflineRecord.objects.filter(status='pending').count(),
            'records': serializer.data
        }, status=status.HTTP_200_OK)
    
    def post(self, request):
        """Processa registros offline pendentes"""
        device_id = request.data.get('device_id')
        
        try:
            device = None
            if device_id:
                device = Device.objects.get(device_id=device_id)
            
            fallback_service = DeviceFallbackService()
            results = fallback_service.process_offline_records(device)
            
            return Response({
                'message': 'Processamento de registros offline concluído',
                'results': results
            }, status=status.HTTP_200_OK)
            
        except Device.DoesNotExist:
            return Response(
                {'error': 'Dispositivo não encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {'error': f'Erro no processamento: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def delete(self, request):
        """Remove registros offline antigos"""
        days = int(request.query_params.get('days', 30))
        
        try:
            fallback_service = DeviceFallbackService()
            deleted_count = fallback_service.cleanup_old_offline_records(days)
            
            return Response({
                'message': f'Removidos {deleted_count} registros offline antigos',
                'deleted_count': deleted_count
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response(
                {'error': f'Erro na limpeza: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class DeviceHeartbeatAPIView(APIView):
    """API para receber heartbeats dos dispositivos"""
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        """Recebe heartbeat de um dispositivo"""
        device_id = request.data.get('device_id')
        
        if not device_id:
            return Response(
                {'error': 'device_id é obrigatório'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            device = Device.objects.get(device_id=device_id)
            device.update_heartbeat()
            
            # Atualizar informações se fornecidas
            if 'firmware_version' in request.data:
                device.firmware_version = request.data['firmware_version']
                device.save(update_fields=['firmware_version'])
            
            return Response({
                'message': 'Heartbeat recebido',
                'device_id': device_id,
                'timestamp': timezone.now().isoformat(),
                'next_heartbeat': (timezone.now() + timedelta(seconds=device.sync_interval)).isoformat()
            }, status=status.HTTP_200_OK)
            
        except Device.DoesNotExist:
            return Response(
                {'error': 'Dispositivo não encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {'error': f'Erro no heartbeat: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class DeviceRecordsAPIView(APIView):
    """API para receber registros diretamente dos dispositivos"""
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        """Recebe registros de ponto de um dispositivo"""
        device_id = request.data.get('device_id')
        records = request.data.get('records', [])
        
        if not device_id:
            return Response(
                {'error': 'device_id é obrigatório'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if not records:
            return Response(
                {'error': 'Lista de registros é obrigatória'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            device = Device.objects.get(device_id=device_id)
            integration_service = DeviceIntegrationService()
            
            results = {
                'processed': 0,
                'failed': 0,
                'duplicates': 0,
                'details': []
            }
            
            for record_data in records:
                try:
                    # Verificar campos obrigatórios
                    required_fields = ['user_id', 'timestamp']
                    for field in required_fields:
                        if field not in record_data:
                            raise ValueError(f'Campo {field} é obrigatório')
                    
                    # Processar registro
                    success = integration_service._process_device_record(device, record_data)
                    
                    if success:
                        results['processed'] += 1
                        results['details'].append({
                            'user_id': record_data['user_id'],
                            'timestamp': record_data['timestamp'],
                            'status': 'success'
                        })
                    else:
                        results['failed'] += 1
                        results['details'].append({
                            'user_id': record_data['user_id'],
                            'timestamp': record_data['timestamp'],
                            'status': 'failed',
                            'error': 'Falha no processamento'
                        })
                
                except Exception as e:
                    results['failed'] += 1
                    results['details'].append({
                        'user_id': record_data.get('user_id', 'unknown'),
                        'timestamp': record_data.get('timestamp', 'unknown'),
                        'status': 'error',
                        'error': str(e)
                    })
            
            # Atualizar heartbeat do dispositivo
            device.update_heartbeat()
            
            return Response({
                'message': 'Registros processados',
                'device_id': device_id,
                'results': results
            }, status=status.HTTP_200_OK)
            
        except Device.DoesNotExist:
            return Response(
                {'error': 'Dispositivo não encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {'error': f'Erro no processamento: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class OfflineTimecardView(APIView):
    """View para interface de registro de ponto offline"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        """Renderizar interface offline de registro de ponto"""
        from django.shortcuts import render
        
        context = {
            'employee': getattr(request.user.profile, 'employee', None) if hasattr(request.user, 'profile') else None,
            'current_time': timezone.now(),
        }
        
        return render(request, 'controle_ponto/offline_timecard.html', context)


class OfflineRecordsAPIView(APIView):
    """API para gerenciar registros offline"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        """Obter registros offline do usuário"""
        employee_id = request.query_params.get('employee_id')
        
        # Determinar funcionário
        if employee_id:
            try:
                employee = Employee.objects.get(id=employee_id)
            except Employee.DoesNotExist:
                return Response(
                    {'error': 'Funcionário não encontrado'},
                    status=status.HTTP_404_NOT_FOUND
                )
        else:
            user_profile = getattr(request.user, 'profile', None)
            if not user_profile or not hasattr(user_profile, 'employee'):
                return Response(
                    {'error': 'Funcionário não encontrado'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            employee = user_profile.employee
        
        # Buscar registros offline armazenados (simulação)
        # Em uma implementação real, isso viria do IndexedDB via JavaScript
        offline_records = []
        
        return Response({
            'employee': {
                'id': str(employee.id),
                'name': employee.full_name,
                'employee_code': employee.employee_code
            },
            'offline_records': offline_records,
            'count': len(offline_records)
        })
    
    def post(self, request):
        """Processar sincronização de registros offline"""
        records_data = request.data.get('records', [])
        
        if not records_data:
            return Response(
                {'error': 'Lista de registros é obrigatória'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        processed_records = []
        failed_records = []
        
        for record_data in records_data:
            try:
                # Validar dados do registro
                required_fields = ['timestamp', 'record_type']
                for field in required_fields:
                    if field not in record_data:
                        raise ValidationError(f'Campo {field} é obrigatório')
                
                # Determinar funcionário
                employee_id = record_data.get('employee_id')
                if employee_id:
                    employee = Employee.objects.get(id=employee_id)
                else:
                    user_profile = getattr(request.user, 'profile', None)
                    if not user_profile or not hasattr(user_profile, 'employee'):
                        raise ValidationError('Funcionário não encontrado')
                    employee = user_profile.employee
                
                # Criar registro usando o serviço
                service = TimeTrackingService()
                time_record = service.record_time(
                    employee=employee,
                    timestamp=record_data.get('timestamp'),
                    record_type=record_data.get('record_type'),
                    source='offline',
                    location=record_data.get('location', ''),
                    device_id=record_data.get('device_id', ''),
                    ip_address=self._get_client_ip(request),
                    user=request.user,
                    metadata=record_data.get('metadata', {})
                )
                
                processed_records.append({
                    'offline_id': record_data.get('id'),
                    'server_id': str(time_record.id),
                    'status': 'success'
                })
                
            except (ValidationError, Employee.DoesNotExist) as e:
                failed_records.append({
                    'offline_id': record_data.get('id'),
                    'error': str(e),
                    'status': 'failed'
                })
            except Exception as e:
                failed_records.append({
                    'offline_id': record_data.get('id'),
                    'error': f'Erro interno: {str(e)}',
                    'status': 'failed'
                })
        
        return Response({
            'processed': len(processed_records),
            'failed': len(failed_records),
            'processed_records': processed_records,
            'failed_records': failed_records
        })
    
    def _get_client_ip(self, request):
        """Obtém o IP do cliente"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip


class ConnectivityTestAPIView(APIView):
    """API para testar conectividade"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        """Endpoint simples para testar conectividade"""
        return Response({
            'status': 'online',
            'timestamp': timezone.now().isoformat(),
            'server_time': timezone.now().strftime('%H:%M:%S'),
            'message': 'Conexão estabelecida com sucesso'
        })
    
    def post(self, request):
        """Teste de conectividade com dados"""
        test_data = request.data.get('test_data', {})
        
        return Response({
            'status': 'online',
            'timestamp': timezone.now().isoformat(),
            'received_data': test_data,
            'echo': f"Dados recebidos: {len(str(test_data))} caracteres"
        })