# 智慧農業 IoTtalk 專案說明文件

## 專案概述

本專案是一個智慧農業系統，透過 IoTtalk 平台串接感測器資料，根據環境條件自動判斷是否需要啟動灑水系統。

---

## 系統架構

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   IoTtalk 平台   │────▶│     SA.py       │────▶│   farm.html     │
│  (感測器資料)    │     │  (資料處理邏輯)  │     │   (前端顯示)    │
└─────────────────┘     └─────────────────┘     └─────────────────┘
         │                       │                       │
         │                       │                       │
    ODF 接收資料            WebSocket              3D 視覺化
    IDF 發送控制            傳送狀態              灑水器控制
```

---

## IDF/ODF 概念說明

### 重要：從 SA.py 角度理解

- **IDF (Input Device Function)**: SA.py **輸出到** IoTtalk 平台的資料
- **ODF (Output Device Function)**: SA.py **從** IoTtalk 平台**接收**的資料

這看起來可能有點反直覺，但記住：
- IDF 是「設備輸入到平台」= 設備的輸出
- ODF 是「平台輸出到設備」= 設備的輸入

---

## 資料格式說明

### ODF (從 IoTtalk 接收感測器資料)

SA.py 定義了以下 ODF，用於從 IoTtalk 平台接收感測器資料：

| ODF 名稱 | 資料類型 | 範圍/值 | 說明 |
|---------|---------|---------|------|
| `Temperature1-O` | float | -10 ~ 50 | 氣溫（攝氏度） |
| `RainMeter-O` | int | 0, 1, 2 | 天氣狀況（0=sunny, 1=cloudy, 2=rainy） |
| `SoilTemp1-O` | float | 0 ~ 100 | 土壤濕度百分比 (0-10cm) |
| `Humidity1-O` | float | 0 ~ 100 | 降雨機率百分比 |

### IDF (發送控制指令到 IoTtalk)

本設備不發送資料到 IoTtalk，僅接收資料。`IDF_list = []`

---

## 灑水判斷邏輯

SA.py 中的 `should_sprinkle()` 函數實作了灑水判斷邏輯：

### 判斷條件

1. **天氣檢查（優先）**
   - 如果正在下雨 (`weather == "rainy"`) → **不灒水**
   - 如果降雨機率 > 70% → **不灒水**

2. **土壤濕度檢查**
   - 如果土壤濕度 >= 30% (且非高溫) → **不灒水**
   - 如果土壤濕度 < 30% → **需要灒水**

3. **高溫補水**
   - 如果氣溫 > 35°C 且土壤濕度 < 50% → **需要灒水**

### 判斷流程圖

```
開始判斷
    │
    ▼
┌────────────────┐
│ 是否正在下雨？  │
└────────────────┘
    │是            │否
    ▼              ▼
  不灑水    ┌────────────────┐
            │ 降雨機率 > 70%？│
            └────────────────┘
                │是         │否
                ▼           ▼
              不灑水  ┌────────────────┐
                      │ 土壤濕度 >= 30%？│
                      └────────────────┘
                          │是         │否
                          ▼           ▼
                   ┌────────────────┐  灑水
                   │ 溫度>35°C 且   │
                   │ 濕度<50%？     │
                   └────────────────┘
                       │是         │否
                       ▼           ▼
                     灑水       不灑水
