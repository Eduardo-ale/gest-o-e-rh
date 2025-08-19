"""
Factory para modelos de funcionário
"""
import factory
from faker import Faker
from decimal import Decimal
from authentication.models import Employee

fake = Faker('pt_BR')

class EmployeeFactory(factory.django.DjangoModelFactory):
    """Factory para Employee"""
    class Meta:
        model = Employee
    
    employee_code = factory.Sequence(lambda n: f"EMP{n:04d}")
    full_name = factory.LazyFunction(fake.name)
    cpf = factory.LazyFunction(lambda: fake.cpf().replace('.', '').replace('-', ''))
    pis = factory.LazyFunction(lambda: fake.random_number(digits=11, fix_len=True))
    birth_date = factory.LazyFunction(fake.date_of_birth)
    email = factory.LazyAttribute(lambda obj: f"{obj.full_name.lower().replace(' ', '.')}@company.com")
    phone = factory.LazyFunction(lambda: fake.phone_number())
    address = factory.LazyFunction(lambda: {
        'street': fake.street_address(),
        'city': fake.city(),
        'state': fake.state_abbr(),
        'zip_code': fake.postcode()
    })
    hire_date = factory.LazyFunction(fake.date_this_year)
    status = 'active'
    base_salary = factory.LazyFunction(lambda: Decimal(fake.random_int(min=1500, max=15000)))
    department = factory.Faker('random_element', elements=[
        'Recursos Humanos', 'Tecnologia da Informação', 'Financeiro', 
        'Vendas', 'Marketing', 'Operações', 'Jurídico'
    ])
    position = factory.Faker('random_element', elements=[
        'Analista', 'Coordenador', 'Gerente', 'Diretor', 
        'Assistente', 'Especialista', 'Consultor'
    ])
    bank_details = factory.LazyFunction(lambda: {
        'bank_code': fake.random_int(min=1, max=999),
        'agency': fake.random_int(min=1000, max=9999),
        'account': fake.random_int(min=10000, max=99999),
        'account_type': fake.random_element(elements=['corrente', 'poupanca'])
    })

class InactiveEmployeeFactory(EmployeeFactory):
    """Factory para funcionário inativo"""
    status = 'inactive'
    termination_date = factory.LazyFunction(fake.date_this_year)

class ManagerEmployeeFactory(EmployeeFactory):
    """Factory para funcionário gerente"""
    position = 'Gerente'
    base_salary = factory.LazyFunction(lambda: Decimal(fake.random_int(min=8000, max=20000)))
    department = 'Recursos Humanos'