"""
智慧農場 Sensor Application (SA)
================================

根據 IoTtalk 架構：
- IDF (Input Data Function): 設備「輸出」資料給 IoTtalk（感測器資料）
- ODF (Output Data Function): 設備從 IoTtalk「接收」資料（控制指令/其他設備資料）

本設備的功能：
- ODF 接收：溫度、天氣、土壤濕度、降雨機率（來自其他感測器設備）
- IDF 輸出：灒水器狀態（供其他設備/應用使用）

WebSocket 伺服器：
- 與前端 farm.html 通訊，即時更新顯示狀態
"""

import random
import json
import asyncio
import threading
from datetime import datetime

# 嘗試導入 websockets
try:
    import websockets
    from websockets.server import serve as ws_serve
    WEBSOCKETS_AVAILABLE = True
except ImportError:
    WEBSOCKETS_AVAILABLE = False
    print("[警告] websockets 套件未安裝，請執行: pip install websockets")

# ============== IoTtalk 設定 ==============
ServerURL = 'https://class.iottalk.tw'
MQTT_broker = 'iot.iottalk.tw'
MQTT_port = 1883
MQTT_encryption = False
MQTT_User = 'iottalk'
MQTT_PW = 'iottalk2023'

device_model = 'DataServer'
device_id = None
device_name = 'Smart_Farm'
exec_interval = 1

# IDF: 設備輸出的資料（發送給 IoTtalk）- 智慧農場不需要發送資料
IDF_list = []

# ODF: 設備接收的資料（從 IoTtalk 接收，對應 MWS_crawler 的 IDF）
# - Temperature1-O: 接收溫度資料 (°C)
# - SoilTemp1-O: 接收土壤濕度 0-10cm (%)
# - RainMeter-O: 接收天氣狀況 (0=sunny, 1=cloudy, 2=rainy)
# - Humidity1-O: 接收降雨機率 (%)
ODF_list = ['Temperature1-O', 'SoilTemp1-O', 'RainMeter-O', 'Humidity1-O']

# ============== 全域狀態 ==============
farm_state = {
    'temperature': 25.0,        # 氣溫 (°C)
    'weather': 'sunny',         # 天氣狀況: sunny, cloudy, rainy
    'soil_moisture': 50.0,      # 土壤濕度 (%)
    'rain_probability': 0.0,    # 降雨機率 (%)
    'sprinkler_on': False,      # 灑水器狀態
    'auto_mode': True,          # 自動灑水模式
    'last_update': None
}

# WebSocket 相關
connected_clients = set()
ws_loop = None  # asyncio event loop for websocket

# ============== 灒水判斷邏輯 ==============
def should_sprinkle():
    """
    智慧灌溉判斷邏輯：
    - 如果正在下雨（rainy），不需要灑水
    - 如果降雨機率高於 70%，不需要灑水（快下雨了）
    - 如果土壤濕度低於 30%，需要灒水
    - 如果氣溫高於 35°C 且土壤濕度低於 50%，需要灑水
    """
    state = farm_state
    
    # 正在下雨，不需要灑水
    if state['weather'] == 'rainy':
        print("[判斷] 🌧️ 正在下雨，不需要灑水")
        return False
    
    # 降雨機率高，不需要灒水
    if state['rain_probability'] > 70:
        print(f"[判斷] ☔ 降雨機率 {state['rain_probability']:.1f}% > 70%，不需要灒水")
        return False
    
    # 土壤濕度過低，需要灒水
    if state['soil_moisture'] < 30:
        print(f"[判斷] 🏜️ 土壤濕度 {state['soil_moisture']:.1f}% < 30%，需要灒水")
        return True
    
    # 高溫且土壤偏乾，需要灒水
    if state['temperature'] > 35 and state['soil_moisture'] < 50:
        print(f"[判斷] 🔥 高溫 {state['temperature']:.1f}°C 且土壤濕度 {state['soil_moisture']:.1f}% < 50%，需要灒水")
        return True
    
    print("[判斷] ✅ 條件正常，不需要灑水")
    return False


