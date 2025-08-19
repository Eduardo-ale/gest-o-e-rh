"""
Factory para modelos de controle de ponto
"""
import factory
from faker import Faker
from datetime import datetime, time
from controle_ponto.models import TimeRecord, WorkSchedule
from .employee_factory import EmployeeFactory

fake = Faker('pt_BR')

class TimeRecordFactory(factory.django.DjangoModelFactory):
    """Factory para TimeRecord"""
    class Meta:
        model = TimeRecord
    
    employee = factory.SubFactory(EmployeeFactory)
    timestamp = factory.LazyFunction(fake.date_time_this_month)
    record_type = factory.Faker('random_element', elements=['entry', 'exit', 'break_start', 'break_end'])
    location = factory.LazyFunction(fake.address)
    device_id = factory.Sequence(lambda n: f"DEVICE_{n:03d}")
    metadata = factory.LazyFunction(lambda: {
        'ip_address': fake.ipv4(),
        'user_agent': fake.user_agent(),
        'method': fake.random_element(elements=['web', 'mobile', 'device'])
    })

class WorkScheduleFactory(factory.django.DjangoModelFactory):
    """Factory para WorkSchedule"""
    class Meta:
        model = WorkSchedule
    
    employee = factory.SubFactory(EmployeeFactory)
    day_of_week = factory.Faker('random_int', min=0, max=6)
    start_time = factory.LazyFunction(lambda: time(8, 0))
    end_time = factory.LazyFunction(lambda: time(18, 0))
    break_start = factory.LazyFunction(lambda: time(12, 0))
    break_end = factory.LazyFunction(lambda: time(13, 0))
    is_active = True

class EntryTimeRecordFactory(TimeRecordFactory):
    """Factory para registro de entrada"""
    record_type = 'entry'
    timestamp = factory.LazyFunction(lambda: fake.date_time_between(
        start_date='-1d', end_date='now'
    ).replace(hour=8, minute=0))

class ExitTimeRecordFactory(TimeRecordFactory):
    """Factory para registro de saída"""
    record_type = 'exit'
    timestamp = factory.LazyFunction(lambda: fake.date_time_between(
        start_date='-1d', end_date='now'
    ).replace(hour=18, minute=0))