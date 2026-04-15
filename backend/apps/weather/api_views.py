"""
Weather API views for AJAX requests.
"""
import logging
from datetime import date
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt

from apps.common.response import ApiResponse
from apps.common.validators import validate_required, validate_date, validate_positive_int, ValidationError
from .services import WeatherService

logger = logging.getLogger('apps.weather')


@require_http_methods(['GET'])
def get_cities(request):
    """获取城市列表 API"""
    cities = WeatherService.get_active_cities()
    return ApiResponse.success([city.to_dict() for city in cities])


@require_http_methods(['GET'])
def get_weather(request):
    """
    查询指定城市指定日期的天气 API
    
    Query params:
        city_id: 城市ID (必填)
        date: 查询日期 YYYY-MM-DD (可选，默认今天)
    """
    try:
        city_id = validate_positive_int(
            request.GET.get('city_id'),
            '城市ID'
        )
        if not city_id:
            return ApiResponse.error('请选择城市')
        
        query_date = validate_date(
            request.GET.get('date'),
            '查询日期'
        )
        if not query_date:
            query_date = date.today()
        
        # 验证城市是否存在
        city = WeatherService.get_city_by_id(city_id)
        if not city:
            return ApiResponse.error('城市不存在')
        
        if not city.is_active:
            return ApiResponse.error('该城市暂不支持查询')
        
        # 查询天气数据
        weather = WeatherService.get_weather(city_id, query_date)
        
        # 记录查询日志
        WeatherService.log_query(city_id, query_date, request)
        
        if not weather:
            return ApiResponse.success({
                'city': city.to_dict(),
                'date': query_date.strftime('%Y-%m-%d'),
                'weather': None,
                'message': '暂无该日期的天气数据，请尝试爬取最新数据'
            }, message='暂无数据')
        
        return ApiResponse.success({
            'city': city.to_dict(),
            'date': query_date.strftime('%Y-%m-%d'),
            'weather': weather.to_dict()
        })
        
    except ValidationError as e:
        return ApiResponse.error(e.message)
    except Exception as e:
        logger.error(f'Get weather error: {e}')
        return ApiResponse.error('查询失败，请稍后重试')


@require_http_methods(['GET'])
def get_week_weather(request):
    """
    查询指定城市一周天气 API
    
    Query params:
        city_id: 城市ID (必填)
    """
    try:
        city_id = validate_positive_int(
            request.GET.get('city_id'),
            '城市ID'
        )
        if not city_id:
            return ApiResponse.error('请选择城市')
        
        # 验证城市是否存在
        city = WeatherService.get_city_by_id(city_id)
        if not city:
            return ApiResponse.error('城市不存在')
        
        if not city.is_active:
            return ApiResponse.error('该城市暂不支持查询')
        
        # 查询一周天气
        weather_list = WeatherService.get_week_weather(city_id)
        
        # 记录查询日志
        WeatherService.log_query(city_id, date.today(), request)
        
        return ApiResponse.success({
            'city': city.to_dict(),
            'weather_list': [w.to_dict() for w in weather_list]
        })
        
    except ValidationError as e:
        return ApiResponse.error(e.message)
    except Exception as e:
        logger.error(f'Get week weather error: {e}')
        return ApiResponse.error('查询失败，请稍后重试')


@csrf_exempt
@require_http_methods(['POST'])
def trigger_crawl(request):
    """触发爬取所有城市天气 API"""
    try:
        from .services import CrawlerService
        crawl_log = CrawlerService.crawl_all_cities()
        
        return ApiResponse.success({
            'status': crawl_log.status,
            'success_count': crawl_log.success_count,
            'fail_count': crawl_log.fail_count,
        }, message='爬取完成')
        
    except Exception as e:
        logger.error(f'Trigger crawl error: {e}')
        return ApiResponse.error(f'爬取失败: {str(e)}')


@csrf_exempt
@require_http_methods(['POST'])
def crawl_city(request):
    """爬取单个城市天气 API"""
    import json
    try:
        data = json.loads(request.body)
        city_id = data.get('city_id')
        
        if not city_id:
            return ApiResponse.error('请指定城市ID')
        
        from .services import CrawlerService
        CrawlerService.crawl_single_city(city_id)
        
        return ApiResponse.success(message='爬取成功')
        
    except Exception as e:
        logger.error(f'Crawl city error: {e}')
        return ApiResponse.error(f'爬取失败: {str(e)}')


@require_http_methods(['GET'])
def get_multi_weather_compare(request):
    """
    多城市天气对比查询 API
    
    Query params:
        city_ids: 城市ID列表，逗号分隔 (必填，2-5个城市)
        start_date: 开始日期 YYYY-MM-DD (必填)
        end_date: 结束日期 YYYY-MM-DD (必填，最多7天)
    """
    try:
        city_ids_str = request.GET.get('city_ids', '')
        if not city_ids_str:
            return ApiResponse.error('请选择城市')
        
        city_ids = [int(id.strip()) for id in city_ids_str.split(',') if id.strip().isdigit()]
        if len(city_ids) < 2 or len(city_ids) > 5:
            return ApiResponse.error('请选择2-5个城市进行对比')
        
        start_date = validate_date(
            request.GET.get('start_date'),
            '开始日期'
        )
        if not start_date:
            return ApiResponse.error('请选择开始日期')
        
        end_date = validate_date(
            request.GET.get('end_date'),
            '结束日期'
        )
        if not end_date:
            return ApiResponse.error('请选择结束日期')
        
        if end_date < start_date:
            return ApiResponse.error('结束日期不能早于开始日期')
        
        if (end_date - start_date).days > 6:
            return ApiResponse.error('对比日期范围最多7天')
        
        # 验证所有城市是否存在且启用
        valid_city_ids = []
        for city_id in city_ids:
            city = WeatherService.get_city_by_id(city_id)
            if not city:
                return ApiResponse.error(f'城市ID {city_id} 不存在')
            if not city.is_active:
                return ApiResponse.error(f'{city.name} 暂不支持查询')
            valid_city_ids.append(city_id)
        
        # 查询天气数据
        compare_data = WeatherService.get_multi_cities_weather(valid_city_ids, start_date, end_date)
        
        # 记录查询日志（每个城市都记录一次）
        for city_id in valid_city_ids:
            WeatherService.log_query(city_id, date.today(), request)
        
        return ApiResponse.success(compare_data)
        
    except ValidationError as e:
        return ApiResponse.error(e.message)
    except Exception as e:
        logger.error(f'Get multi weather compare error: {e}')
        return ApiResponse.error('查询失败，请稍后重试')
