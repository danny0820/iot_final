import random 

ServerURL = 'https://class.iottalk.tw' #For example: 'https://DomainName'
MQTT_broker = 'iot.iottalk.tw' # MQTT Broker address, for example: 'DomainName' or None = no MQTT support
MQTT_port = 1883
MQTT_encryption = False
MQTT_User = 'iottalk'
MQTT_PW = 'iottalk2023'

device_model = 'Module2'
# 資料欄位對應:
# Temperature1: 溫度 (°C)
# SoilTemp-I: 土壤溫度 0-10cm (%)
# RainMeter: 天氣狀況 (0=sunny, 1=cloudy, 2=rainy)
# Humidity1: 降雨機率 (%)
IDF_list = ['Temperature1', 'SoilTemp-I', 'RainMeter', 'Humidity1']
# ODF_list = ['Dummy_Control']
device_id = '314834006'
device_name = None
exec_interval = 1

temperature = []
weather_status = []
rain_probability = []
soil_moisture = []

def Temperature1():
    if len(temperature) > 0:
        print('temperature:', temperature)
        val = temperature.pop(0)
        try:
            return float(val) if val and val != '-' else None
        except:
            return None
    else:
        return None

def RainMeter():
    """天氣狀況 (使用 RainMeter 欄位傳送): 0=sunny, 1=cloudy, 2=rainy"""
    if len(weather_status) > 0:
        print('weather_status:', weather_status)
        val = weather_status.pop(0)
        # 轉換天氣狀況為數字
        weather_map = {'sunny': 0, 'cloudy': 1, 'rainy': 2}
        return weather_map.get(val, 0)
    else:
        return None

def Humidity1():
    """降雨機率 (使用 Humidity1 欄位傳送): 0-100%"""
    if len(rain_probability) > 0:
        print('rain_probability:', rain_probability)
        val = rain_probability.pop(0)
        try:
            return float(val) if val else None
        except:
            return None
    else:
        return None

def SoilTemp_I():
    if len(soil_moisture) > 0:
        print('soil_moisture:', soil_moisture)
        val = soil_moisture.pop(0)
        try:
            return float(val) if val and val != '-' else None
        except:
            return None
    else:
        return None

def on_register(r):
    print(f'Device name: {r["d_name"]}')
    
    global temperature, weather_status, rain_probability, soil_moisture

    import time
    from bs4 import BeautifulSoup
    from selenium import webdriver
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    import datetime
    import re

    driver = None
    retry_count = 0
    max_retries = 3

    while True:
        # 農業氣象網站 - 土壤濕度
        agr_url = 'https://agr.cwa.gov.tw/'
        # 氣象署鄉鎮預報 - 雲林縣麥寮鄉 (溫度、天氣、降雨機率)
        town_url = 'https://www.cwa.gov.tw/V8/C/W/Town/Town.html?TID=1000913'
        
        try:
            # 如果 driver 還活著，重用它；否則創建新的
            if driver is None:
                print('[SA] Creating new WebDriver...')
                service = Service(executable_path=r"./chromedriver-win64/chromedriver.exe")
                driver = webdriver.Chrome(service=service)
                retry_count = 0
            
            # === 爬取氣象署鄉鎮預報 (溫度、天氣狀況、降雨機率) ===
            print(f'[SA] Fetching {town_url}...')
            driver.get(town_url)
            time.sleep(3)  # 等待頁面載入
            
            town_soup = BeautifulSoup(driver.page_source, features='lxml')
            
            # 查找表格中的資料
            try:
                # 找到所有的 tr 元素
                table_rows = town_soup.find_all('tr')
                
                # 找溫度那一列
                for row in table_rows:
                    th = row.find('th')
                    if th and '溫度' in th.get_text():
                        tds = row.find_all('td')
                        if tds and len(tds) > 0:
                            # 取第一個時段的溫度
                            temp_text = tds[0].get_text(strip=True)
                            # 使用更精確的正則表達式，匹配溫度數字和°C之間
                            temp_match = re.search(r'(\d{1,2})˚?°?[C]?', temp_text)
                            if temp_match:
                                temperature.append(temp_match.group(1))
                                print(f'[SA] temperature: {temp_match.group(1)}°C')
                        break
                
                # 找天氣狀況那一列
                for row in table_rows:
                    th = row.find('th')
                    if th and '天氣狀況' in th.get_text():
                        tds = row.find_all('td')
                        if tds and len(tds) > 0:
                            # 取第一個時段的天氣
                            weather_text = tds[0].get_text(strip=True)
                            # 也檢查 img 標籤的 alt 屬性
                            weather_img = tds[0].find('img')
                            if weather_img and weather_img.get('alt'):
                                weather_text = weather_img.get('alt')
                            
                            # 判斷天氣類型
                            if '雨' in weather_text or '陣雨' in weather_text:
                                weather = 'rainy'
                            elif '雲' in weather_text or '陰' in weather_text or '多雲' in weather_text:
                                weather = 'cloudy'
                            else:
                                weather = 'sunny'
                            weather_status.append(weather)
                            print(f'[SA] weather: {weather} ({weather_text})')
                        break
                
                # 找降雨機率那一列
                for row in table_rows:
                    th = row.find('th')
                    if th and '降雨機率' in th.get_text():
                        tds = row.find_all('td')
                        if tds and len(tds) > 0:
                            # 取第一個時段的降雨機率
                            rain_text = tds[0].get_text(strip=True)
                            rain_match = re.search(r'(\d+)%?', rain_text)
                            if rain_match:
                                rain_probability.append(rain_match.group(1))
                                print(f'[SA] rain_probability: {rain_match.group(1)}%')
                        break
                        
            except Exception as e:
                print(f'[SA] Failed to extract town forecast data: {e}')
            
            # === 爬取農業氣象網站 (土壤濕度) ===
            print(f'[SA] Fetching {agr_url}...')
            driver.get(agr_url)
            time.sleep(2)
            
            agr_soup = BeautifulSoup(driver.page_source, features='lxml')
            
            # 從詳細時間序列表提取土壤濕度 (0-10cm深度)
            try:
                soil_div = agr_soup.find('div', {'data': 'H_VMC010'})
                if soil_div:
                    soil_val = soil_div.get_text(strip=True)
                    if soil_val and soil_val != '-':
                        soil_moisture.append(soil_val)
                        print(f'[SA] soil_moisture (0-10cm): {soil_val}%')
                else:
                    print('[SA] Warning: Could not find soil moisture div (H_VMC010)')
            except Exception as e:
                print(f'[SA] Failed to extract soil_moisture: {e}')
            
            print(f'[SA] Data collected at {datetime.datetime.now()}')
            retry_count = 0  # 重置重試計數
            
        except Exception as e:
            print(f'[SA] Exception during scraping: {type(e).__name__}: {str(e)[:100]}')
            retry_count += 1
            
            # 如果重試次數超過限制，重新創建 driver
            if retry_count >= max_retries:
                print(f'[SA] Retry count exceeded ({max_retries}), recreating WebDriver...')
                try:
                    if driver:
                        driver.quit()
                except:
                    pass
                driver = None
                retry_count = 0
        
        time.sleep(60)  # 每60秒更新一次
