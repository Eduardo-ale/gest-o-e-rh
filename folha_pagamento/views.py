from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
import json
from datetime import datetime

from .models import PayrollPeriod, PayrollCalculation, SalaryComponent, Payslip
from .services import PayrollService
from .serializers import (
    PayrollPeriodSerializer, PayrollCalculationSerializer,
    SalaryComponentSerializer, PayslipSerializer
)
from .retry_service import RetryService, RetryableTask
from authentication.decorators import require_permission
from authentication.models import AuditLog


class PayrollPeriodViewSet(viewsets.ModelViewSet):
    """ViewSet para períodos de folha de pagamento"""
    queryset = PayrollPeriod.objects.all()
    serializer_class = PayrollPeriodSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        queryset = PayrollPeriod.objects.all()
        
        # Filtros
        year = self.request.query_params.get('year')
        month = self.request.query_params.get('month')
        status_filter = self.request.query_params.get('status')
        
        if year:
            queryset = queryset.filter(reference_year=year)
        if month:
            queryset = queryset.filter(reference_month=month)
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        return queryset.order_by('-reference_year', '-reference_month')
    
    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)
        
        # Log da ação
        AuditLog.log_action(
            user=self.request.user,
            action='create',
            obj=serializer.instance,
            request=self.request
        )
    
    @action(detail=True, methods=['post'])
    def calculate(self, request, pk=None):
        """Calcula a folha de pagamento para o período"""
        period = self.get_object()
        
        try:
            service = PayrollService()
            employee_ids = request.data.get('employee_ids')
            
            calculations = service.calculate_payroll(
                period=period,
                employee_ids=employee_ids,
                user=request.user
            )
            
            return Response({
                'message': f'Folha calculada para {len(calculations)} funcionários',
                'calculations_count': len(calculations),
                'errors_count': sum(1 for calc in calculations if calc.status == 'erro')
            })
        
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
    
    @action(detail=True, methods=['get'])
    def export_esocial(self, request, pk=None):
        """Exporta dados para eSocial"""
        period = self.get_object()
        format_type = request.query_params.get('format', 'json')
        use_retry = request.query_params.get('use_retry', 'true').lower() == 'true'
        
        try:
            service = PayrollService()
            export_data = service.export_to_esocial(
                period=period,
                format_type=format_type,
                use_retry=use_retry,
                user=request.user
            )
            
            # Define content type baseado no formato
            if format_type.lower() == 'xml':
                content_type = 'application/xml'
                file_extension = 'xml'
            else:
                content_type = 'application/json'
                file_extension = 'json'
            
            response = HttpResponse(
                export_data,
                content_type=content_type
            )
            response['Content-Disposition'] = f'attachment; filename="esocial_{period.reference_year}_{period.reference_month:02d}.{file_extension}"'
            
            # Log da ação
            AuditLog.log_action(
                user=request.user,
                action='export',
                obj=period,
                changes={'export_type': 'esocial', 'format': format_type},
                request=request
            )
            
            return response
        
        except ValidationError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {'error': f'Erro na exportação eSocial: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=True, methods=['get'])
    def accounting_report(self, request, pk=None):
        """Gera relatório contábil"""
        period = self.get_object()
        format_type = request.query_params.get('format', 'json')
        use_retry = request.query_params.get('use_retry', 'true').lower() == 'true'
        
        try:
            service = PayrollService()
            report_data = service.generate_accounting_report(
                period=period,
                format_type=format_type,
                use_retry=use_retry,
                user=request.user
            )
            
            # Define content type baseado no formato
            content_types = {
                'json': 'application/json',
                'csv': 'text/csv',
                'excel': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            }
            
            content_type = content_types.get(format_type.lower(), 'application/json')
            file_extension = format_type.lower()
            
            response = HttpResponse(
                report_data,
                content_type=content_type
            )
            response['Content-Disposition'] = f'attachment; filename="relatorio_contabil_{period.reference_year}_{period.reference_month:02d}.{file_extension}"'
            
            # Log da ação
            AuditLog.log_action(
                user=request.user,
                action='export',
                obj=period,
                changes={'export_type': 'accounting', 'format': format_type},
                request=request
            )
            
            return response
        
        except ValidationError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {'error': f'Erro na geração do relatório: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=True, methods=['post'])
    def validate_esocial_data(self, request, pk=None):
        """Valida dados para exportação eSocial"""
        period = self.get_object()
        
        try:
            from .esocial_service import ESocialExportService
            
            service = ESocialExportService()
            service._validate_period_data(period)
            
            validation_errors = service.get_validation_errors()
            
            if validation_errors:
                return Response({
                    'valid': False,
                    'errors': validation_errors,
                    'message': f'Encontrados {len(validation_errors)} erros de validação'
                })
            else:
                return Response({
                    'valid': True,
                    'message': 'Dados válidos para exportação eSocial'
                })
        
        except Exception as e:
            return Response(
                {'error': f'Erro na validação: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=False, methods=['get'])
    def retry_tasks(self, request):
        """Lista tarefas de retry relacionadas à folha"""
        try:
            from .retry_service import RetryService, RetryableTask
            
            # Filtros
            task_type = request.query_params.get('task_type')
            status_filter = request.query_params.get('status')
            
            queryset = RetryableTask.objects.filter(
                task_type__in=['esocial_export', 'accounting_report', 'payslip_generation']
            )
            
            if task_type:
                queryset = queryset.filter(task_type=task_type)
            if status_filter:
                queryset = queryset.filter(status=status_filter)
            
            tasks = []
            for task in queryset.order_by('-created_at')[:50]:  # Últimas 50 tarefas
                retry_service = RetryService()
                task_status = retry_service.get_task_status(str(task.id))
                tasks.append(task_status)
            
            return Response({
                'tasks': tasks,
                'total': queryset.count()
            })
        
        except Exception as e:
            return Response(
                {'error': f'Erro ao listar tarefas: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=False, methods=['post'])
    def execute_pending_tasks(self, request):
        """Executa tarefas pendentes"""
        try:
            from .retry_service import RetryService
            
            retry_service = RetryService()
            results = retry_service.execute_pending_tasks()
            
            return Response({
                'message': 'Execução de tarefas concluída',
                'results': results
            })
        
        except Exception as e:
            return Response(
                {'error': f'Erro na execução das tarefas: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class PayrollCalculationViewSet(viewsets.ModelViewSet):
    """ViewSet para cálculos de folha"""
    queryset = PayrollCalculation.objects.all()
    serializer_class = PayrollCalculationSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        queryset = PayrollCalculation.objects.select_related(
            'period', 'employee', 'calculated_by'
        ).prefetch_related('items__component')
        
        # Filtros
        period_id = self.request.query_params.get('period')
        employee_id = self.request.query_params.get('employee')
        status_filter = self.request.query_params.get('status')
        
        if period_id:
            queryset = queryset.filter(period_id=period_id)
        if employee_id:
            queryset = queryset.filter(employee_id=employee_id)
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        return queryset.order_by('employee__full_name')
    
    @action(detail=True, methods=['post'])
    def generate_payslip(self, request, pk=None):
        """Gera contracheque para o cálculo"""
        calculation = self.get_object()
        
        try:
            service = PayrollService()
            payslip = service.generate_payslip(calculation, request.user)
            
            return Response({
                'message': 'Contracheque gerado com sucesso',
                'payslip_id': str(payslip.id),
                'payslip_number': payslip.payslip_number
            })
        
        except ValidationError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        """Aprova o cálculo"""
        calculation = self.get_object()
        
        if calculation.status != 'calculado':
            return Response(
                {'error': 'Apenas cálculos finalizados podem ser aprovados'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        calculation.status = 'aprovado'
        calculation.save()
        
        # Log da ação
        AuditLog.log_action(
            user=request.user,
            action='update',
            obj=calculation,
            changes={'status': 'aprovado'},
            request=request
        )
        
        return Response({'message': 'Cálculo aprovado com sucesso'})


class SalaryComponentViewSet(viewsets.ModelViewSet):
    """ViewSet para componentes salariais"""
    queryset = SalaryComponent.objects.all()
    serializer_class = SalaryComponentSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        queryset = SalaryComponent.objects.all()
        
        # Filtros
        component_type = self.request.query_params.get('type')
        is_active = self.request.query_params.get('is_active')
        
        if component_type:
            queryset = queryset.filter(type=component_type)
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')
        
        return queryset.order_by('order', 'name')
    
    def perform_create(self, serializer):
        serializer.save()
        
        # Log da ação
        AuditLog.log_action(
            user=self.request.user,
            action='create',
            obj=serializer.instance,
            request=self.request
        )
    
    def perform_update(self, serializer):
        old_instance = self.get_object()
        serializer.save()
        
        # Log da ação
        AuditLog.log_action(
            user=self.request.user,
            action='update',
            obj=serializer.instance,
            changes={'updated_fields': list(serializer.validated_data.keys())},
            request=self.request
        )


class PayslipViewSet(viewsets.ModelViewSet):
    """ViewSet para contracheques"""
    queryset = Payslip.objects.all()
    serializer_class = PayslipSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        queryset = Payslip.objects.select_related(
            'calculation__period',
            'calculation__employee',
            'generated_by'
        )
        
        # Filtros
        period_id = self.request.query_params.get('period')
        employee_id = self.request.query_params.get('employee')
        
        if period_id:
            queryset = queryset.filter(calculation__period_id=period_id)
        if employee_id:
            queryset = queryset.filter(calculation__employee_id=employee_id)
        
        return queryset.order_by('-generated_at')
    
    @action(detail=True, methods=['post'])
    def send_to_employee(self, request, pk=None):
        """Envia contracheque para o funcionário"""
        payslip = self.get_object()
        
        # TODO: Implementar envio por email
        payslip.sent_to_employee = True
        payslip.sent_at = timezone.now()
        payslip.save()
        
        # Log da ação
        AuditLog.log_action(
            user=request.user,
            action='update',
            obj=payslip,
            changes={'sent_to_employee': True},
            request=request
        )
        
        return Response({'message': 'Contracheque enviado com sucesso'})


class RetryTaskViewSet(viewsets.ModelViewSet):
    """ViewSet para gerenciar tarefas de retry"""
    queryset = RetryableTask.objects.all()
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        queryset = RetryableTask.objects.filter(
            task_type__in=['esocial_export', 'accounting_report', 'payslip_generation']
        )
        
        # Filtros
        task_type = self.request.query_params.get('task_type')
        status_filter = self.request.query_params.get('status')
        
        if task_type:
            queryset = queryset.filter(task_type=task_type)
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        return queryset.order_by('-created_at')
    
    def list(self, request, *args, **kwargs):
        """Lista tarefas com informações detalhadas"""
        queryset = self.get_queryset()
        
        tasks = []
        retry_service = RetryService()
        
        for task in queryset[:50]:  # Limita a 50 tarefas
            try:
                task_status = retry_service.get_task_status(str(task.id))
                tasks.append(task_status)
            except Exception:
                # Se houver erro ao obter status, inclui dados básicos
                tasks.append({
                    'id': str(task.id),
                    'name': task.task_name,
                    'type': task.task_type,
                    'status': task.status,
                    'created_at': task.created_at.isoformat(),
                    'error': 'Erro ao obter detalhes'
                })
        
        return Response({
            'results': tasks,
            'count': queryset.count()
        })
    
    @action(detail=True, methods=['post'])
    def execute(self, request, pk=None):
        """Executa uma tarefa específica"""
        try:
            task = self.get_object()
            retry_service = RetryService()
            
            if not task.can_retry():
                return Response(
                    {'error': 'Tarefa não pode ser executada'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            success = retry_service.execute_task(task)
            
            if success:
                return Response({'message': 'Tarefa executada com sucesso'})
            else:
                return Response(
                    {'error': 'Falha na execução da tarefa'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        except Exception as e:
            return Response(
                {'error': f'Erro na execução: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Cancela uma tarefa"""
        try:
            task = self.get_object()
            retry_service = RetryService()
            
            success = retry_service.cancel_task(str(task.id))
            
            if success:
                return Response({'message': 'Tarefa cancelada com sucesso'})
            else:
                return Response(
                    {'error': 'Não foi possível cancelar a tarefa'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        except Exception as e:
            return Response(
                {'error': f'Erro ao cancelar: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=False, methods=['post'])
    def execute_all_pending(self, request):
        """Executa todas as tarefas pendentes"""
        try:
            retry_service = RetryService()
            results = retry_service.execute_pending_tasks()
            
            return Response({
                'message': 'Execução de tarefas concluída',
                'results': results
            })
        
        except Exception as e:
            return Response(
                {'error': f'Erro na execução das tarefas: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=False, methods=['post'])
    def cleanup_old_tasks(self, request):
        """Remove tarefas antigas"""
        try:
            days = int(request.data.get('days', 30))
            retry_service = RetryService()
            
            count = retry_service.cleanup_old_tasks(days)
            
            return Response({
                'message': f'{count} tarefas antigas removidas',
                'removed_count': count
            })
        
        except Exception as e:
            return Response(
                {'error': f'Erro na limpeza: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


# Views funcionais para compatibilidade
@login_required
@require_permission('folha_pagamento.view_payrollperiod')
def payroll_dashboard(request):
    """Dashboard da folha de pagamento"""
    current_year = timezone.now().year
    current_month = timezone.now().month
    
    # Período atual
    try:
        current_period = PayrollPeriod.objects.get(
            reference_year=current_year,
            reference_month=current_month
        )
    except PayrollPeriod.DoesNotExist:
        current_period = None
    
    # Estatísticas
    total_periods = PayrollPeriod.objects.count()
    open_periods = PayrollPeriod.objects.filter(status='aberto').count()
    
    context = {
        'current_period': current_period,
        'total_periods': total_periods,
        'open_periods': open_periods,
        'current_year': current_year,
        'current_month': current_month,
    }
    
    return render(request, 'folha_pagamento/dashboard.html', context)


@login_required
@require_permission('folha_pagamento.view_payrollcalculation')
def calculation_detail(request, calculation_id):
    """Detalhes de um cálculo de folha"""
    calculation = get_object_or_404(
        PayrollCalculation.objects.select_related(
            'period', 'employee', 'calculated_by'
        ).prefetch_related('items__component'),
        id=calculation_id
    )
    
    context = {
        'calculation': calculation,
        'items': calculation.items.all().order_by('component__order')
    }
    
    return render(request, 'folha_pagamento/calculation_detail.html', context)
