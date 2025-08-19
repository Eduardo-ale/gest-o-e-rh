"""
Factory para modelos de usuário
"""
import factory
from django.contrib.auth.models import User
from faker import Faker
from authentication.models import UserProfile

fake = Faker('pt_BR')

class UserFactory(factory.django.DjangoModelFactory):
    """Factory para User"""
    class Meta:
        model = User
    
    username = factory.Sequence(lambda n: f"user{n}")
    email = factory.LazyAttribute(lambda obj: f"{obj.username}@example.com")
    first_name = factory.LazyFunction(fake.first_name)
    last_name = factory.LazyFunction(fake.last_name)
    is_active = True
    is_staff = False
    is_superuser = False

class AdminUserFactory(UserFactory):
    """Factory para usuário administrador"""
    is_staff = True
    is_superuser = True
    username = factory.Sequence(lambda n: f"admin{n}")

class UserProfileFactory(factory.django.DjangoModelFactory):
    """Factory para UserProfile"""
    class Meta:
        model = UserProfile
    
    user = factory.SubFactory(UserFactory)
    phone = factory.LazyFunction(lambda: fake.phone_number())
    department = factory.Faker('random_element', elements=['RH', 'TI', 'Financeiro', 'Vendas'])
    role = factory.Faker('random_element', elements=['employee', 'manager', 'hr', 'admin'])
    avatar = None