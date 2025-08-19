"""
URLs simples para inicialização rápida
"""

from django.urls import path
from . import simple_views

urlpatterns = [
    path('', simple_views.simple_dashboard, name='dashboard'),
    path('login/', simple_views.simple_login, name='login'),
    path('logout/', simple_views.simple_logout, name='logout'),
    path('health/', simple_views.health_check, name='health'),
]