"""
Common validators for request data.
"""
import re
from datetime import datetime, date


class ValidationError(Exception):
    """验证错误异常"""
    def __init__(self, message, field=None):
        self.message = message
        self.field = field
        super().__init__(message)


def validate_required(value, field_name):
    """验证必填字段"""
    if value is None or (isinstance(value, str) and not value.strip()):
        raise ValidationError(f'{field_name}不能为空', field_name)
    return value


def validate_date(value, field_name):
    """验证日期格式 YYYY-MM-DD"""
    if not value:
        return None
    
    if isinstance(value, (datetime, date)):
        return value if isinstance(value, date) else value.date()
    
    try:
        return datetime.strptime(value, '%Y-%m-%d').date()
    except ValueError:
        raise ValidationError(f'{field_name}格式错误，应为 YYYY-MM-DD', field_name)


def validate_positive_int(value, field_name, default=None):
    """验证正整数"""
    if value is None or value == '':
        return default
    
    try:
        int_value = int(value)
        if int_value <= 0:
            raise ValidationError(f'{field_name}必须为正整数', field_name)
        return int_value
    except (ValueError, TypeError):
        raise ValidationError(f'{field_name}必须为正整数', field_name)


def validate_city_name(value):
    """验证城市名称"""
    value = validate_required(value, '城市名称')
    if len(value) > 50:
        raise ValidationError('城市名称不能超过50个字符', 'name')
    return value.strip()


def validate_city_code(value):
    """验证城市编码"""
    value = validate_required(value, '城市编码')
    if not re.match(r'^\d{9}$', value):
        raise ValidationError('城市编码格式错误，应为9位数字', 'code')
    return value
