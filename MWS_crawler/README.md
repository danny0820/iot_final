# MWS Crawler (氣象資料爬蟲)

## 專案說明

本設備是智慧農業 IoTtalk 專案的氣象資料收集端，負責爬取中央氣象署的天氣預報資訊，並透過 IoTtalk 平台發送給智慧農場設備。

---

## 環境需求

### 必要套件安裝

```bash
pip install requests paho-mqtt~=2.1.0 selenium beautifulsoup4 lxml
```

### ChromeDriver 設定

- 本專案已包含 `chromedriver-win64` 資料夾
- 若需更新：從 [Chrome for Testing](https://googlechromelabs.github.io/chrome-for-testing/) 下載對應版本
- 確保 Chrome 瀏覽器已安裝

---

## 資料來源

### 中央氣象署鄉鎮預報
- **URL**: https://www.cwa.gov.tw/V8/C/W/Town/Town.html?TID=1000913
- **爬取資料**：
  - 溫度 (Temperature1)
  - 天氣狀況 (RainMeter: 0=晴天, 1=多雲, 2=雨天)
  - 降雨機率 (Humidity1)

### 農業氣象觀測網
- **URL**: https://agr.cwa.gov.tw/
- **爬取資料**：
  - 0-10cm 土壤濕度 (SoilTemp-I)

---

## IDF 輸出欄位

本設備使用 `Module2` 設備模型，透過 IDF 發送以下資料：

| IDF 名稱 | 資料類型 | 範圍/值 | 說明 |
|---------|---------|---------|------|
| `Temperature1` | float | -10 ~ 50 | 氣溫（攝氏度） |
| `SoilTemp-I` | float | 0 ~ 100 | 土壤濕度百分比 (0-10cm) |
| `RainMeter` | int | 0, 1, 2 | 天氣狀況（0=晴天, 1=多雲, 2=雨天） |
| `Humidity1` | float | 0 ~ 100 | 降雨機率百分比 |

---

## 執行方式

### 方法 1: 使用 DAI.py（推薦）

```bash
python DAI.py
```

或指定自訂 SA 檔名：
```bash
python DAI.py custom_SA
```

### 方法 2: 使用 Agent.py（自動監控）

Agent.py 提供三項功能：
1. 監控 DAI.py 執行狀態，若崩潰則自動重啟
2. 每日指定時間自動重啟
3. 偵測伺服器斷線超過 15 秒後自動重啟連線

執行方式：
```bash
python Agent.py
```

---

## IoTtalk 設定

### 設備配置

```python
ServerURL = 'https://class.iottalk.tw'
MQTT_broker = 'iot.iottalk.tw'
MQTT_port = 1883

device_model = 'Module2'
device_name = 'Weather_Sensor'
exec_interval = 60  # 每 60 秒爬取一次

IDF_list = ['Temperature1', 'SoilTemp-I', 'RainMeter', 'Humidity1']
```

### 與 Smart_Farm 連接

在 IoTtalk 平台建立 Join：

```
Weather_Sensor.Temperature1  →  Smart_Farm.Temperature1-O
Weather_Sensor.SoilTemp-I    →  Smart_Farm.SoilTemp1-O
Weather_Sensor.RainMeter     →  Smart_Farm.RainMeter-O
Weather_Sensor.Humidity1     →  Smart_Farm.Humidity1-O
```

---

## 資料格式範例

### IDF 函數回傳格式

```python
def Temperature1():
    # 回傳溫度值
    return [20.0]  # 20.0°C

def RainMeter():
    # 回傳天氣編碼
    return [0]  # 0=晴天, 1=多雲, 2=雨天

def SoilTemp_I():
    # 回傳土壤濕度
    return [19.6]  # 19.6%

def Humidity1():
    # 回傳降雨機率
    return [10.0]  # 10%
```

### 終端輸出範例

```
[2025-12-09 23:00:47] Register successfully. https://class.iottalk.tw
[2025-12-09 23:00:47] MQTT broker: iot.iottalk.tw
==================================================
✅ Weather_Sensor 已註冊成功
🌐 開始每 60 秒爬取氣象資料
==================================================

[爬蟲] 正在爬取資料...
[Temperature1] 溫度: 20.0°C
[RainMeter] 天氣: 晴天 (code: 0)
[Humidity1] 降雨機率: 10.0%
[SoilTemp-I] 土壤濕度: 19.6%
```

---

## 故障排除

### ChromeDriver 版本不符

**錯誤訊息**: "This version of ChromeDriver only supports Chrome version XXX"

**解決方法**:
1. 檢查 Chrome 版本：`chrome://version/`
2. 下載對應 ChromeDriver：https://googlechromelabs.github.io/chrome-for-testing/
3. 解壓縮到 `chromedriver-win64` 資料夾

### 網頁結構改變

若氣象署網頁結構更新導致爬蟲失敗：
1. 檢查 `SA.py` 中的 CSS 選擇器
2. 使用瀏覽器開發者工具（F12）檢視新的 HTML 結構
3. 更新 `soup.select()` 的選擇器

### 設備無法註冊

1. 確認網路連線
2. 檢查 `ServerURL` 是否正確
3. 確認 MQTT 連線設定

---

## 檔案結構

```
MWS_crawler/
├── SA.py               # 主要爬蟲應用程式
├── DAI.py              # Device Application Interface
├── DAN.py              # Device API for Network
├── csmapi.py           # CSM API 客戶端
├── Agent.py            # Agent 代理程式
├── README.md           # 本說明文件
└── chromedriver-win64/ # ChromeDriver 執行檔
    ├── chromedriver.exe
    ├── LICENSE.chromedriver
    └── THIRD_PARTY_NOTICES.chromedriver
```

---

## 維護與更新

### 修改爬取間隔

在 `SA.py` 中修改：
```python
exec_interval = 60  # 改為想要的秒數
```

### 新增資料來源

1. 在 `IDF_list` 新增欄位名稱
2. 實作對應的 IDF 函數
3. 在爬蟲邏輯中加入資料提取程式碼

---

## 版本資訊

- 專案版本：2.0.0
- 最後更新：2025-12-09
- Python 版本：3.10+