```

---

## 資料串接詳細指南

### 第一步：了解 IoTtalk 平台架構

在 IoTtalk 平台上，資料透過「專案(Project)」連接：

```
┌─────────────────────────────────────────────────────────┐
│                    IoTtalk 專案                          │
│                                                         │
│  ┌─────────────┐           ┌─────────────┐             │
│  │ 感測器設備   │    連線    │  本專案設備  │             │
│  │ (提供資料)   │ ────────▶ │  (SA.py)    │             │
│  └─────────────┘           └─────────────┘             │
│        │                          │                     │
│        │                          │                     │
│  ┌─────▼─────┐           ┌───────▼──────┐             │
│  │    IDF     │    ═══▶   │     ODF      │             │
│  │Temperature │  Join連線  │ Temperature-I│             │
│  │ Weather    │           │  Weather-I   │             │
│  │ Soil...    │           │ SoilMoist-I  │             │
│  └───────────┘           └──────────────┘             │
└─────────────────────────────────────────────────────────┘
```

### 第二步：在平台上設定設備模型

1. **登入 IoTtalk 平台**: https://class.iottalk.tw

2. **選擇設備模型 (Device Model)**
   - 本專案使用 IoTtalk 內建的 `DataServer` 設備模型
   - 無需手動創建設備模型
   
3. **DataServer ODF 配置**:

   本設備使用 DataServer 的以下 ODF 欄位（接收資料）:
   ```
   - Temperature1-O (type: float) - 接收溫度
   - SoilTemp1-O (type: float) - 接收土壤濕度
   - RainMeter-O (type: int) - 接收天氣狀況
   - Humidity1-O (type: float) - 接收降雨機率
   ```
   
   **注意**: DataServer 使用 "-O" 後綴表示輸出到設備（ODF）

### 第三步：連接外部感測器

在 IoTtalk 專案編輯器中：

1. **拖曳感測器設備到畫布**（例如氣象站設備）

2. **拖曳 SA.py 設備到畫布**

3. **建立連線 (Join)**：
   ```
   Weather_Sensor.Temperature1  ──────▶  Smart_Farm.Temperature1-O
   Weather_Sensor.SoilTemp-I    ──────▶  Smart_Farm.SoilTemp1-O
   Weather_Sensor.RainMeter     ──────▶  Smart_Farm.RainMeter-O
   Weather_Sensor.Humidity1     ──────▶  Smart_Farm.Humidity1-O
   ```
   
   **設備名稱說明**：
   - `Weather_Sensor`: MWS_crawler 爬蟲設備（使用 Module2 模型）
   - `Smart_Farm`: 本專案農場設備（使用 DataServer 模型）

4. **點擊 Save 儲存專案**

### 第四步：資料格式對照

#### 感測器發送的資料格式

感測器的 IDF 函數需要回傳以下格式：

```python
# 溫度感測器 IDF
def Temperature():
    temp_value = read_temperature_sensor()  # 讀取實際感測器
    return (temp_value,)  # 必須是 tuple

# 天氣感測器 IDF
def Weather():
    weather_status = get_weather()  # "sunny", "cloudy", "rainy"
    return (weather_status,)

# 土壤濕度感測器 IDF
def SoilMoisture():
    moisture = read_soil_sensor()  # 0-100
    return (moisture,)

# 降雨機率 IDF
def RainProbability():
    prob = get_rain_forecast()  # 0-100
    return (prob,)
```

#### SA.py 接收到的資料格式

SA.py 的 ODF 函數會收到列表格式的資料：

```python
# Temperature1-O ODF
def Temperature1_O(data):
    # data 格式: [20.0]  (列表，包含一個浮點數)
    temperature = data[0]
    print(f"收到溫度: {temperature}°C")

# RainMeter-O ODF  
def RainMeter_O(data):
    # data 格式: [0]  (列表，包含一個整數：0=sunny, 1=cloudy, 2=rainy)
    weather_code = data[0]
    weather_map = {0: 'sunny', 1: 'cloudy', 2: 'rainy'}
    weather = weather_map.get(int(weather_code), 'sunny')
    print(f"收到天氣: {weather}")
```

### 第五步：修改 SA.py 設定

找到 SA.py 中的以下設定並確認：

```python
# === IoTtalk 伺服器設定 ===
ServerURL = 'https://class.iottalk.tw'

# === MQTT 設定 ===
MQTT_broker = 'iot.iottalk.tw'
MQTT_port = 1883
MQTT_encryption = False
MQTT_User = 'iottalk'
MQTT_PW = 'iottalk2023'

# === 設備識別碼 ===
device_model = 'DataServer'
device_id = None  # 自動生成
device_name = 'Smart_Farm'

# === ODF 清單 ===
ODF_list = ['Temperature1-O', 'SoilTemp1-O', 'RainMeter-O', 'Humidity1-O']
```

### 第六步：執行系統

```bash
# 方法 1: 透過 DAI.py 執行（推薦）
python DAI.py

