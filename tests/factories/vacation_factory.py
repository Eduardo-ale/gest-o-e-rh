"""
Factory para modelos de férias
"""
import factory
from faker import Faker
from datetime import date, timedelta
from gestao_ferias.models import VacationRequest, VacationPeriod
from .employee_factory import EmployeeFactory
from .user_factory import UserFactory

fake = Faker('pt_BR')

class VacationPeriodFactory(factory.django.DjangoModelFactory):
    """Factory para VacationPeriod"""
    class Meta:
        model = VacationPeriod
    
    employee = factory.SubFactory(EmployeeFactory)
    start_date = factory.LazyFunction(lambda: fake.date_this_year())
    end_date = factory.LazyAttribute(lambda obj: obj.start_date + timedelta(days=365))
    days_earned = 30
    days_used = 0
    days_remaining = factory.LazyAttribute(lambda obj: obj.days_earned - obj.days_used)
    status = 'active'

class VacationRequestFactory(factory.django.DjangoModelFactory):
    """Factory para VacationRequest"""
    class Meta:
        model = VacationRequest
    
    employee = factory.SubFactory(EmployeeFactory)
    start_date = factory.LazyFunction(lambda: fake.future_date(end_date='+30d'))
    end_date = factory.LazyAttribute(lambda obj: obj.start_date + timedelta(days=15))
    days_requested = factory.LazyAttribute(lambda obj: (obj.end_date - obj.start_date).days + 1)
    status = 'pending'
    reason = factory.LazyFunction(fake.text)
    approved_by = None
    approved_at = None

class ApprovedVacationRequestFactory(VacationRequestFactory):
    """Factory para solicitação de férias aprovada"""
    status = 'approved'
    approved_by = factory.SubFactory(UserFactory)
    approved_at = factory.LazyFunction(fake.date_time_this_month)

class RejectedVacationRequestFactory(VacationRequestFactory):
    """Factory para solicitação de férias rejeitada"""
    status = 'rejected'
    approved_by = factory.SubFactory(UserFactory)
    approved_at = factory.LazyFunction(fake.date_time_this_month)
    rejection_reason = factory.LazyFunction(fake.sentence)