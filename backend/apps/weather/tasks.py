"""
Celery tasks for weather crawling.
"""
import logging
from celery import shared_task
from .services import CrawlerService

logger = logging.getLogger('apps.weather')


@shared_task(bind=True, max_retries=3)
def crawl_all_cities_weather(self):
    """
    定时任务：爬取所有城市天气数据
    每6小时执行一次
    """
    try:
        logger.info('Starting scheduled weather crawl task')
        crawl_log = CrawlerService.crawl_all_cities()
        logger.info(f'Scheduled crawl completed: {crawl_log.success_count} success, {crawl_log.fail_count} failed')
        return {
            'status': crawl_log.status,
            'success_count': crawl_log.success_count,
            'fail_count': crawl_log.fail_count
        }
    except Exception as e:
        logger.error(f'Scheduled crawl task failed: {e}')
        raise self.retry(exc=e, countdown=60 * 5)  # 5分钟后重试


@shared_task
def crawl_single_city_weather(city_id):
    """
    单个城市天气爬取任务
    """
    try:
        logger.info(f'Starting crawl task for city {city_id}')
        CrawlerService.crawl_single_city(city_id)
        logger.info(f'Crawl task completed for city {city_id}')
        return {'status': 'success', 'city_id': city_id}
    except Exception as e:
        logger.error(f'Crawl task failed for city {city_id}: {e}')
        return {'status': 'failed', 'city_id': city_id, 'error': str(e)}
