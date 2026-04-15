"""
User views for admin authentication.
"""
import logging
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.contrib import messages

from .models import User

logger = logging.getLogger('apps.users')


def admin_login_required(view_func):
    """管理员登录验证装饰器"""
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('admin_login')
        if not request.user.is_admin:
            messages.error(request, '您没有管理员权限')
            return redirect('admin_login')
        return view_func(request, *args, **kwargs)
    return wrapper


@require_http_methods(['GET', 'POST'])
def admin_login(request):
    """管理员登录"""
    if request.user.is_authenticated and request.user.is_admin:
        return redirect('admin_dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        
        if not username or not password:
            messages.error(request, '请输入用户名和密码')
            return render(request, 'admin/login.html')
        
        user = authenticate(request, username=username, password=password)
        
        if user is None:
            logger.warning(f'Login failed for username: {username}')
            messages.error(request, '用户名或密码错误')
            return render(request, 'admin/login.html')
        
        if not user.is_admin:
            messages.error(request, '您没有管理员权限')
            return render(request, 'admin/login.html')
        
        login(request, user)
        logger.info(f'Admin user logged in: {username}')
        messages.success(request, '登录成功')
        return redirect('admin_dashboard')
    
    return render(request, 'admin/login.html')


@require_http_methods(['GET', 'POST'])
def admin_logout(request):
    """管理员登出"""
    if request.user.is_authenticated:
        logger.info(f'Admin user logged out: {request.user.username}')
    logout(request)
    messages.success(request, '已退出登录')
    return redirect('admin_login')


@admin_login_required
@require_http_methods(['GET'])
def admin_dashboard(request):
    """管理后台仪表盘"""
    from apps.weather.models import City, WeatherData, QueryLog, CrawlLog
    from django.db.models import Count
    from django.utils import timezone
    from datetime import timedelta
    
    today = timezone.now().date()
    week_ago = today - timedelta(days=7)
    
    # 获取热门查询城市TOP5
    top_cities = QueryLog.objects.values(
        'city_id', 'city__name'
    ).annotate(
        query_count=Count('city_id')
    ).order_by('-query_count')[:5]
    
    context = {
        'stats': {
            'city_count': City.objects.filter(is_active=True).count(),
            'weather_count': WeatherData.objects.count(),
            'query_count': QueryLog.objects.count(),
            'crawl_count': CrawlLog.objects.count(),
        },
        'recent_queries': QueryLog.objects.select_related('city').order_by('-created_at')[:5],
        'recent_crawls': CrawlLog.objects.order_by('-created_at')[:5],
        'cities': City.objects.all().order_by('name')[:10],
        'top_cities': top_cities,
    }
    
    return render(request, 'admin/dashboard.html', context)
