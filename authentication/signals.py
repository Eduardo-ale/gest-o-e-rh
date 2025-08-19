from django.db.models.signals import post_save, post_delete, pre_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from django.contrib.auth.signals import user_logged_in, user_logged_out
from .models import UserProfile, Employee, AuditLog
import threading

# Thread local storage para armazenar informações da requisição
_thread_locals = threading.local()


def set_current_request(request):
    """Define a requisição atual no thread local"""
    _thread_locals.request = request


def get_current_request():
    """Obtém a requisição atual do thread local"""
    return getattr(_thread_locals, 'request', None)


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """Cria automaticamente um UserProfile quando um User é criado"""
    if created:
        UserProfile.objects.create(user=instance)


@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    """Salva o UserProfile quando o User é salvo"""
    if hasattr(instance, 'profile'):
        instance.profile.save()


@receiver(user_logged_in)
def log_user_login(sender, request, user, **kwargs):
    """Registra log quando usuário faz login"""
    AuditLog.log_action(
        user=user,
        action='login',
        obj=user,
        request=request
    )


@receiver(user_logged_out)
def log_user_logout(sender, request, user, **kwargs):
    """Registra log quando usuário faz logout"""
    if user:
        AuditLog.log_action(
            user=user,
            action='logout',
            obj=user,
            request=request
        )


@receiver(post_save, sender=Employee)
def log_employee_save(sender, instance, created, **kwargs):
    """Registra log quando Employee é criado ou atualizado"""
    request = get_current_request()
    user = request.user if request and hasattr(request, 'user') else None
    
    if user and user.is_authenticated:
        action = 'create' if created else 'update'
        AuditLog.log_action(
            user=user,
            action=action,
            obj=instance,
            request=request
        )


@receiver(post_delete, sender=Employee)
def log_employee_delete(sender, instance, **kwargs):
    """Registra log quando Employee é deletado"""
    request = get_current_request()
    user = request.user if request and hasattr(request, 'user') else None
    
    if user and user.is_authenticated:
        AuditLog.log_action(
            user=user,
            action='delete',
            obj=instance,
            request=request
        )


@receiver(post_save, sender=UserProfile)
def log_user_profile_save(sender, instance, created, **kwargs):
    """Registra log quando UserProfile é criado ou atualizado"""
    request = get_current_request()
    user = request.user if request and hasattr(request, 'user') else None
    
    if user and user.is_authenticated and not created:  # Não logar criação automática
        AuditLog.log_action(
            user=user,
            action='update',
            obj=instance,
            request=request
        )