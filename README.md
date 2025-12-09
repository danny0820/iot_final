# IoT 智慧農業專案

基於 IoTtalk 平台的智慧農業系統，透過氣象資料自動判斷是否啟動灑水系統。

---

## 專案架構

```
iot_final/
├── MWS_crawler/          # 氣象資料爬蟲設備
│   ├── SA.py            # 爬蟲主程式
│   ├── DAI.py           # Device Application Interface
│   ├── DAN.py           # Device API for Network
│   ├── Agent.py         # 監控代理程式
│   ├── README.md        # 爬蟲設備詳細說明
│   └── chromedriver-win64/  # ChromeDriver
│
├── farm/                 # 智慧農場設備
│   ├── SA.py            # 農場主程式（含智慧灌溉邏輯）
│   ├── SA_simple.py     # 簡化測試版本
│   ├── DAI.py           # Device Application Interface
│   ├── DAN.py           # Device API for Network
│   ├── test_server.py   # 獨立測試伺服器
│   ├── SA_README.md     # 農場設備詳細說明
│   └── html/
│       ├── farm.html    # 3D 虛擬農場前端
│       └── farm_backup.html
│
├── requirements.txt      # Python 套件需求
└── README.md            # 本檔案
```

---

## 系統流程

```
┌─────────────────────────────────────────────────────────────┐
│                     IoT 智慧農業系統                          │
└─────────────────────────────────────────────────────────────┘

  [氣象網站]                    [IoTtalk 平台]                [前端網頁]
      │                              │                          │
      │ 爬取資料                      │                          │
      ▼                              │                          │
┌──────────────┐                     │                          │
│ MWS_crawler  │  IDF 發送資料       │                          │
│ (爬蟲設備)    │ ──────────────────▶ │                          │
└──────────────┘                     │                          │
  - 溫度 (20°C)                      │                          │
  - 天氣 (晴天=0)                    │    ODF 接收資料           │
  - 土壤濕度 (19.6%)                 │ ──────────────────▶      │
  - 降雨機率 (10%)                   │                    ┌──────────────┐
                                     │                    │   farm.html  │
                                     │    WebSocket       │  (3D 視覺化)  │
                                     │ ◀──────────────────│              │
                                     │    即時狀態        └──────────────┘
                                     ▼                          │
                              ┌──────────────┐                 │
                              │  Smart_Farm  │                 │
                              │  (農場設備)   │ ◀───────────────┘
                              └──────────────┘
                                     │
                                     ▼
                              [智慧灌溉判斷]
                                - 下雨中？ → 不灑水
                                - 降雨機率>70%？ → 不灑水
                                - 土壤濕度<30%？ → 灑水
                                - 高溫+土壤偏乾？ → 灑水
```

---

## 快速開始

### 1. 環境準備

#### 安裝 Python 套件

```bash
pip install -r requirements.txt
```

#### 確認 ChromeDriver

- 確保已安裝 Google Chrome 瀏覽器
- 檢查 `MWS_crawler/chromedriver-win64/` 資料夾中是否有 `chromedriver.exe`
- 若需更新：https://googlechromelabs.github.io/chrome-for-testing/

---

### 2. 執行氣象爬蟲設備

```bash
cd MWS_crawler
python DAI.py
```

**預期輸出**：
```
Register successfully. https://class.iottalk.tw
✅ Weather_Sensor 已註冊成功
🌐 開始每 60 秒爬取氣象資料

[Temperature1] 溫度: 20.0°C
[RainMeter] 天氣: 晴天 (code: 0)
[Humidity1] 降雨機率: 10.0%
[SoilTemp-I] 土壤濕度: 19.6%
```

---

### 3. 執行智慧農場設備

#### 方法 A：完整版（含 WebSocket 前端）

```bash
cd farm
python DAI.py SA
```

