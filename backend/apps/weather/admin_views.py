"""
Weather admin views for management backend.
"""
import logging
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.contrib import messages
from django.core.paginator import Paginator

from apps.users.views import admin_login_required
from apps.common.validators import validate_city_name, validate_city_code, ValidationError
from .models import City, WeatherData, QueryLog, CrawlLog
from .services import WeatherService, CrawlerService

logger = logging.getLogger('apps.weather')


@admin_login_required
@require_http_methods(['GET'])
def city_list(request):
    """城市列表页面"""
    cities = WeatherService.get_all_cities()
    
    # 分页
    page = request.GET.get('page', 1)
    paginator = Paginator(cities, 15)
    page_obj = paginator.get_page(page)
    
    return render(request, 'admin/city_list.html', {
        'page_obj': page_obj,
        'cities': page_obj,
    })


@admin_login_required
@require_http_methods(['GET', 'POST'])
def city_add(request):
    """添加城市"""
    if request.method == 'POST':
        try:
            name = validate_city_name(request.POST.get('name', ''))
            code = validate_city_code(request.POST.get('code', ''))
            province = request.POST.get('province', '').strip()
            
            # 检查重复
            if City.objects.filter(name=name).exists():
                messages.error(request, '城市名称已存在')
                return render(request, 'admin/city_form.html', {
                    'form_data': request.POST,
                    'is_edit': False
                })
            
            if City.objects.filter(code=code).exists():
                messages.error(request, '城市编码已存在')
                return render(request, 'admin/city_form.html', {
                    'form_data': request.POST,
                    'is_edit': False
                })
            
            WeatherService.create_city(name, code, province or None)
            messages.success(request, f'城市 {name} 添加成功')
            return redirect('admin_city_list')
            
        except ValidationError as e:
            messages.error(request, e.message)
            return render(request, 'admin/city_form.html', {
                'form_data': request.POST,
                'is_edit': False
            })
    
    return render(request, 'admin/city_form.html', {'is_edit': False})


@admin_login_required
@require_http_methods(['GET', 'POST'])
def city_edit(request, city_id):
    """编辑城市"""
    city = get_object_or_404(City, id=city_id)
    
    if request.method == 'POST':
        try:
            name = validate_city_name(request.POST.get('name', ''))
            code = validate_city_code(request.POST.get('code', ''))
            province = request.POST.get('province', '').strip()
            
            # 检查重复（排除自身）
            if City.objects.filter(name=name).exclude(id=city_id).exists():
                messages.error(request, '城市名称已存在')
                return render(request, 'admin/city_form.html', {
                    'city': city,
                    'form_data': request.POST,
                    'is_edit': True
                })
            
            if City.objects.filter(code=code).exclude(id=city_id).exists():
                messages.error(request, '城市编码已存在')
                return render(request, 'admin/city_form.html', {
                    'city': city,
                    'form_data': request.POST,
                    'is_edit': True
                })
            
            WeatherService.update_city(city_id, name=name, code=code, province=province or None)
            messages.success(request, f'城市 {name} 更新成功')
            return redirect('admin_city_list')
            
        except ValidationError as e:
            messages.error(request, e.message)
            return render(request, 'admin/city_form.html', {
                'city': city,
                'form_data': request.POST,
                'is_edit': True
            })
    
    return render(request, 'admin/city_form.html', {
        'city': city,
        'is_edit': True
    })


@admin_login_required
@require_http_methods(['POST'])
def city_delete(request, city_id):
    """删除城市"""
    city = get_object_or_404(City, id=city_id)
    city_name = city.name
    
    # 检查是否是 AJAX 请求
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.content_type == 'application/json'
    
    if WeatherService.delete_city(city_id):
        if is_ajax:
            return JsonResponse({'success': True, 'message': f'城市 {city_name} 已删除'})
        messages.success(request, f'城市 {city_name} 已删除')
    else:
        if is_ajax:
            return JsonResponse({'success': False, 'message': '删除失败'}, status=400)
        messages.error(request, '删除失败')
    
    return redirect('admin_city_list')


@admin_login_required
@require_http_methods(['POST'])
def city_toggle(request, city_id):
    """切换城市启用状态"""
    city = WeatherService.toggle_city_status(city_id)
    
    if city:
        status = '启用' if city.is_active else '禁用'
        messages.success(request, f'城市 {city.name} 已{status}')
    else:
        messages.error(request, '操作失败')
    
    return redirect('admin_city_list')


@admin_login_required
@require_http_methods(['GET'])
def weather_list(request):
    """天气数据列表页面"""
    city_id = request.GET.get('city_id')
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    
    weather_data = WeatherService.get_weather_list(
        city_id=city_id if city_id else None,
        start_date=start_date if start_date else None,
        end_date=end_date if end_date else None
    )
    
    # 分页
    page = request.GET.get('page', 1)
    paginator = Paginator(weather_data, 20)
    page_obj = paginator.get_page(page)
    
    cities = WeatherService.get_all_cities()
    
    return render(request, 'admin/weather_list.html', {
        'page_obj': page_obj,
        'weather_list': page_obj,
        'cities': cities,
        'filters': {
            'city_id': city_id,
            'start_date': start_date,
            'end_date': end_date,
        }
    })


@admin_login_required
@require_http_methods(['POST'])
def trigger_crawl(request):
    """手动触发爬虫"""
    try:
        crawl_log = CrawlerService.crawl_all_cities()
        
        if crawl_log.status == 'success':
            messages.success(request, f'爬取完成：成功 {crawl_log.success_count} 个城市')
        else:
            messages.warning(request, f'爬取完成：成功 {crawl_log.success_count}，失败 {crawl_log.fail_count}')
        
    except Exception as e:
        logger.error(f'Trigger crawl error: {e}')
        messages.error(request, f'爬取失败：{str(e)}')
    
    return redirect('admin_weather_list')


@admin_login_required
@require_http_methods(['GET'])
def query_log_list(request):
    """查询日志列表"""
    logs = WeatherService.get_query_logs()
    
    # 分页
    page = request.GET.get('page', 1)
    paginator = Paginator(logs, 20)
    page_obj = paginator.get_page(page)
    
    return render(request, 'admin/query_logs.html', {
        'page_obj': page_obj,
        'logs': page_obj,
    })


@admin_login_required
@require_http_methods(['GET'])
def crawl_log_list(request):
    """爬虫日志列表"""
    logs = WeatherService.get_crawl_logs()
    
    # 分页
    page = request.GET.get('page', 1)
    paginator = Paginator(logs, 20)
    page_obj = paginator.get_page(page)
    
    return render(request, 'admin/crawl_logs.html', {
        'page_obj': page_obj,
        'logs': page_obj,
    })
