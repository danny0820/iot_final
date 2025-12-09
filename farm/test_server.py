"""
智慧農場測試伺服器（僅供前端測試用）
=====================================

這個腳本模擬 SA.py 的 WebSocket 伺服器功能，
用於在不連接 IoTtalk 平台的情況下測試前端 farm.html。

實際部署時：
1. 執行 python DAI.py 來運行 SA.py
2. SA.py 會自動啟動 WebSocket 伺服器
3. 前端頁面透過 WebSocket 連接到 SA.py

使用方法:
    python test_server.py

然後在瀏覽器中開啟 http://localhost:8080/farm.html
"""

import asyncio
import json
import random
import threading
import http.server
import socketserver
import os
from datetime import datetime

# 嘗試導入 websockets，如果沒有安裝則提示
try:
    import websockets
except ImportError:
    print("請先安裝 websockets 套件:")
    print("  pip install websockets")
    exit(1)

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

# WebSocket 連接的客戶端列表
connected_clients = set()


# ============== 灑水判斷邏輯 ==============
def should_sprinkle():
    """
    智慧灌溉判斷邏輯：
    - 如果土壤濕度低於 30%，需要灑水
    - 如果降雨機率高於 70%，不需要灑水（快下雨了）
    - 如果正在下雨（rainy），不需要灑水
    - 如果氣溫高於 35°C 且土壤濕度低於 50%，需要灑水
    """
    state = farm_state
    
    # 正在下雨，不需要灑水
    if state['weather'] == 'rainy':
        print("[判斷] 🌧️ 正在下雨，不需要灑水")
        return False
    
    # 降雨機率高，不需要灒水
    if state['rain_probability'] > 70:
        print(f"[判斷] ☔ 降雨機率 {state['rain_probability']:.1f}% > 70%，不需要灑水")
        return False
    
    # 土壤濕度過低，需要灑水
    if state['soil_moisture'] < 30:
        print(f"[判斷] 🏜️ 土壤濕度 {state['soil_moisture']:.1f}% < 30%，需要灑水")
        return True
    
    # 高溫且土壤偏乾，需要灑水
    if state['temperature'] > 35 and state['soil_moisture'] < 50:
        print(f"[判斷] 🔥 高溫 {state['temperature']:.1f}°C 且土壤濕度 {state['soil_moisture']:.1f}% < 50%，需要灑水")
        return True
    
    print("[判斷] ✅ 條件正常，不需要灑水")
    return False


def update_sprinkler_status():
    """根據判斷邏輯更新灑水器狀態"""
    if farm_state['auto_mode']:
        old_status = farm_state['sprinkler_on']
        farm_state['sprinkler_on'] = should_sprinkle()
        if old_status != farm_state['sprinkler_on']:
            print(f"[灒水器] 狀態變更: {'開啟 💦' if farm_state['sprinkler_on'] else '關閉 🚫'}")
        print(f"[灒水器] 當前狀態: {'開啟 💦' if farm_state['sprinkler_on'] else '關閉 🚫'}")
    else:
        print(f"[灒水器] 手動模式，當前狀態: {'開啟 💦' if farm_state['sprinkler_on'] else '關閉 🚫'}")
    return farm_state['sprinkler_on']