def update_sprinkler_status():
    """根據判斷邏輯更新灑水器狀態，並通知前端"""
    if farm_state['auto_mode']:
        new_status = should_sprinkle()
        if new_status != farm_state['sprinkler_on']:
            farm_state['sprinkler_on'] = new_status
            print(f"[灒水器] {'開啟 💦' if new_status else '關閉 🚫'}")
    
    # 廣播狀態到前端
    broadcast_state_sync()
    
    return farm_state['sprinkler_on']


# ============== WebSocket 伺服器 ==============
def broadcast_state_sync():
    """同步方式廣播狀態（從非 async 函數調用）"""
    global ws_loop
    if ws_loop and connected_clients and WEBSOCKETS_AVAILABLE:
        try:
            asyncio.run_coroutine_threadsafe(broadcast_state(), ws_loop)
        except Exception as e:
            print(f"[WebSocket] 廣播錯誤: {e}")


async def broadcast_state():
    """廣播當前狀態給所有連接的客戶端"""
    if connected_clients:
        message = json.dumps({
            'type': 'state_update',
            'data': farm_state
        })
        # 複製一份避免遍歷時修改
        clients_copy = list(connected_clients)
        for client in clients_copy:
            try:
                await client.send(message)
            except:
                connected_clients.discard(client)


async def handle_client(websocket):
    """處理 WebSocket 客戶端連接"""
    connected_clients.add(websocket)
    print(f"\n[WebSocket] ✅ 新客戶端連接，當前連接數: {len(connected_clients)}")
    
    try:
        # 發送當前狀態
        await websocket.send(json.dumps({
            'type': 'state_update',
            'data': farm_state
        }))
        
        async for message in websocket:
            try:
                data = json.loads(message)
                print(f"\n[WebSocket] 📩 收到前端訊息: {data}")
                
                if data.get('type') == 'toggle_sprinkler':
                    # 手動控制灒水器
                    farm_state['auto_mode'] = False
                    farm_state['sprinkler_on'] = data.get('value', not farm_state['sprinkler_on'])
                    print(f"[控制] 🚿 手動{'開啟' if farm_state['sprinkler_on'] else '關閉'}灒水器")
                    await broadcast_state()
                    
                elif data.get('type') == 'set_auto_mode':
                    # 設定自動模式
                    farm_state['auto_mode'] = data.get('value', True)
                    print(f"[控制] 🤖 自動模式: {'開啟' if farm_state['auto_mode'] else '關閉'}")
                    if farm_state['auto_mode']:
                        update_sprinkler_status()
                    await broadcast_state()
                    
                elif data.get('type') == 'simulate_data':
                    # 模擬資料（用於測試）
                    simulate_sensor_data()
                    update_sprinkler_status()
                    
            except json.JSONDecodeError:
                print(f"[WebSocket] ⚠️ 無效的 JSON 訊息: {message}")
                
    except Exception as e:
        print(f"[WebSocket] 連接錯誤: {e}")
    finally:
        connected_clients.discard(websocket)
        print(f"\n[WebSocket] ❌ 客戶端斷開，當前連接數: {len(connected_clients)}")


def start_websocket_server():
    """啟動 WebSocket 伺服器（在獨立執行緒中運行）"""
    global ws_loop
    
    if not WEBSOCKETS_AVAILABLE:
        print("[WebSocket] websockets 套件未安裝，無法啟動伺服器")
        return
    
    ws_loop = asyncio.new_event_loop()
    asyncio.set_event_loop(ws_loop)
    
    async def main():
        async with ws_serve(handle_client, "localhost", 8765):
            print("[WebSocket] 🚀 伺服器啟動於 ws://localhost:8765")
            await asyncio.Future()  # 永遠運行
    
    try:
        ws_loop.run_until_complete(main())
    except Exception as e:
        print(f"[WebSocket] 伺服器錯誤: {e}")


