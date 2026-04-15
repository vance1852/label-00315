"""
Weather service layer for business logic.
"""
import logging
from datetime import date, timedelta
from django.db import transaction
from django.utils import timezone

from .models import City, WeatherData, QueryLog, CrawlLog
from .crawler import WeatherCrawler

logger = logging.getLogger('apps.weather')


class WeatherService:
    """天气服务类"""
    
    @staticmethod
    def get_active_cities():
        """获取所有启用的城市"""
        return City.objects.filter(is_active=True).order_by('name')
    
    @staticmethod
    def get_all_cities():
        """获取所有城市"""
        return City.objects.all().order_by('name')
    
    @staticmethod
    def get_city_by_id(city_id):
        """根据ID获取城市"""
        try:
            return City.objects.get(id=city_id)
        except City.DoesNotExist:
            return None
    
    @staticmethod
    def get_city_by_name(name):
        """根据名称获取城市"""
        try:
            return City.objects.get(name=name, is_active=True)
        except City.DoesNotExist:
            return None
    
    @staticmethod
    def create_city(name, code, province=None):
        """创建城市"""
        city = City.objects.create(
            name=name,
            code=code,
            province=province,
            is_active=True
        )
        logger.info(f'City created: {name} ({code})')
        return city
    
    @staticmethod
    def update_city(city_id, **kwargs):
        """更新城市"""
        city = WeatherService.get_city_by_id(city_id)
        if not city:
            return None
        
        for key, value in kwargs.items():
            if hasattr(city, key):
                setattr(city, key, value)
        city.save()
        logger.info(f'City updated: {city.name}')
        return city
    
    @staticmethod
    def delete_city(city_id):
        """删除城市"""
        city = WeatherService.get_city_by_id(city_id)
        if not city:
            return False
        
        city_name = city.name
        city.delete()
        logger.info(f'City deleted: {city_name}')
        return True
    
    @staticmethod
    def toggle_city_status(city_id):
        """切换城市启用状态"""
        city = WeatherService.get_city_by_id(city_id)
        if not city:
            return None
        
        city.is_active = not city.is_active
        city.save()
        logger.info(f'City status toggled: {city.name} -> {city.is_active}')
        return city
    
    @staticmethod
    def get_weather(city_id, forecast_date):
        """获取指定城市指定日期的天气"""
        try:
            return WeatherData.objects.get(city_id=city_id, forecast_date=forecast_date)
        except WeatherData.DoesNotExist:
            return None
    
    @staticmethod
    def get_week_weather(city_id):
        """获取指定城市一周天气"""
        today = date.today()
        end_date = today + timedelta(days=6)
        return WeatherData.objects.filter(
            city_id=city_id,
            forecast_date__gte=today,
            forecast_date__lte=end_date
        ).order_by('forecast_date')
    
    @staticmethod
    def get_weather_list(city_id=None, start_date=None, end_date=None):
        """获取天气数据列表"""
        queryset = WeatherData.objects.select_related('city')
        
        if city_id:
            queryset = queryset.filter(city_id=city_id)
        if start_date:
            queryset = queryset.filter(forecast_date__gte=start_date)
        if end_date:
            queryset = queryset.filter(forecast_date__lte=end_date)
        
        return queryset.order_by('-forecast_date', 'city__name')
    
    @staticmethod
    def log_query(city_id, query_date, request):
        """记录查询日志"""
        user = request.user if request.user.is_authenticated else None
        ip_address = request.META.get('HTTP_X_FORWARDED_FOR', '').split(',')[0].strip()
        if not ip_address:
            ip_address = request.META.get('REMOTE_ADDR', '')
        
        QueryLog.objects.create(
            user=user,
            city_id=city_id,
            query_date=query_date,
            ip_address=ip_address,
            user_agent=request.META.get('HTTP_USER_AGENT', '')[:500]
        )
    
    @staticmethod
    def get_query_logs(page=1, page_size=20):
        """获取查询日志"""
        return QueryLog.objects.select_related('user', 'city').all()
    
    @staticmethod
    def get_crawl_logs(page=1, page_size=20):
        """获取爬虫日志"""
        return CrawlLog.objects.all()
    
    @staticmethod
    def get_multi_cities_weather(city_ids, start_date, end_date):
        """获取多个城市指定日期范围的天气数据"""
        weather_data = WeatherData.objects.filter(
            city_id__in=city_ids,
            forecast_date__gte=start_date,
            forecast_date__lte=end_date
        ).select_related('city').order_by('forecast_date', 'city_id')
        
        # 按城市和日期组织数据
        result = {}
        dates = []
        current_date = start_date
        while current_date <= end_date:
            dates.append(current_date.strftime('%Y-%m-%d'))
            current_date += timedelta(days=1)
        
        for city_id in city_ids:
            city = WeatherService.get_city_by_id(city_id)
            if city and city.is_active:
                city_data = {
                    'city_info': city.to_dict(),
                    'weather': {}
                }
                for d in dates:
                    city_data['weather'][d] = None
                result[str(city_id)] = city_data
        
        for weather in weather_data:
            date_str = weather.forecast_date.strftime('%Y-%m-%d')
            city_id_str = str(weather.city_id)
            if city_id_str in result:
                result[city_id_str]['weather'][date_str] = weather.to_dict()
        
        return {
            'dates': dates,
            'cities_data': result
        }
    
    @staticmethod
    def get_top_query_cities(limit=5):
        """获取热门查询城市TOP N"""
        from django.db.models import Count
        return QueryLog.objects.values(
            'city_id', 'city__name'
        ).annotate(
            query_count=Count('city_id')
        ).order_by('-query_count')[:limit]


