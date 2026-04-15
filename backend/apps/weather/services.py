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
        user = None
        ip_address = ''
        user_agent = ''
        
        if request:
            user = request.user if request.user.is_authenticated else None
            ip_address = request.META.get('HTTP_X_FORWARDED_FOR', '').split(',')[0].strip()
            if not ip_address:
                ip_address = request.META.get('REMOTE_ADDR', '')
            user_agent = request.META.get('HTTP_USER_AGENT', '')[:500]
        
        QueryLog.objects.create(
            user=user,
            city_id=city_id,
            query_date=query_date,
            ip_address=ip_address,
            user_agent=user_agent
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
    def get_weather_compare(city_ids, start_date=None, end_date=None):
        """获取多城市天气对比数据"""
        from django.db.models import Q
        
        if not start_date:
            start_date = date.today()
        if not end_date:
            end_date = start_date + timedelta(days=6)
        
        weather_data = WeatherData.objects.select_related('city').filter(
            city_id__in=city_ids,
            forecast_date__gte=start_date,
            forecast_date__lte=end_date
        ).order_by('city_id', 'forecast_date')
        
        dates = []
        current = start_date
        while current <= end_date:
            dates.append(current.strftime('%Y-%m-%d'))
            current += timedelta(days=1)
        
        result = {}
        for city_id in city_ids:
            result[city_id] = {
                'city': None,
                'weather_list': []
            }
        
        for wd in weather_data:
            if result[wd.city_id]['city'] is None:
                result[wd.city_id]['city'] = wd.city.to_dict()
            result[wd.city_id]['weather_list'].append(wd.to_dict())
        
        cities_data = []
        for city_id in city_ids:
            city_data = result[city_id]
            if city_data['city'] is not None:
                weather_dict = {w['forecast_date']: w for w in city_data['weather_list']}
                ordered_weather = []
                for d in dates:
                    ordered_weather.append(weather_dict.get(d, {
                        'forecast_date': d,
                        'temp_high': None,
                        'temp_low': None,
                        'weather_desc': None,
                        'wind_direction': None,
                        'wind_level': None
                    }))
                city_data['weather_list'] = ordered_weather
                cities_data.append(city_data)
        
        return {
            'dates': dates,
            'cities': cities_data
        }
    
    @staticmethod
    def get_top_cities(limit=5):
        """获取热门查询城市 TOP N"""
        from django.db.models import Count
        
        return QueryLog.objects.values(
            'city_id', 'city__name'
        ).annotate(
            query_count=Count('id')
        ).order_by('-query_count')[:limit]
    
    @staticmethod
    def log_compare_query(city_ids, request):
        """记录多城市对比查询日志"""
        for city_id in city_ids:
            WeatherService.log_query(city_id, date.today(), request)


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
