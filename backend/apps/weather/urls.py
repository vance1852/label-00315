"""
URL configuration for weather app (user-facing pages).
"""
from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
]