# ============== 模擬資料（測試用）==============
def simulate_sensor_data():
    """產生模擬的感測器資料"""
    farm_state['temperature'] = round(random.uniform(15, 40), 1)
    farm_state['weather'] = random.choice(['sunny', 'cloudy', 'rainy'])
    farm_state['soil_moisture'] = round(random.uniform(10, 90), 1)
    farm_state['rain_probability'] = round(random.uniform(0, 100), 1)
    farm_state['last_update'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    print(f"\n[模擬資料] 🌡️ 溫度: {farm_state['temperature']}°C")
    print(f"[模擬資料] 🌤️ 天氣: {farm_state['weather']}")
    print(f"[模擬資料] 💧 土壤濕度: {farm_state['soil_moisture']}%")
    print(f"[模擬資料] 🌧️ 降雨機率: {farm_state['rain_probability']}%")


# ============== ODF 函數（從 IoTtalk 接收資料）==============


def Temperature1_O(data: list):
    """
    接收溫度資料 (ODF)
    當從 IoTtalk 收到溫度資料時，更新狀態並判斷是否需要灣水
    """
    if data and len(data) > 0:
        try:
            farm_state['temperature'] = float(data[0])
            farm_state['last_update'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            print(f"[Temperature1-O] 🌡️ 收到溫度: {farm_state['temperature']}°C")
            update_sprinkler_status()
        except (ValueError, TypeError) as e:
            print(f"[Temperature1-O] ⚠️ 資料格式錯誤: {e}")


def RainMeter_O(data: list):
    """
    接收天氣狀況資料 (ODF)
    數字編碼: 0=sunny, 1=cloudy, 2=rainy
    """
    if data and len(data) > 0:
        try:
            weather_value = data[0]
            weather_map = {0: 'sunny', 1: 'cloudy', 2: 'rainy'}
            farm_state['weather'] = weather_map.get(int(weather_value), 'sunny')
            
            farm_state['last_update'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            print(f"[RainMeter-O] 🌤️ 收到天氣: {farm_state['weather']} (code: {weather_value})")
            update_sprinkler_status()
        except (ValueError, TypeError) as e:
            print(f"[RainMeter-O] ⚠️ 資料格式錯誤: {e}")


def SoilTemp1_O(data: list):
    """
    接收土壤濕度資料 (ODF)
    數值範圍：0-100%
    """
    if data and len(data) > 0:
        try:
            farm_state['soil_moisture'] = float(data[0])
            farm_state['last_update'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            print(f"[SoilTemp1-O] 💧 收到土壤濕度: {farm_state['soil_moisture']}%")
            update_sprinkler_status()
        except (ValueError, TypeError) as e:
            print(f"[SoilTemp1-O] ⚠️ 資料格式錯誤: {e}")


def Humidity1_O(data: list):
    """
    接收降雨機率資料 (ODF)
    數值範圍：0-100%
    """
    if data and len(data) > 0:
        try:
            farm_state['rain_probability'] = float(data[0])
            farm_state['last_update'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            print(f"[Humidity1-O] 🌧️ 收到降雨機率: {farm_state['rain_probability']}%")
            update_sprinkler_status()
        except (ValueError, TypeError) as e:
            print(f"[Humidity1-O] ⚠️ 資料格式錯誤: {e}")


# ============== 設備註冊回調 ==============
def on_register(r):
    """設備註冊成功後的回調"""
    print(f'\n{"="*50}')
    print(f'🌾 智慧農場設備已註冊')
    print(f'📛 設備名稱: {r["d_name"]}')
    print(f'{"="*50}\n')
    
    # 初始化時間戳
    farm_state['last_update'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    # 啟動 WebSocket 伺服器（在新執行緒中）
    ws_thread = threading.Thread(target=start_websocket_server, daemon=True)
    ws_thread.start()
    print("[SA] WebSocket 執行緒已啟動")
    print("[SA] 請在瀏覽器開啟 html/farm.html 連接前端\n")