# 方法 2: 直接執行 SA.py（測試用）
python SA.py
```

### 第七步：驗證資料流

1. **確認設備註冊成功**：
   - 終端機應顯示類似訊息：
   ```
   Device registered successfully
   WebSocket server started on ws://localhost:8765
   ```

2. **確認資料接收**：
   - 當感測器發送資料時，終端機會顯示：
   ```
   Received Temperature: 28.5
   Received Weather: sunny
   Sprinkler status: OFF
   ```

3. **確認前端顯示**：
   - 開啟 farm.html，應看到 3D 場景
   - 天氣效果應與接收的資料一致

### 第八步：自訂資料來源

如果你有自己的感測器設備，需要：

1. **實作感測器 SA.py**（另一個獨立程式）：

```python
# 你的感測器 SA.py 範例
from DAN import *

# 設備資訊
device_name = 'MySensor'
device_model = 'WeatherStation'

# IDF 清單（你的設備輸出這些資料）
IDF_list = ['Temperature', 'Weather', 'SoilMoisture', 'RainProbability']

# IDF 函數
def Temperature():
    value = your_temperature_sensor.read()
    return (value,)

def Weather():
    weather = your_weather_detector.get_status()
    return (weather,)

def SoilMoisture():
    moisture = your_soil_sensor.read()
    return (moisture,)

def RainProbability():
    prob = get_weather_api_forecast()
    return (prob,)
```

2. **在 IoTtalk 平台連接兩個設備**

---

## WebSocket 通訊協定

### 連接地址
```
ws://localhost:8765
```

### 訊息格式（SA.py → farm.html）

SA.py 發送 JSON 格式的農場狀態：

```json
{
    "type": "farm_state",
    "data": {
        "temperature": 28.5,
        "weather": "sunny",
        "soil_moisture": 45,
        "rain_probability": 20,
        "sprinkler": false
    }
}
```

### 前端處理範例

```javascript
const ws = new WebSocket('ws://localhost:8765');

