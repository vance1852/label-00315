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
    TODAY_URL = 'http://www.weather.com.cn/weather1d/{city_code}.shtml'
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
            
            weather_list = self._parse_weather_html(response.text)
            
            # 从1日详情页获取当天完整数据
            today_data = self._crawl_today_weather(city_code)
            if today_data and weather_list:
                # 用当天详情页数据补充/覆盖7日页面的当天数据
                weather_list[0]['temp_high'] = today_data.get('temp_high') or weather_list[0].get('temp_high')
                weather_list[0]['temp_low'] = today_data.get('temp_low') or weather_list[0].get('temp_low')
                if today_data.get('weather'):
                    weather_list[0]['weather'] = today_data['weather']
            
            return weather_list
            
        except requests.RequestException as e:
            logger.error(f'Failed to fetch weather data from {url}: {e}')
            raise Exception(f'网络请求失败: {str(e)}')
    
    def _crawl_today_weather(self, city_code):
        """
        从1日详情页爬取当天完整天气数据
        
        Args:
            city_code: 城市编码
            
        Returns:
            dict: 当天天气数据，包含 temp_high, temp_low, weather
        """
        url = self.TODAY_URL.format(city_code=city_code)
        
        try:
            response = requests.get(url, headers=self.HEADERS, timeout=self.TIMEOUT)
            response.encoding = 'utf-8'
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'lxml')
            result = {}
            
            # 解析当天天气详情
            # 查找温度信息 - 通常在 class="today" 或类似结构中
            today_div = soup.find('div', class_='today')
            if today_div:
                # 尝试获取最高温和最低温
                temp_high_elem = today_div.find('span', class_='high')
                temp_low_elem = today_div.find('span', class_='low')
                
                if temp_high_elem:
                    result['temp_high'] = self._extract_temp(temp_high_elem.get_text())
                if temp_low_elem:
                    result['temp_low'] = self._extract_temp(temp_low_elem.get_text())
            
            # 备用方案：从页面中查找温度数据
            if not result.get('temp_high') or not result.get('temp_low'):
                # 查找所有 class="tem" 的 p 元素，通常第一个是最高温，第二个是最低温
                tem_elems = soup.find_all('p', class_='tem')
                if len(tem_elems) >= 2:
                    # 第一个是最高温，第二个是最低温
                    result['temp_high'] = self._extract_temp(tem_elems[0].get_text())
                    result['temp_low'] = self._extract_temp(tem_elems[1].get_text())
                elif len(tem_elems) == 1:
                    tem_div = tem_elems[0]
                    high_span = tem_div.find('span')
                    low_i = tem_div.find('i')
                    if high_span:
                        result['temp_high'] = self._extract_temp(high_span.get_text())
                    if low_i:
                        result['temp_low'] = self._extract_temp(low_i.get_text())
            
            # 再次备用：从 script 中提取数据
            if not result.get('temp_high') or not result.get('temp_low'):
                scripts = soup.find_all('script')
                for script in scripts:
                    script_text = script.string or ''
                    # 查找类似 "high":"28℃" 的模式
                    high_match = re.search(r'"high"\s*:\s*"(-?\d+)', script_text)
                    low_match = re.search(r'"low"\s*:\s*"(-?\d+)', script_text)
                    if high_match:
                        result['temp_high'] = int(high_match.group(1))
                    if low_match:
                        result['temp_low'] = int(low_match.group(1))
                    if result.get('temp_high') and result.get('temp_low'):
                        break
            
            # 获取天气描述
            wea_elem = soup.find('p', class_='wea')
            if wea_elem:
                result['weather'] = wea_elem.get_text(strip=True)
            
            logger.info(f'Today weather data for {city_code}: {result}')
            return result
            
        except Exception as e:
            logger.warning(f'Failed to fetch today weather from {url}: {e}')
            return None
    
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
            logger.error('Could not find weather forecast div in HTML')
            raise Exception('页面解析失败：未找到天气预报数据')
        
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
            logger.error('No weather data parsed from HTML')
            raise Exception('页面解析失败：未能提取天气数据')
        
        return weather_list
    
    def _extract_temp(self, temp_str):
        """从字符串中提取温度数值"""
        if not temp_str:
            return None
        
        match = re.search(r'(-?\d+)', temp_str)
        if match:
            return int(match.group(1))
        return None
