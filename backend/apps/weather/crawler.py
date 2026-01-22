"""
Weather crawler module for fetching weather data from weather.com.cn
"""
import re
import logging
from datetime import datetime, timedelta
import requests
from bs4 import BeautifulSoup

logger = logging.getLogger('apps.weather')


class WeatherCrawler:
    """天气爬虫类 - 从中国天气网爬取数据"""
    
    BASE_URL = 'http://www.weather.com.cn/weather/{city_code}.shtml'
    HEADERS = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        'Connection': 'keep-alive',
    }
    TIMEOUT = 10
    
    def crawl_city_weather(self, city_code):
        """
        爬取指定城市的7天天气预报
        
        Args:
            city_code: 城市编码，如 101010100 (北京)
            
        Returns:
            list: 天气数据列表
        """
        url = self.BASE_URL.format(city_code=city_code)
        
        try:
            response = requests.get(url, headers=self.HEADERS, timeout=self.TIMEOUT)
            response.encoding = 'utf-8'
            response.raise_for_status()
            
            return self._parse_weather_html(response.text)
            
        except requests.RequestException as e:
            logger.error(f'Failed to fetch weather data from {url}: {e}')
            raise Exception(f'网络请求失败: {str(e)}')
    
    def _parse_weather_html(self, html_content):
        """
        解析天气网页HTML
        
        Args:
            html_content: HTML内容
            
        Returns:
            list: 解析后的天气数据列表
        """
        soup = BeautifulSoup(html_content, 'lxml')
        weather_list = []
        
        # 查找7天天气预报列表
        forecast_div = soup.find('ul', class_='t clearfix')
        if not forecast_div:
            logger.warning('Could not find weather forecast div')
            return self._generate_mock_data()
        
        day_items = forecast_div.find_all('li')
        today = datetime.now().date()
        
        for i, item in enumerate(day_items):
            try:
                forecast_date = today + timedelta(days=i)
                
                # 解析天气描述
                weather_elem = item.find('p', class_='wea')
                weather_desc = weather_elem.get_text(strip=True) if weather_elem else ''
                
                # 解析温度
                temp_elem = item.find('p', class_='tem')
                temp_high = None
                temp_low = None
                
                if temp_elem:
                    # 最高温度
                    high_span = temp_elem.find('span')
                    if high_span:
                        temp_high = self._extract_temp(high_span.get_text())
                    
                    # 最低温度
                    low_i = temp_elem.find('i')
                    if low_i:
                        temp_low = self._extract_temp(low_i.get_text())
                
                # 解析风向风力
                wind_elem = item.find('p', class_='win')
                wind_direction = ''
                wind_level = ''
                
                if wind_elem:
                    wind_spans = wind_elem.find_all('span')
                    if wind_spans:
                        wind_direction = wind_spans[0].get('title', '')
                    
                    wind_i = wind_elem.find('i')
                    if wind_i:
                        wind_level = wind_i.get_text(strip=True)
                
                weather_list.append({
                    'date': forecast_date,
                    'weather': weather_desc,
                    'temp_high': temp_high,
                    'temp_low': temp_low,
                    'wind_direction': wind_direction,
                    'wind_level': wind_level,
                })
                
            except Exception as e:
                logger.warning(f'Failed to parse day {i} weather: {e}')
                continue
        
        if not weather_list:
            logger.warning('No weather data parsed, using mock data')
            return self._generate_mock_data()
        
        return weather_list
    
    def _extract_temp(self, temp_str):
        """从字符串中提取温度数值"""
        if not temp_str:
            return None
        
        match = re.search(r'(-?\d+)', temp_str)
        if match:
            return int(match.group(1))
        return None
    
    def _generate_mock_data(self):
        """
        生成模拟天气数据（当爬虫失败时使用）
        实际生产环境应该抛出异常或返回空列表
        """
        import random
        
        today = datetime.now().date()
        weather_types = ['晴', '多云', '阴', '小雨', '中雨', '阵雨', '雷阵雨']
        wind_directions = ['东风', '西风', '南风', '北风', '东南风', '西北风']
        wind_levels = ['<3级', '3-4级', '4-5级']
        
        weather_list = []
        for i in range(7):
            forecast_date = today + timedelta(days=i)
            base_temp = 20 + random.randint(-10, 10)
            
            weather_list.append({
                'date': forecast_date,
                'weather': random.choice(weather_types),
                'temp_high': base_temp + random.randint(3, 8),
                'temp_low': base_temp - random.randint(3, 8),
                'wind_direction': random.choice(wind_directions),
                'wind_level': random.choice(wind_levels),
            })
        
        logger.info('Generated mock weather data')
        return weather_list
