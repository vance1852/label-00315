"""
Weather models for storing city and weather data.
"""
from django.db import models
from apps.users.models import User


class City(models.Model):
    """城市模型"""
    
    name = models.CharField('城市名称', max_length=50, unique=True)
    code = models.CharField('城市编码', max_length=20, unique=True)
    province = models.CharField('省份', max_length=50, blank=True, null=True)
    is_active = models.BooleanField('是否启用', default=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    
    class Meta:
        db_table = 'weather_city'
        verbose_name = '城市'
        verbose_name_plural = verbose_name
        ordering = ['name']
    
    def __str__(self):
        return self.name
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'code': self.code,
            'province': self.province,
            'is_active': self.is_active,
        }


class WeatherData(models.Model):
    """天气数据模型"""
    
    city = models.ForeignKey(City, on_delete=models.CASCADE, verbose_name='城市')
    forecast_date = models.DateField('预报日期')
    temp_high = models.DecimalField('最高温度', max_digits=5, decimal_places=2, null=True)
    temp_low = models.DecimalField('最低温度', max_digits=5, decimal_places=2, null=True)
    weather_desc = models.CharField('天气描述', max_length=50, blank=True, null=True)
    wind_direction = models.CharField('风向', max_length=20, blank=True, null=True)
    wind_level = models.CharField('风力等级', max_length=20, blank=True, null=True)
    humidity = models.IntegerField('湿度', null=True)
    crawled_at = models.DateTimeField('爬取时间', null=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    
    class Meta:
        db_table = 'weather_weatherdata'
        verbose_name = '天气数据'
        verbose_name_plural = verbose_name
        unique_together = ['city', 'forecast_date']
        ordering = ['-forecast_date']
    
    def __str__(self):
        return f'{self.city.name} - {self.forecast_date}'
    
    def to_dict(self):
        return {
            'id': self.id,
            'city_id': self.city_id,
            'city_name': self.city.name,
            'forecast_date': self.forecast_date.strftime('%Y-%m-%d'),
            'temp_high': float(self.temp_high) if self.temp_high else None,
            'temp_low': float(self.temp_low) if self.temp_low else None,
            'weather_desc': self.weather_desc,
            'wind_direction': self.wind_direction,
            'wind_level': self.wind_level,
            'humidity': self.humidity,
            'crawled_at': self.crawled_at.strftime('%Y-%m-%d %H:%M:%S') if self.crawled_at else None,
        }


class QueryLog(models.Model):
    """查询日志模型"""
    
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, verbose_name='用户')
    city = models.ForeignKey(City, on_delete=models.CASCADE, verbose_name='城市')
    query_date = models.DateField('查询日期')
    ip_address = models.CharField('IP地址', max_length=45, blank=True, null=True)
    user_agent = models.CharField('User Agent', max_length=500, blank=True, null=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    
    class Meta:
        db_table = 'weather_querylog'
        verbose_name = '查询日志'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']
    
    def to_dict(self):
        return {
            'id': self.id,
            'user': self.user.username if self.user else '匿名',
            'city_name': self.city.name,
            'query_date': self.query_date.strftime('%Y-%m-%d'),
            'ip_address': self.ip_address,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
        }


class CrawlLog(models.Model):
    """爬虫日志模型"""
    
    STATUS_CHOICES = [
        ('running', '运行中'),
        ('success', '成功'),
        ('failed', '失败'),
    ]
    
    status = models.CharField('状态', max_length=20, choices=STATUS_CHOICES)
    success_count = models.IntegerField('成功数量', default=0)
    fail_count = models.IntegerField('失败数量', default=0)
    error_message = models.TextField('错误信息', blank=True, null=True)
    started_at = models.DateTimeField('开始时间', null=True)
    finished_at = models.DateTimeField('结束时间', null=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    
    class Meta:
        db_table = 'weather_crawllog'
        verbose_name = '爬虫日志'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']
    
    def to_dict(self):
        return {
            'id': self.id,
            'status': self.status,
            'status_display': self.get_status_display(),
            'success_count': self.success_count,
            'fail_count': self.fail_count,
            'error_message': self.error_message,
            'started_at': self.started_at.strftime('%Y-%m-%d %H:%M:%S') if self.started_at else None,
            'finished_at': self.finished_at.strftime('%Y-%m-%d %H:%M:%S') if self.finished_at else None,
            'duration': str(self.finished_at - self.started_at) if self.finished_at and self.started_at else None,
        }
