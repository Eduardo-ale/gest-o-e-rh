from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.db.models import Q
from datetime import date, timedelta
from authentication.models import Employee
from authentication.decorators import require_permission
from .models import (
    VacationPeriod, VacationRequest, VacationApproval, 
    CollectiveVacation, VacationNotification, VacationDocument
)
from .services import VacationService
from .calculators import VacationCalculator
from .serializers import (
    VacationPeriodSerializer, VacationRequestSerializer, 
    VacationApprovalSerializer, CollectiveVacationSerializer,
    VacationNotificationSerializer
)
from .document_generator import (
    generate_vacation_notice_response,
    generate_vacation_receipt_response,
    generate_vacation_communication_response,
    generate_vacation_bundle_response
)
from .document_storage import document_storage


class VacationPeriodViewSet(viewsets.ModelViewSet):
    """ViewSet para períodos de férias"""
    serializer_class = VacationPeriodSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        queryset = VacationPeriod.objects.all()
        
        # Filtrar por funcionário se especificado
        employee_id = self.request.query_params.get('employee_id')
        if employee_id:
            queryset = queryset.filter(employee_id=employee_id)
        
        # Filtrar por status
        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        return queryset.order_by('-reference_date')

    @action(detail=False, methods=['post'])
    @require_permission('gestao_ferias.add_vacationperiod')
    def create_periods_for_employee(self, request):
        """Cria períodos aquisitivos para um funcionário"""
        employee_id = request.data.get('employee_id')
        employee = get_object_or_404(Employee, id=employee_id)
        
        periods = VacationCalculator.create_vacation_periods_for_employee(employee)
        serializer = self.get_serializer(periods, many=True)
        
        return Response({
            'message': f'{len(periods)} períodos criados para {employee.full_name}',
            'periods': serializer.data
        }, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['get'])
    def expiring_soon(self, request):
        """Lista períodos próximos do vencimento"""
        days_ahead = int(request.query_params.get('days', 90))
        limit_date = timezone.now().date() + timedelta(days=days_ahead)
        
        queryset = VacationPeriod.objects.filter(
            expiry_date__lte=limit_date,
            expiry_date__gt=timezone.now().date(),
            status__in=['ativo', 'parcial'],
            days_remaining__gt=0
        ).order_by('expiry_date')
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)


