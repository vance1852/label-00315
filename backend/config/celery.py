"""
Celery configuration for weather service project.
"""
import os
from celery import Celery
from celery.schedules import crontab

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

app = Celery('weather_service')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()

# 定时任务配置
app.conf.beat_schedule = {
    'crawl-weather-every-6-hours': {
        'task': 'apps.weather.tasks.crawl_all_cities_weather',
        'schedule': crontab(hour='*/6', minute=0),
    },
}