class CrawlerService:
    """爬虫服务类"""
    
    @staticmethod
    def crawl_all_cities():
        """爬取所有启用城市的天气数据"""
        crawl_log = CrawlLog.objects.create(
            status='running',
            started_at=timezone.now()
        )
        
        success_count = 0
        fail_count = 0
        errors = []
        
        try:
            cities = City.objects.filter(is_active=True)
            crawler = WeatherCrawler()
            
            for city in cities:
                try:
                    weather_list = crawler.crawl_city_weather(city.code)
                    
                    with transaction.atomic():
                        for weather_data in weather_list:
                            WeatherData.objects.update_or_create(
                                city=city,
                                forecast_date=weather_data['date'],
                                defaults={
                                    'temp_high': weather_data.get('temp_high'),
                                    'temp_low': weather_data.get('temp_low'),
                                    'weather_desc': weather_data.get('weather'),
                                    'wind_direction': weather_data.get('wind_direction'),
                                    'wind_level': weather_data.get('wind_level'),
                                    'crawled_at': timezone.now(),
                                }
                            )
                    
                    success_count += 1
                    logger.info(f'Successfully crawled weather for {city.name}')
                    
                except Exception as e:
                    fail_count += 1
                    error_msg = f'{city.name}: {str(e)}'
                    errors.append(error_msg)
                    logger.error(f'Failed to crawl weather for {city.name}: {e}')
            
            crawl_log.status = 'success' if fail_count == 0 else 'failed'
            crawl_log.success_count = success_count
            crawl_log.fail_count = fail_count
            crawl_log.error_message = '\n'.join(errors) if errors else None
            crawl_log.finished_at = timezone.now()
            crawl_log.save()
            
            logger.info(f'Crawl completed: {success_count} success, {fail_count} failed')
            
        except Exception as e:
            crawl_log.status = 'failed'
            crawl_log.error_message = str(e)
            crawl_log.finished_at = timezone.now()
            crawl_log.save()
            logger.error(f'Crawl failed with error: {e}')
            raise
        
        return crawl_log
    
    @staticmethod
    def crawl_single_city(city_id):
        """爬取单个城市的天气数据"""
        city = City.objects.get(id=city_id)
        crawler = WeatherCrawler()
        
        weather_list = crawler.crawl_city_weather(city.code)
        
        with transaction.atomic():
            for weather_data in weather_list:
                WeatherData.objects.update_or_create(
                    city=city,
                    forecast_date=weather_data['date'],
                    defaults={
                        'temp_high': weather_data.get('temp_high'),
                        'temp_low': weather_data.get('temp_low'),
                        'weather_desc': weather_data.get('weather'),
                        'wind_direction': weather_data.get('wind_direction'),
                        'wind_level': weather_data.get('wind_level'),
                        'crawled_at': timezone.now(),
                    }
                )
        
        logger.info(f'Successfully crawled weather for {city.name}')
        return True
