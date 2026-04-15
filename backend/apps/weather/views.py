"""
Weather views for user-facing pages.
"""
import logging
from django.shortcuts import render
from django.views.decorators.http import require_http_methods

logger = logging.getLogger('apps.weather')


@require_http_methods(['GET'])
def index(request):
    """首页 - 天气查询页面"""
    from .services import WeatherService
    
    cities = WeatherService.get_active_cities()
    return render(request, 'weather/index.html', {'cities': cities})


@require_http_methods(['GET'])
def compare(request):
    """多城市天气对比页面"""
    from .services import WeatherService
    
    cities = WeatherService.get_active_cities()
    return render(request, 'weather/compare.html', {'cities': cities})
