"""
Factory para modelos de admissão
"""
import factory
from faker import Faker
from admissao.models import HiringProcess
from .user_factory import UserFactory

fake = Faker('pt_BR')

class HiringProcessFactory(factory.django.DjangoModelFactory):
    """Factory para HiringProcess"""
    class Meta:
        model = HiringProcess
    
    candidate_name = factory.LazyFunction(fake.name)
    candidate_email = factory.LazyFunction(fake.email)
    candidate_phone = factory.LazyFunction(fake.phone_number)
    candidate_cpf = factory.LazyFunction(lambda: fake.cpf().replace('.', '').replace('-', ''))
    position = factory.Faker('random_element', elements=[
        'Desenvolvedor', 'Analista', 'Gerente', 'Coordenador', 'Assistente'
    ])
    department = factory.Faker('random_element', elements=[
        'TI', 'RH', 'Financeiro', 'Vendas', 'Marketing'
    ])
    salary_offer = factory.LazyFunction(lambda: fake.random_int(min=2000, max=10000))
    start_date = factory.LazyFunction(fake.future_date)
    status = 'in_progress'
    created_by = factory.SubFactory(UserFactory)
    documents_checklist = factory.LazyFunction(lambda: {
        'cpf': False,
        'rg': False,
        'ctps': False,
        'pis': False,
        'titulo_eleitor': False,
        'certificado_reservista': False,
        'comprovante_residencia': False,
        'foto_3x4': False,
        'diploma': False,
        'certidao_nascimento': False
    })
    contract_signed = False
    onboarding_completed = False

class CompletedHiringProcessFactory(HiringProcessFactory):
    """Factory para processo de contratação completo"""
    status = 'completed'
    documents_checklist = factory.LazyFunction(lambda: {
        'cpf': True,
        'rg': True,
        'ctps': True,
        'pis': True,
        'titulo_eleitor': True,
        'certificado_reservista': True,
        'comprovante_residencia': True,
        'foto_3x4': True,
        'diploma': True,
        'certidao_nascimento': True
    })
    contract_signed = True
    onboarding_completed = True