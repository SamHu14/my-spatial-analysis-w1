#!/usr/bin/env python3
"""
中央氣象局自動氣象觀測資料串接腳本
API: O-A0003-001 (自動氣象站-氣象觀測資料)
"""

import os
import requests
import json
from datetime import datetime
from dotenv import load_dotenv
import pandas as pd
import urllib3

# 禁用SSL警告（僅用於開發環境）
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# 載入環境變數
load_dotenv()

class CWAWeatherAPI:
    def __init__(self):
        self.api_key = os.getenv('CWA_API_KEY')
        self.base_url = "https://opendata.cwa.gov.tw/api/v1/rest/datastore"
        self.dataset_id = "O-A0003-001"
        
        if not self.api_key:
            raise ValueError("CWA_API_KEY not found in environment variables")
    
    def get_current_weather(self):
        """獲取全台即時氣象觀測資料"""
        url = f"{self.base_url}/{self.dataset_id}"
        params = {
            'Authorization': self.api_key,
            'format': 'JSON'
        }
        
        try:
            response = requests.get(url, params=params, timeout=30, verify=False)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"API請求錯誤: {e}")
            return None
    
    def extract_temperature_data(self, data):
        """提取氣溫資料並整理成DataFrame"""
        if not data or 'records' not in data:
            return None
        
        stations = data['records'].get('Station', [])
        weather_data = []
        
        for station in stations:
            try:
                station_info = {
                    'station_id': station.get('StationId'),
                    'station_name': station.get('StationName'),
                    'location': station.get('StationName'),  # CWA API沒有LocationName，使用StationName
                    'latitude': None,
                    'longitude': None,
                    'observation_time': station.get('ObsTime', {}).get('DateTime'),
                    'temperature': None,
                    'humidity': None,
                    'precipitation': None
                }
                
                # 處理座標資訊
                geo_info = station.get('GeoInfo', {})
                coordinates = geo_info.get('Coordinates', [])
                if coordinates and len(coordinates) > 0:
                    # 尋找WGS84座標
                    wgs84_coord = None
                    for coord in coordinates:
                        if coord.get('CoordinateName') == 'WGS84':
                            wgs84_coord = coord
                            break
                    
                    # 如果沒有WGS84，使用第一個座標
                    if not wgs84_coord and coordinates:
                        wgs84_coord = coordinates[0]
                    
                    if wgs84_coord:
                        station_info['latitude'] = float(wgs84_coord.get('StationLatitude', 0))
                        station_info['longitude'] = float(wgs84_coord.get('StationLongitude', 0))
                
                # 提取氣象要素
                weather_elements = station.get('WeatherElement', {})
                
                # WeatherElement是字典，不是列表
                for element_name, element_value in weather_elements.items():
                    if element_name == 'AirTemperature':  # 氣溫
                        station_info['temperature'] = float(element_value) if element_value else None
                    elif element_name == 'RelativeHumidity':  # 相對濕度
                        station_info['humidity'] = float(element_value) if element_value else None
                    elif element_name == 'Now':  # 降水量
                        if isinstance(element_value, dict) and 'Precipitation' in element_value:
                            precip_value = element_value['Precipitation']
                            station_info['precipitation'] = float(precip_value) if precip_value else None
                
                weather_data.append(station_info)
                
            except (ValueError, KeyError) as e:
                print(f"處理站點資料時發生錯誤 {station.get('StationId', 'Unknown')}: {e}")
                continue
        
        return pd.DataFrame(weather_data)
    
    def save_temperature_data(self, df, output_dir=None):
        """儲存氣溫資料"""
        if output_dir is None:
            output_dir = os.path.join(os.path.dirname(__file__), "..", "outputs")
            output_dir = os.path.abspath(output_dir)
        
        if df is None or df.empty:
            print("沒有資料可儲存")
            return
        
        # 確保輸出目錄存在
        os.makedirs(output_dir, exist_ok=True)
        
        # 生成檔名（包含時間戳）
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # 儲存為CSV
        csv_file = os.path.join(output_dir, f"taiwan_temperature_{timestamp}.csv")
        df.to_csv(csv_file, index=False, encoding='utf-8-sig')
        print(f"氣溫資料已儲存至: {csv_file}")
        
        # 儲存為JSON
        json_file = os.path.join(output_dir, f"taiwan_temperature_{timestamp}.json")
        df.to_json(json_file, orient='records', force_ascii=False, indent=2)
        print(f"氣溫資料已儲存至: {json_file}")
        
        return csv_file, json_file
    
    def get_temperature_summary(self, df):
        """獲取氣溫統計摘要"""
        if df is None or df.empty or 'temperature' not in df.columns:
            return None
        
        # 過濾有效氣溫資料
        valid_temp = df[df['temperature'].notna()]
        
        if valid_temp.empty:
            print("沒有有效的氣溫資料")
            return None
        
        summary = {
            'total_stations': len(df),
            'valid_temperature_stations': len(valid_temp),
            'highest_temp': {
                'value': valid_temp['temperature'].max(),
                'station': valid_temp.loc[valid_temp['temperature'].idxmax(), 'station_name'],
                'location': valid_temp.loc[valid_temp['temperature'].idxmax(), 'location']
            },
            'lowest_temp': {
                'value': valid_temp['temperature'].min(),
                'station': valid_temp.loc[valid_temp['temperature'].idxmin(), 'station_name'],
                'location': valid_temp.loc[valid_temp['temperature'].idxmin(), 'location']
            },
            'average_temp': valid_temp['temperature'].mean(),
            'data_time': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        return summary

def main():
    """主程式"""
    print("開始獲取中央氣象局即時氣象資料...")
    
    try:
        # 初始化API客戶端
        cwa_api = CWAWeatherAPI()
        
        # 獲取資料
        print("正在請求API資料...")
        weather_data = cwa_api.get_current_weather()
        
        if weather_data:
            print("成功獲取資料")
            
            # 偵錯：印出API回傳的資料結構
            print("\n=== API資料結構偵錯 ===")
            if 'records' in weather_data:
                print("records keys:", list(weather_data['records'].keys()))
                if 'Station' in weather_data['records']:
                    stations = weather_data['records']['Station']
                    print(f"測站總數: {len(stations)}")
                    if stations and len(stations) > 0:
                        print("第一個測站資料結構:")
                        first_station = stations[0]
                        print("測站keys:", list(first_station.keys()))
                        print("測站ID:", first_station.get('StationId'))
                        print("測站名稱:", first_station.get('StationName'))
                        if 'WeatherElement' in first_station:
                            elements = first_station['WeatherElement']
                            print(f"氣象要素數量: {len(elements)}")
                            print(f"氣象要素類型: {type(elements)}")
                            print("氣象要素keys:", list(elements.keys()) if isinstance(elements, dict) else "Not a dict")
                            # 檢查是否有溫度資料
                            if isinstance(elements, dict) and 'AirTemperature' in elements:
                                print(f"溫度資料: {elements['AirTemperature']}")
            
            # 提取氣溫資料
            df = cwa_api.extract_temperature_data(weather_data)
            
            if df is not None and not df.empty:
                print(f"成功處理 {len(df)} 個測站資料")
                
                # 顯示前幾筆資料
                print("\n前5筆氣象資料:")
                print(df[['station_name', 'location', 'temperature', 'observation_time']].head())
                
                # 獲取統計摘要
                summary = cwa_api.get_temperature_summary(df)
                if summary:
                    print(f"\n=== 氣溫統計摘要 ===")
                    print(f"總測站數: {summary['total_stations']}")
                    print(f"有效氣溫測站數: {summary['valid_temperature_stations']}")
                    print(f"最高氣溫: {summary['highest_temp']['value']:.1f}°C ({summary['highest_temp']['station']} - {summary['highest_temp']['location']})")
                    print(f"最低氣溫: {summary['lowest_temp']['value']:.1f}°C ({summary['lowest_temp']['station']} - {summary['lowest_temp']['location']})")
                    print(f"平均氣溫: {summary['average_temp']:.1f}°C")
                
                # 儲存資料
                cwa_api.save_temperature_data(df)
                
            else:
                print("沒有提取到有效的氣象資料")
        else:
            print("無法獲取氣象資料")
            
    except Exception as e:
        print(f"程式執行錯誤: {e}")

if __name__ == "__main__":
    main()
