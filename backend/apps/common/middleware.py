"""
Common middleware for request logging and exception handling.
"""
import logging
import traceback
import json
from django.http import JsonResponse
from django.utils.deprecation import MiddlewareMixin

logger = logging.getLogger('apps.common')


class RequestLoggingMiddleware(MiddlewareMixin):
    """记录所有请求的中间件"""
    
    def process_request(self, request):
        logger.info(
            f"Request: {request.method} {request.path} "
            f"IP: {self.get_client_ip(request)}"
        )
    
    def process_response(self, request, response):
        logger.info(
            f"Response: {request.method} {request.path} "
            f"Status: {response.status_code}"
        )
        return response
    
    @staticmethod
    def get_client_ip(request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR', 'unknown')


class ExceptionHandlerMiddleware(MiddlewareMixin):
    """全局异常处理中间件"""
    
    def process_exception(self, request, exception):
        logger.error(
            f"Exception occurred: {str(exception)}\n"
            f"Path: {request.path}\n"
            f"Traceback: {traceback.format_exc()}"
        )
        
        # API 请求返回 JSON 格式错误
        if request.path.startswith('/api/'):
            return JsonResponse({
                'success': False,
                'message': '服务器内部错误，请稍后重试',
                'error': str(exception) if logger.level <= logging.DEBUG else None
            }, status=500)
        
        # 页面请求让 Django 默认处理
        return None