class VacationRequestViewSet(viewsets.ModelViewSet):
    """ViewSet para solicitações de férias"""
    serializer_class = VacationRequestSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        queryset = VacationRequest.objects.all()
        
        # Filtrar por funcionário se especificado
        employee_id = self.request.query_params.get('employee_id')
        if employee_id:
            queryset = queryset.filter(employee_id=employee_id)
        
        # Filtrar por status
        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        # Filtrar por período
        start_date = self.request.query_params.get('start_date')
        end_date = self.request.query_params.get('end_date')
        if start_date and end_date:
            queryset = queryset.filter(
                start_date__gte=start_date,
                end_date__lte=end_date
            )
        
        return queryset.order_by('-created_at')

    def create(self, request, *args, **kwargs):
        """Cria nova solicitação de férias"""
        try:
            vacation_request = VacationService.create_vacation_request(
                employee_id=request.data.get('employee_id'),
                start_date=request.data.get('start_date'),
                days_requested=request.data.get('days_requested'),
                request_type=request.data.get('request_type', 'individual'),
                reason=request.data.get('reason', ''),
                advance_payment=request.data.get('advance_payment', False),
                created_by=request.user
            )
            
            serializer = self.get_serializer(vacation_request)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            return Response(
                {'error': str(e)}, 
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['post'])
    @require_permission('gestao_ferias.change_vacationrequest')
    def approve(self, request, pk=None):
        """Aprova solicitação de férias"""
        vacation_request = self.get_object()
        
        try:
            approval = VacationService.approve_vacation_request(
                vacation_request=vacation_request,
                approved_by=request.user,
                comments=request.data.get('comments', ''),
                approved_start_date=request.data.get('approved_start_date'),
                approved_end_date=request.data.get('approved_end_date'),
                approved_days=request.data.get('approved_days')
            )
            
            serializer = VacationApprovalSerializer(approval)
            return Response(serializer.data, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response(
                {'error': str(e)}, 
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['post'])
    @require_permission('gestao_ferias.change_vacationrequest')
    def reject(self, request, pk=None):
        """Rejeita solicitação de férias"""
        vacation_request = self.get_object()
        
        try:
            rejection = VacationService.reject_vacation_request(
                vacation_request=vacation_request,
                rejected_by=request.user,
                comments=request.data.get('comments', '')
            )
            
            serializer = VacationApprovalSerializer(rejection)
            return Response(serializer.data, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response(
                {'error': str(e)}, 
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['post'])
    @require_permission('gestao_ferias.change_vacationrequest')
    def cancel(self, request, pk=None):
        """Cancela solicitação de férias"""
        vacation_request = self.get_object()
        
        try:
            cancellation = VacationService.cancel_vacation_request(
                vacation_request=vacation_request,
                cancelled_by=request.user,
                comments=request.data.get('comments', '')
            )
            
            serializer = VacationApprovalSerializer(cancellation)
            return Response(serializer.data, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response(
                {'error': str(e)}, 
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=False, methods=['get'])
    def pending_approvals(self, request):
        """Lista solicitações pendentes de aprovação"""
        queryset = VacationRequest.objects.filter(
            status='pendente'
        ).order_by('created_at')
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['post'])
    def check_availability(self, request):
        """Verifica disponibilidade de férias"""
        employee_id = request.data.get('employee_id')
        start_date = request.data.get('start_date')
        days = request.data.get('days')
        
        employee = get_object_or_404(Employee, id=employee_id)
        availability = VacationCalculator.check_vacation_availability(
            employee, start_date, days
        )
        
        return Response(availability)

    @action(detail=False, methods=['post'])
    def calculate_vacation_pay(self, request):
        """Calcula valor das férias"""
        employee_id = request.data.get('employee_id')
        days = request.data.get('days')
        
        employee = get_object_or_404(Employee, id=employee_id)
        calculation = VacationCalculator.calculate_vacation_pay(employee, days)
        
        return Response(calculation)


class VacationApprovalViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet para aprovações de férias (somente leitura)"""
    serializer_class = VacationApprovalSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        queryset = VacationApproval.objects.all()
        
        # Filtrar por funcionário
        employee_id = self.request.query_params.get('employee_id')
        if employee_id:
            queryset = queryset.filter(vacation_request__employee_id=employee_id)
        
        # Filtrar por ação
        action_filter = self.request.query_params.get('action')
        if action_filter:
            queryset = queryset.filter(action=action_filter)
        
        return queryset.order_by('-approved_at')

    @action(detail=True, methods=['get'])
    def generate_notice(self, request, pk=None):
        """Gera aviso de férias em PDF"""
        approval = self.get_object()
        
        if approval.action != 'aprovada':
            return Response(
                {'error': 'Só é possível gerar documentos para férias aprovadas'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        return generate_vacation_notice_response(approval, user=request.user)

    @action(detail=True, methods=['get'])
    def generate_receipt(self, request, pk=None):
        """Gera recibo de férias em PDF"""
        approval = self.get_object()
        
        if approval.action != 'aprovada':
            return Response(
                {'error': 'Só é possível gerar documentos para férias aprovadas'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        return generate_vacation_receipt_response(approval, user=request.user)

    @action(detail=True, methods=['get'])
    def generate_communication(self, request, pk=None):
        """Gera comunicação oficial de férias em PDF"""
        approval = self.get_object()
        
        if approval.action != 'aprovada':
            return Response(
                {'error': 'Só é possível gerar documentos para férias aprovadas'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        return generate_vacation_communication_response(approval, user=request.user)

    @action(detail=True, methods=['get'])
    def generate_bundle(self, request, pk=None):
        """Gera todos os documentos de férias em um único PDF"""
        approval = self.get_object()
        
        if approval.action != 'aprovada':
            return Response(
                {'error': 'Só é possível gerar documentos para férias aprovadas'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        return generate_vacation_bundle_response(approval, user=request.user)


class CollectiveVacationViewSet(viewsets.ModelViewSet):
    """ViewSet para férias coletivas"""
    serializer_class = CollectiveVacationSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        queryset = CollectiveVacation.objects.all()
        
        # Filtrar por status
        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        # Filtrar por departamento
        department = self.request.query_params.get('department')
        if department:
            queryset = queryset.filter(department=department)
        
        return queryset.order_by('-start_date')

    def create(self, request, *args, **kwargs):
        """Cria férias coletivas"""
        try:
            collective_vacation = VacationService.create_collective_vacation(
                name=request.data.get('name'),
                start_date=request.data.get('start_date'),
                end_date=request.data.get('end_date'),
                department=request.data.get('department', ''),
                description=request.data.get('description', ''),
                created_by=request.user
            )
            
            serializer = self.get_serializer(collective_vacation)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            return Response(
                {'error': str(e)}, 
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=False, methods=['get'])
    def upcoming(self, request):
        """Lista férias coletivas futuras"""
        queryset = CollectiveVacation.objects.filter(
            start_date__gte=timezone.now().date(),
            status__in=['planejada', 'ativa']
        ).order_by('start_date')
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)


class VacationNotificationViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet para notificações de férias"""
    serializer_class = VacationNotificationSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        # Usuário só vê suas próprias notificações
        return VacationNotification.objects.filter(
            recipient=self.request.user
        ).order_by('-created_at')

    @action(detail=True, methods=['post'])
    def mark_as_read(self, request, pk=None):
        """Marca notificação como lida"""
        notification = self.get_object()
        notification.mark_as_read()
        
        serializer = self.get_serializer(notification)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def unread(self, request):
        """Lista notificações não lidas"""
        queryset = self.get_queryset().filter(status__in=['pendente', 'enviada'])
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)


class VacationDashboardViewSet(viewsets.ViewSet):
    """ViewSet para dashboard de férias"""
    permission_classes = [IsAuthenticated]

    @action(detail=False, methods=['get'])
    def employee_summary(self, request):
        """Resumo de férias do funcionário"""
        employee_id = request.query_params.get('employee_id')
        if not employee_id:
            return Response(
                {'error': 'employee_id é obrigatório'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        employee = get_object_or_404(Employee, id=employee_id)
        summary = VacationService.get_employee_vacation_summary(employee)
        
        # Serializar dados para resposta
        return Response({
            'employee': {
                'id': str(employee.id),
                'full_name': employee.full_name,
                'employee_code': employee.employee_code,
                'hire_date': employee.hire_date
            },
            'total_days_earned': summary['total_days_earned'],
            'total_days_used': summary['total_days_used'],
            'total_days_remaining': summary['total_days_remaining'],
            'can_request_vacation': summary['can_request_vacation'],
            'periods_count': summary['periods'].count(),
            'requests_count': summary['requests'].count(),
            'expiring_soon_count': summary['expiring_soon'].count(),
            'next_vacation': VacationRequestSerializer(summary['next_vacation']).data if summary['next_vacation'] else None
        })

    @action(detail=False, methods=['get'])
    def general_stats(self, request):
        """Estatísticas gerais de férias"""
        today = timezone.now().date()
        
        # Estatísticas básicas
        total_requests = VacationRequest.objects.count()
        pending_requests = VacationRequest.objects.filter(status='pendente').count()
        approved_requests = VacationRequest.objects.filter(status='aprovada').count()
        
        # Funcionários em férias hoje
        employees_on_vacation = VacationRequest.objects.filter(
            status__in=['aprovada', 'em_andamento'],
            start_date__lte=today,
            end_date__gte=today
        ).count()
        
        # Períodos próximos do vencimento
        expiring_periods = VacationPeriod.objects.filter(
            expiry_date__lte=today + timedelta(days=90),
            expiry_date__gt=today,
            status__in=['ativo', 'parcial'],
            days_remaining__gt=0
        ).count()
        
        return Response({
            'total_requests': total_requests,
            'pending_requests': pending_requests,
            'approved_requests': approved_requests,
            'employees_on_vacation': employees_on_vacation,
            'expiring_periods': expiring_periods,
            'approval_rate': (approved_requests / total_requests * 100) if total_requests > 0 else 0
        })


class VacationDocumentViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet para documentos de férias"""
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        queryset = VacationDocument.objects.all()
        
        # Filtrar por aprovação
        approval_id = self.request.query_params.get('approval_id')
        if approval_id:
            queryset = queryset.filter(vacation_approval_id=approval_id)
        
        # Filtrar por tipo de documento
        document_type = self.request.query_params.get('document_type')
        if document_type:
            queryset = queryset.filter(document_type=document_type)
        
        # Filtrar por funcionário
        employee_id = self.request.query_params.get('employee_id')
        if employee_id:
            queryset = queryset.filter(
                vacation_approval__vacation_request__employee_id=employee_id
            )
        
        return queryset.order_by('-created_at')

    def get_serializer_class(self):
        # Criar um serializer simples inline
        from rest_framework import serializers
        
        class VacationDocumentSerializer(serializers.ModelSerializer):
            employee_name = serializers.CharField(
                source='vacation_approval.vacation_request.employee.full_name',
                read_only=True
            )
            vacation_start_date = serializers.DateField(
                source='vacation_approval.approved_start_date',
                read_only=True
            )
            vacation_end_date = serializers.DateField(
                source='vacation_approval.approved_end_date',
                read_only=True
            )
            file_size_mb = serializers.ReadOnlyField()
            is_signed = serializers.ReadOnlyField()
            
            class Meta:
                model = VacationDocument
                fields = [
                    'id', 'document_type', 'file_name', 'file_size', 'file_size_mb',
                    'status', 'is_signed', 'access_count', 'created_at',
                    'employee_name', 'vacation_start_date', 'vacation_end_date',
                    'generated_by', 'signed_by', 'signature_date'
                ]
        
        return VacationDocumentSerializer

    @action(detail=True, methods=['get'])
    def download(self, request, pk=None):
        """Faz download do documento"""
        document = self.get_object()
        
        # Verificar permissões (implementar lógica específica se necessário)
        # Por exemplo, funcionário só pode baixar seus próprios documentos
        
        content = document_storage.retrieve_document(document, request.user)
        
        if content is None:
            return Response(
                {'error': 'Documento não encontrado ou corrompido'}, 
                status=status.HTTP_404_NOT_FOUND
            )
        
        response = HttpResponse(content, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{document.file_name}"'
        
        return response

    @action(detail=True, methods=['post'])
    @require_permission('gestao_ferias.change_vacationdocument')
    def sign(self, request, pk=None):
        """Assina o documento digitalmente"""
        document = self.get_object()
        
        if document.is_signed:
            return Response(
                {'error': 'Documento já está assinado'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Gerar hash da assinatura (implementação básica)
        import hashlib
        signature_data = f"{request.user.id}_{document.id}_{timezone.now().isoformat()}"
        signature_hash = hashlib.sha256(signature_data.encode()).hexdigest()
        
        document.sign_document(request.user, signature_hash)
        
        serializer = self.get_serializer(document)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    @require_permission('gestao_ferias.change_vacationdocument')
    def archive(self, request, pk=None):
        """Arquiva o documento"""
        document = self.get_object()
        
        if document_storage.archive_document(document):
            serializer = self.get_serializer(document)
            return Response(serializer.data)
        else:
            return Response(
                {'error': 'Erro ao arquivar documento'}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['get'])
    def storage_stats(self, request):
        """Retorna estatísticas de armazenamento"""
        stats = document_storage.get_storage_stats()
        return Response(stats)
