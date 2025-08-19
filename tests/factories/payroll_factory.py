"""
Factory para modelos de folha de pagamento
"""
import factory
from faker import Faker
from decimal import Decimal
from datetime import date
from folha_pagamento.models import PayrollPeriod, PayrollCalculation
from .employee_factory import EmployeeFactory

fake = Faker('pt_BR')

class PayrollPeriodFactory(factory.django.DjangoModelFactory):
    """Factory para PayrollPeriod"""
    class Meta:
        model = PayrollPeriod
    
    reference_month = factory.LazyFunction(lambda: fake.date_this_year().month)
    reference_year = factory.LazyFunction(lambda: fake.date_this_year().year)
    start_date = factory.LazyFunction(lambda: fake.date_this_month())
    end_date = factory.LazyAttribute(lambda obj: date(obj.reference_year, obj.reference_month, 28))
    status = 'open'
    created_by = None

class PayrollCalculationFactory(factory.django.DjangoModelFactory):
    """Factory para PayrollCalculation"""
    class Meta:
        model = PayrollCalculation
    
    employee = factory.SubFactory(EmployeeFactory)
    period = factory.SubFactory(PayrollPeriodFactory)
    base_amount = factory.LazyFunction(lambda: Decimal(fake.random_int(min=1500, max=8000)))
    overtime_amount = factory.LazyFunction(lambda: Decimal(fake.random_int(min=0, max=1000)))
    bonus_amount = factory.LazyFunction(lambda: Decimal(fake.random_int(min=0, max=500)))
    deductions = factory.LazyFunction(lambda: Decimal(fake.random_int(min=200, max=800)))
    net_amount = factory.LazyAttribute(lambda obj: 
        obj.base_amount + obj.overtime_amount + obj.bonus_amount - obj.deductions
    )
    calculation_details = factory.LazyFunction(lambda: {
        'worked_hours': fake.random_int(min=160, max=220),
        'overtime_hours': fake.random_int(min=0, max=40),
        'inss': fake.random_int(min=100, max=400),
        'irrf': fake.random_int(min=0, max=300),
        'fgts': fake.random_int(min=50, max=200)
    })