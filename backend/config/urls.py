"""
URL configuration for weather service project.
"""
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('django-admin/', admin.site.urls),
    path('', include('apps.weather.urls')),
    path('admin/', include('apps.users.urls')),
    path('api/', include('apps.weather.api_urls')),
]