**預期輸出**：
```
Register successfully. https://class.iottalk.tw
🌾 智慧農場設備已註冊
📛 設備名稱: Smart_Farm
[WebSocket] 🚀 伺服器啟動於 ws://localhost:8765
```

#### 方法 B：簡化測試版

```bash
cd farm
python DAI.py SA_simple
```

適合用於測試資料接收，不包含複雜邏輯。

---

### 4. 在 IoTtalk 平台建立連線

1. 登入 https://class.iottalk.tw
2. 找到兩個設備：
   - `Weather_Sensor`（Module2）
   - `Smart_Farm`（DataServer）
3. 建立 Join 連線：

| 來源 (IDF) | 目標 (ODF) |
|-----------|-----------|
| Weather_Sensor.Temperature1 | Smart_Farm.Temperature1-O |
| Weather_Sensor.SoilTemp-I | Smart_Farm.SoilTemp1-O |
| Weather_Sensor.RainMeter | Smart_Farm.RainMeter-O |
| Weather_Sensor.Humidity1 | Smart_Farm.Humidity1-O |

4. 儲存專案

---

### 5. 開啟前端網頁（選用）

開啟瀏覽器，輸入：
```
file:///C:/Users/Danny/Desktop/clone/iot_final/farm/html/farm.html
```

或使用 HTTP 伺服器：
```bash
cd farm/html
python -m http.server 8080
```
然後開啟：http://localhost:8080/farm.html

---

## 設備說明

### MWS_crawler（氣象爬蟲）

- **設備模型**：Module2
- **設備名稱**：Weather_Sensor
- **功能**：每 60 秒爬取氣象資料並發送到 IoTtalk

#### IDF 輸出欄位

| 欄位名稱 | 類型 | 說明 |
|---------|-----|------|
| Temperature1 | float | 溫度（°C） |
| SoilTemp-I | float | 土壤濕度 0-10cm（%） |
| RainMeter | int | 天氣狀況（0=晴, 1=多雲, 2=雨） |
| Humidity1 | float | 降雨機率（%） |

詳細說明：[MWS_crawler/README.md](MWS_crawler/README.md)

---

### Smart_Farm（智慧農場）

- **設備模型**：DataServer
- **設備名稱**：Smart_Farm
- **功能**：接收氣象資料，執行智慧灌溉判斷，透過 WebSocket 與前端通訊

#### ODF 接收欄位

| 欄位名稱 | 類型 | 說明 |
|---------|-----|------|
| Temperature1-O | float | 接收溫度 |
| SoilTemp1-O | float | 接收土壤濕度 |
| RainMeter-O | int | 接收天氣狀況 |
| Humidity1-O | float | 接收降雨機率 |

#### 智慧灌溉邏輯

1. **優先條件（不灑水）**：
   - 正在下雨（RainMeter=2）
   - 降雨機率 > 70%

2. **需要灑水條件**：
   - 土壤濕度 < 30%
   - 溫度 > 35°C 且土壤濕度 < 50%

詳細說明：[farm/SA_README.md](farm/SA_README.md)

---

## 資料格式

### MWS_crawler → IoTtalk（IDF）

```python
# 範例：MWS_crawler 發送的資料
Temperature1: [20.0]      # 20°C
RainMeter: [0]            # 晴天
SoilTemp_I: [19.6]        # 19.6%
Humidity1: [10.0]         # 10%
```

### IoTtalk → Smart_Farm（ODF）

```python
# 範例：Smart_Farm 接收的資料
def Temperature1_O(data):
    print(f"收到溫度: {data[0]}°C")  # [20.0]
    
def RainMeter_O(data):
    weather_code = data[0]  # [0]
    # 0=sunny, 1=cloudy, 2=rainy
```

---

## 進階功能

### 使用 Agent.py 自動監控

Agent.py 提供自動重啟與監控功能：

```bash
cd MWS_crawler
python Agent.py
```

或

```bash
cd farm
python Agent.py
```