ws.onmessage = function(event) {
    const message = JSON.parse(event.data);
    
    if (message.type === 'farm_state') {
        const data = message.data;
        
        // 更新溫度顯示
        updateTemperature(data.temperature);
        
        // 更新天氣效果
        updateWeatherEffect(data.weather);
        
        // 更新土壤濕度顯示
        updateSoilMoisture(data.soil_moisture);
        
        // 控制灒水器動畫
        if (data.sprinkler) {
            startSprinklerAnimation();
        } else {
            stopSprinklerAnimation();
        }
    }
};
```

---

## 測試模式（無需 IoTtalk）

### 使用 test_server.py 獨立測試

```bash
python test_server.py
```

這會啟動：
- HTTP 伺服器: http://localhost:8080
- WebSocket 伺服器: ws://localhost:8765

瀏覽器會自動開啟，可以測試完整功能。

---

## 正式運行模式（串接 IoTtalk）

### 完整運行流程

當正式連接 IoTtalk 平台時，**不需要執行 test_server.py**，SA.py 會自動啟動 WebSocket 伺服器。

### 步驟 1：啟動 SA.py

開啟終端機，進入專案目錄：

```powershell
cd c:\Users\Danny\Desktop\clone\Dummy_Device_IoTtalk_v1_py
python DAI.py
```

### 步驟 2：確認設備註冊成功

當設備在 IoTtalk 平台註冊成功後，終端機會顯示：

```
Device registered successfully
WebSocket server started on ws://localhost:8765
```

**重要**：等到看到這個訊息後，再開啟網頁！

### 步驟 3：開啟前端網頁

**方法 A：直接用檔案路徑開啟（最簡單）**

在瀏覽器網址列輸入：
```
file:///C:/Users/Danny/Desktop/clone/Dummy_Device_IoTtalk_v1_py/html/farm.html
```

**方法 B：使用 HTTP 伺服器（推薦）**

另開一個終端機視窗：
```powershell
cd c:\Users\Danny\Desktop\clone\Dummy_Device_IoTtalk_v1_py\html
python -m http.server 8080
```

然後在瀏覽器開啟：
```
http://localhost:8080/farm.html
```

### 步驟 4：確認連線狀態

網頁開啟後，應該會看到：
- 頁面左上角顯示「已連線」或類似狀態
- 3D 農場場景正常顯示
- 當 IoTtalk 發送資料時，網頁會即時更新

### 資料更新原理

```
┌──────────────────────────────────────────────────────────────┐
│                       完整資料流程                            │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  感測器設備        IoTtalk 平台        SA.py        網頁     │
│      │                 │                │            │       │
│      │   發送 IDF      │                │            │       │
│      │────────────────▶│                │            │       │
│      │                 │                │            │       │
│      │                 │   ODF 資料     │            │       │
│      │                 │───────────────▶│            │       │
│      │                 │                │            │       │
│      │                 │                │ 判斷灑水   │       │
│      │                 │                │────────────│       │
│      │                 │                │            │       │
│      │                 │                │ WebSocket  │       │
│      │                 │                │───────────▶│       │
│      │                 │                │            │       │
│      │                 │                │            │ 更新  │
│      │                 │                │            │ 畫面  │
│                                                              │
└──────────────────────────────────────────────────────────────┘
```

**流程說明**：
1. 感測器設備（如氣象站、土壤感測器）透過 IDF 發送資料到 IoTtalk 平台
2. IoTtalk 平台根據專案中的連線(Join)設定，將資料轉發給 SA.py 的 ODF
3. SA.py 的 ODF 函數（如 `Temperature_I`、`Weather_I`）接收資料
4. SA.py 更新 `farm_state` 字典，並執行 `should_sprinkle()` 判斷邏輯
5. 透過 WebSocket 將最新狀態廣播給所有連接的網頁
6. 網頁接收到資料後自動更新 3D 場景（天氣效果、灑水器等）

### 確認資料流正常的方法

1. **檢查 SA.py 終端機輸出**：
   ```
   Received Temperature: 28.5
   Received Weather: sunny
   Received SoilMoisture: 45.0
   Sprinkler status: OFF
   Broadcasting farm state to 1 clients
   ```

2. **檢查網頁 Console**（按 F12 開啟開發者工具）：
   ```
   WebSocket connected
   Received farm state: {temperature: 28.5, weather: "sunny", ...}
   ```

3. **觀察 3D 場景變化**：
   - 天氣改變時，雲層和光線會變化
   - 灑水器開啟時，會顯示灑水動畫

### 同時運行多個網頁

WebSocket 支援多個客戶端同時連線。你可以：
- 開啟多個瀏覽器分頁查看相同的農場狀態
- 所有網頁會同步更新

---

## 常見問題

### Q: ODF 函數沒有被呼叫？

1. 確認 IoTtalk 平台上的連線 (Join) 已正確建立
2. 確認感測器設備正在運行且發送資料
3. 檢查 ODF 函數名稱是否與平台設定完全一致

### Q: 如何新增感測器類型？

1. 在 SA.py 的 `ODF_list` 添加新項目
2. 創建對應的 ODF 函數
3. 在 `sensor_data` 字典中添加對應欄位
4. 在 `should_sprinkle()` 中使用新資料

### Q: WebSocket 連接失敗？

1. 確認 SA.py 或 test_server.py 正在運行
2. 檢查防火牆設定（端口 8765）
3. 確認前端的 WebSocket URL 正確

---

## 檔案結構

```
Dummy_Device_IoTtalk_v1_py/
├── SA.py               # 主要感測器應用程式
├── DAI.py              # Device Application Interface
├── DAN.py              # Device API for Network
├── csmapi.py           # CSM API 客戶端
├── Agent.py            # Agent 代理程式
├── test_server.py      # 測試伺服器
├── SA_README.md        # 本說明文件
├── README.md           # 原始 README
└── html/
    └── farm.html       # 前端 3D 視覺化頁面
```

---

## 版本資訊

- 專案版本：1.0.0
- 最後更新：2025-01
