import os
import requests
import json
from dotenv import load_dotenv
import urllib3

# 禁用SSL警告
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# 載入環境變數
load_dotenv()

api_key = os.getenv('CWA_API_KEY')
url = f"https://opendata.cwa.gov.tw/api/v1/rest/datastore/O-A0003-001"
params = {
    'Authorization': api_key,
    'format': 'JSON'
}

try:
    response = requests.get(url, params=params, timeout=30, verify=False)
    response.raise_for_status()
    data = response.json()
    
    print("成功獲取資料")
    print("第一個測站的氣象要素:")
    first_station = data['records']['Station'][0]
    elements = first_station['WeatherElement']
    print(f"氣象要素數量: {len(elements)}")
    print(f"elements類型: {type(elements)}")
    
    # 檢查AirTemperature的結構
    if 'AirTemperature' in elements:
        air_temp = elements['AirTemperature']
        print(f"AirTemperature: {air_temp}")
        print(f"AirTemperature類型: {type(air_temp)}")
        if isinstance(air_temp, dict):
            print(f"AirTemperature keys: {list(air_temp.keys())}")
    
    # 檢查RelativeHumidity的結構
    if 'RelativeHumidity' in elements:
        rel_humid = elements['RelativeHumidity']
        print(f"RelativeHumidity: {rel_humid}")
        print(f"RelativeHumidity類型: {type(rel_humid)}")
        if isinstance(rel_humid, dict):
            print(f"RelativeHumidity keys: {list(rel_humid.keys())}")
        
except Exception as e:
    print(f"錯誤: {e}")
