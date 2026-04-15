"""
URL configuration for weather API.
"""
from django.urls import path
from . import api_views

urlpatterns = [
    path('cities/', api_views.get_cities, name='api_cities'),
    path('weather/', api_views.get_weather, name='api_weather'),
    path('weather/week/', api_views.get_week_weather, name='api_week_weather'),
    path('weather/compare/', api_views.get_multi_weather_compare, name='api_weather_compare'),
    path('crawl/trigger/', api_views.trigger_crawl, name='api_crawl_trigger'),
    path('crawl/city/', api_views.crawl_city, name='api_crawl_city'),
]