**功能**：
1. 監控程式運行，崩潰時自動重啟
2. 每日指定時間自動重啟
3. 偵測伺服器斷線後自動重連

---

## 故障排除

### 問題：設備無法註冊

**檢查項目**：
1. 網路連線是否正常
2. IoTtalk 平台是否可連線：https://class.iottalk.tw
3. MQTT Broker 設定是否正確

---

### 問題：ChromeDriver 版本錯誤

**錯誤訊息**：
```
This version of ChromeDriver only supports Chrome version XXX
```

**解決方法**：
1. 檢查 Chrome 版本：在瀏覽器輸入 `chrome://version/`
2. 下載對應版本 ChromeDriver：https://googlechromelabs.github.io/chrome-for-testing/
3. 解壓縮到 `MWS_crawler/chromedriver-win64/`

---

### 問題：爬蟲無法取得資料

**可能原因**：
1. 氣象署網頁結構改變
2. 網路連線問題
3. ChromeDriver 未正確執行

**檢查方式**：
- 手動開啟氣象網站確認網頁是否正常
- 檢查終端輸出的錯誤訊息
- 確認 ChromeDriver 與 Chrome 版本相符

---

### 問題：Smart_Farm 收不到資料

**檢查項目**：
1. 兩個設備是否都成功註冊到 IoTtalk
2. IoTtalk 平台上的 Join 是否正確建立
3. MWS_crawler 是否正常運行並發送資料

**驗證方式**：
- 在 IoTtalk 平台查看設備狀態（RESUME/SUSPEND）
- 檢查 Join 連線的箭頭是否正確
- 觀察兩個設備的終端輸出

---

### 問題：前端網頁連不上 WebSocket

**檢查項目**：
1. `farm/SA.py` 是否正在運行
2. WebSocket 伺服器是否成功啟動（port 8765）
3. 瀏覽器 Console 是否有錯誤訊息（按 F12 開啟）

**解決方法**：
- 確認終端顯示 `WebSocket 伺服器啟動於 ws://localhost:8765`
- 嘗試重新啟動 `SA.py`
- 檢查防火牆是否阻擋 port 8765

---

## 技術規格

### IoTtalk 平台
- **URL**: https://class.iottalk.tw
- **MQTT Broker**: iot.iottalk.tw:1883
- **通訊協定**: MQTT over TCP

### WebSocket 伺服器
- **位址**: ws://localhost:8765
- **用途**: farm.html ↔ SA.py 即時通訊

### Python 版本
- **需求**: Python 3.10+
- **測試環境**: Python 3.10.9 (Anaconda)

---

## 專案特色

✅ **即時監控**：前端 3D 視覺化即時顯示農場狀態  
✅ **智慧判斷**：根據天氣、土壤、溫度自動決定是否灑水  
✅ **自動爬蟲**：定時爬取中央氣象署最新預報資訊  
✅ **模組化設計**：兩個獨立設備透過 IoTtalk 平台串接  
✅ **彈性架構**：可輕鬆擴充新的感測器或控制邏輯

---

## 授權與貢獻

本專案為教學用途，基於 IoTtalk 框架開發。

如有問題或建議，歡迎透過以下方式聯絡：
- 檢視詳細文件：[farm/SA_README.md](farm/SA_README.md)、[MWS_crawler/README.md](MWS_crawler/README.md)
- 參考 IoTtalk 官方文件：https://iottalk.github.io/

---

## 版本資訊

- **版本**：2.0.0
- **最後更新**：2025-12-09
- **開發環境**：Windows 11, Python 3.10.9, Anaconda

---

## 參考資源

- [IoTtalk 平台](https://class.iottalk.tw)
- [中央氣象署](https://www.cwa.gov.tw)
- [農業氣象觀測網](https://agr.cwa.gov.tw)
- [Chrome for Testing](https://googlechromelabs.github.io/chrome-for-testing/)
