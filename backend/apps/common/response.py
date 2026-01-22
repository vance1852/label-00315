"""
Standardized API response utilities.
"""
from django.http import JsonResponse


class ApiResponse:
    """统一 API 响应格式"""
    
    @staticmethod
    def success(data=None, message='操作成功'):
        return JsonResponse({
            'success': True,
            'message': message,
            'data': data
        })
    
    @staticmethod
    def error(message='操作失败', code=400, data=None):
        return JsonResponse({
            'success': False,
            'message': message,
            'data': data
        }, status=code)
    
    @staticmethod
    def paginated(queryset, page, page_size, serializer_func):
        """分页响应"""
        from django.core.paginator import Paginator, EmptyPage
        
        paginator = Paginator(queryset, page_size)
        try:
            page_obj = paginator.page(page)
        except EmptyPage:
            page_obj = paginator.page(paginator.num_pages)
        
        return JsonResponse({
            'success': True,
            'message': '查询成功',
            'data': {
                'items': [serializer_func(item) for item in page_obj],
                'total': paginator.count,
                'page': page_obj.number,
                'page_size': page_size,
                'total_pages': paginator.num_pages
            }
        })
