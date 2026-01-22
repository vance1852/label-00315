"""
URL configuration for users app.
"""
from django.urls import path
from . import views
from apps.weather import admin_views

urlpatterns = [
    path('login/', views.admin_login, name='admin_login'),
    path('logout/', views.admin_logout, name='admin_logout'),
    path('dashboard/', views.admin_dashboard, name='admin_dashboard'),
    # City management
    path('cities/', admin_views.city_list, name='admin_city_list'),
    path('cities/add/', admin_views.city_add, name='admin_city_add'),
    path('cities/<int:city_id>/edit/', admin_views.city_edit, name='admin_city_edit'),
    path('cities/<int:city_id>/delete/', admin_views.city_delete, name='admin_city_delete'),
    path('cities/<int:city_id>/toggle/', admin_views.city_toggle, name='admin_city_toggle'),
    # Weather data management
    path('weather/', admin_views.weather_list, name='admin_weather_list'),
    path('crawl/', admin_views.trigger_crawl, name='admin_trigger_crawl'),
    # Logs
    path('query-logs/', admin_views.query_log_list, name='admin_query_logs'),
    path('crawl-logs/', admin_views.crawl_log_list, name='admin_crawl_logs'),
]