# ============== 模擬資料 ==============
def simulate_sensor_data():
    """產生模擬的感測器資料"""
    # 隨機產生模擬資料
    farm_state['temperature'] = round(random.uniform(15, 40), 1)
    farm_state['weather'] = random.choice(['sunny', 'cloudy', 'rainy'])
    farm_state['soil_moisture'] = round(random.uniform(10, 90), 1)
    farm_state['rain_probability'] = round(random.uniform(0, 100), 1)
    farm_state['last_update'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    print(f"\n[模擬資料] 🌡️ 溫度: {farm_state['temperature']}°C")
    print(f"[模擬資料] 🌤️ 天氣: {farm_state['weather']}")
    print(f"[模擬資料] 💧 土壤濕度: {farm_state['soil_moisture']}%")
    print(f"[模擬資料] 🌧️ 降雨機率: {farm_state['rain_probability']}%")


# ============== WebSocket 伺服器 ==============
async def broadcast_state():
    """廣播當前狀態給所有連接的客戶端"""
    if connected_clients:
        message = json.dumps({
            'type': 'state_update',
            'data': farm_state
        })
        # 複製一份客戶端列表避免遍歷時修改
        clients_copy = list(connected_clients)
        for client in clients_copy:
            try:
                await client.send(message)
            except Exception:
                connected_clients.discard(client)


async def handle_client(websocket, path=None):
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
                print(f"\n[WebSocket] 📩 收到訊息: {data}")
                
                if data.get('type') == 'toggle_sprinkler':
                    # 手動控制灒水器
                    farm_state['auto_mode'] = False
                    farm_state['sprinkler_on'] = data.get('value', not farm_state['sprinkler_on'])
                    print(f"[控制] 🚿 灑水器狀態: {'開啟' if farm_state['sprinkler_on'] else '關閉'}")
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
                    await broadcast_state()
                    
            except json.JSONDecodeError:
                print(f"[WebSocket] ⚠️ 無效的 JSON 訊息: {message}")
                
    except websockets.exceptions.ConnectionClosed:
        pass
    finally:
        connected_clients.discard(websocket)
        print(f"\n[WebSocket] ❌ 客戶端斷開，當前連接數: {len(connected_clients)}")


async def websocket_server():
    """WebSocket 伺服器主函數"""
    server = await websockets.serve(handle_client, "localhost", 8765)
    print("[WebSocket] 🚀 伺服器啟動於 ws://localhost:8765")
    await server.wait_closed()


# ============== HTTP 伺服器 ==============
class CustomHandler(http.server.SimpleHTTPRequestHandler):
    """自訂 HTTP 處理器，設定正確的 Content-Type"""
    
    def __init__(self, *args, **kwargs):
        # 設定根目錄為 html 資料夾
        super().__init__(*args, directory="html", **kwargs)
    
    def end_headers(self):
        # 設定 CORS 標頭
        self.send_header('Access-Control-Allow-Origin', '*')
        super().end_headers()


def start_http_server():
    """啟動 HTTP 伺服器"""
    PORT = 8080
    with socketserver.TCPServer(("", PORT), CustomHandler) as httpd:
        print(f"[HTTP] 🌐 伺服器啟動於 http://localhost:{PORT}")
        print(f"[HTTP] 📄 請在瀏覽器開啟 http://localhost:{PORT}/farm.html")
        httpd.serve_forever()


# ============== 主程式 ==============
def main():
    print("=" * 60)
    print("    🌾 智慧農場測試伺服器 🌾")
    print("=" * 60)
    print()
    
    # 確保在正確的目錄
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)
    
    if not os.path.exists('html'):
        print("❌ 找不到 html 資料夾！")
        print("   請確保 test_server.py 與 html 資料夾在同一目錄")
        return
    
    # 初始化狀態
    farm_state['last_update'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    # 啟動 HTTP 伺服器（在新執行緒中）
    http_thread = threading.Thread(target=start_http_server, daemon=True)
    http_thread.start()
    
    print()
    print("提示:")
    print("  1. 在瀏覽器開啟 http://localhost:8000/farm.html")
    print("  2. 點擊「產生模擬資料」按鈕來測試自動灌溉判斷")
    print("  3. 切換「自動模式」開關來測試手動控制")
    print("  4. 按 Ctrl+C 停止伺服器")
    print()
    
    # 啟動 WebSocket 伺服器（主執行緒）
    try:
        asyncio.run(websocket_server())
    except KeyboardInterrupt:
        print("\n\n👋 伺服器已停止")


if __name__ == '__main__':
    main()
