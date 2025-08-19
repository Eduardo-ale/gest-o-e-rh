"""
URL configuration for sistema_rh project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from . import views

urlpatterns = [
    # Admin
    path('admin/', admin.site.urls),
    
    # URLs principais
    path('', views.dashboard, name='dashboard'),
    path('login/', views.simple_login, name='login'),
    path('logout/', views.simple_logout, name='logout'),
    path('health/', views.health_check, name='health'),
    path('offline/', views.offline_page, name='offline'),
    path('sw.js', views.service_worker, name='service_worker'),
    
    # API endpoints
    path('api/dashboard/stats/', views.api_dashboard_stats, name='api_dashboard_stats'),
    
    # Módulos do sistema
    path('admissao/', include('admissao.urls')),
    path('ponto/', include('controle_ponto.urls')),
    path('folha/', include('folha_pagamento.urls')),
    path('ferias/', include('gestao_ferias.urls')),
    path('relatorios/', include('relatorios_gerenciais.urls')),
    
    # Autenticação
    path('auth/', include('authentication.urls')),

]

# Adicionar URLs do django-prometheus se estiver instalado
try:
    urlpatterns += [path('', include('django_prometheus.urls'))]
except ImportError:
    pass

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    if settings.STATICFILES_DIRS:
        urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])
    elif settings.STATIC_ROOT:
        urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
