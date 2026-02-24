#!/usr/bin/env python3
"""
溫度地圖視覺化腳本
使用folium在地圖上標示測站位置並依溫度分色
"""

import os
import pandas as pd
import folium
from folium.plugins import HeatMap
import branca.colormap as cm
from datetime import datetime
import json

class TemperatureMapVisualizer:
    def __init__(self):
        self.output_dir = os.path.join(os.path.dirname(__file__), "..", "outputs")
        self.output_dir = os.path.abspath(self.output_dir)
        os.makedirs(self.output_dir, exist_ok=True)
        print(f"輸出目錄: {self.output_dir}")
    
    def load_latest_temperature_data(self):
        """載入最新的溫度資料"""
        # 尋找最新的CSV檔案
        csv_files = [f for f in os.listdir(self.output_dir) if f.startswith('taiwan_temperature_') and f.endswith('.csv')]
        
        if not csv_files:
            raise FileNotFoundError("找不到溫度資料檔案，請先執行cwa_weather_api.py")
        
        # 按檔名排序，取最新的
        latest_file = sorted(csv_files)[-1]
        file_path = os.path.join(self.output_dir, latest_file)
        
        print(f"載入溫度資料: {latest_file}")
        df = pd.read_csv(file_path)
        
        return df, latest_file
    
    def get_temperature_color(self, temp):
        """根據溫度返回顏色"""
        if pd.isna(temp):
            return 'gray'
        elif temp < 20:
            return 'blue'      # 溫度<20度為藍色
        elif temp <= 28:
            return 'green'     # 20-28度為綠色
        else:
            return 'orange'    # >28度為橘色
    
    def create_temperature_map(self, df):
        """建立溫度地圖"""
        # 過濾有效資料（有座標和溫度）
        valid_data = df.dropna(subset=['latitude', 'longitude', 'temperature'])
        
        if valid_data.empty:
            print("沒有有效的溫度和座標資料")
            return None
        
        print(f"有效測站數量: {len(valid_data)}")
        
        # 計算台灣中心點
        center_lat = valid_data['latitude'].mean()
        center_lon = valid_data['longitude'].mean()
        
        # 建立地圖
        m = folium.Map(
            location=[center_lat, center_lon],
            zoom_start=8,
            tiles='OpenStreetMap'
        )
        
        # 建立溫度色階圖例
        colormap = cm.LinearColormap(
            colors=['blue', 'green', 'orange'],
            vmin=valid_data['temperature'].min(),
            vmax=valid_data['temperature'].max(),
            caption='溫度 (°C)'
        )
        
        # 添加色階圖例到地圖
        m.add_child(colormap)
        
        # 添加測站標記
        for idx, row in valid_data.iterrows():
            temp = row['temperature']
            color = self.get_temperature_color(temp)
            
            # 建立彈出視窗內容
            popup_content = f"""
            <div style="font-family: Arial, sans-serif;">
                <h4 style="margin: 5px 0;">{row['station_name']}</h4>
                <p style="margin: 3px 0;"><strong>溫度:</strong> {temp:.1f}°C</p>
                <p style="margin: 3px 0;"><strong>測站ID:</strong> {row['station_id']}</p>
                <p style="margin: 3px 0;"><strong>觀測時間:</strong> {row['observation_time']}</p>
                {f"<p style='margin: 3px 0;'><strong>相對濕度:</strong> {row['humidity']:.0f}%</p>" if pd.notna(row['humidity']) else ""}
            </div>
            """
            
            # 建立圓形標記
            folium.CircleMarker(
                location=[row['latitude'], row['longitude']],
                radius=8,
                popup=folium.Popup(popup_content, max_width=300),
                color='black',
                weight=1,
                fillColor=color,
                fillOpacity=0.7,
                tooltip=f"{row['station_name']}: {temp:.1f}°C"
            ).add_to(m)
        
        # 添加熱力圖（可選）
        heat_data = valid_data[['latitude', 'longitude', 'temperature']].values.tolist()
        heat_data = [[lat, lon, temp] for lat, lon, temp in heat_data if pd.notna(temp)]
        
        if heat_data:
            HeatMap(
                heat_data,
                name='溫度熱力圖',
                radius=15,
                blur=10,
                gradient={
                    0.0: 'blue',
                    0.5: 'green',
                    1.0: 'orange'
                }
            ).add_to(m)
            
            # 添加圖層控制
            folium.LayerControl().add_to(m)
        
        return m
    
    def create_temperature_choropleth(self, df):
        """建立溫度分佈圖（使用不同大小的圓圈）"""
        # 過濾有效資料
        valid_data = df.dropna(subset=['latitude', 'longitude', 'temperature'])
        
        if valid_data.empty:
            print("沒有有效的溫度和座標資料")
            return None
        
        # 計算台灣中心點
        center_lat = valid_data['latitude'].mean()
        center_lon = valid_data['longitude'].mean()
        
        # 建立地圖
        m = folium.Map(
            location=[center_lat, center_lon],
            zoom_start=8,
            tiles='CartoDB positron'
        )
        
        # 溫度範圍
        min_temp = valid_data['temperature'].min()
        max_temp = valid_data['temperature'].max()
        
        # 添加測站標記（圓圈大小代表溫度）
        for idx, row in valid_data.iterrows():
            temp = row['temperature']
            color = self.get_temperature_color(temp)
            
            # 根據溫度計算圓圈大小（溫度越高，圓圈越大）
            normalized_temp = (temp - min_temp) / (max_temp - min_temp) if max_temp > min_temp else 0.5
            radius = 5 + normalized_temp * 15  # 半徑範圍：5-20
            
            # 建立彈出視窗內容
            popup_content = f"""
            <div style="font-family: Arial, sans-serif;">
                <h4 style="margin: 5px 0;">{row['station_name']}</h4>
                <p style="margin: 3px 0;"><strong>溫度:</strong> {temp:.1f}°C</p>
                <p style="margin: 3px 0;"><strong>測站ID:</strong> {row['station_id']}</p>
                <p style="margin: 3px 0;"><strong>觀測時間:</strong> {row['observation_time']}</p>
                {f"<p style='margin: 3px 0;'><strong>相對濕度:</strong> {row['humidity']:.0f}%</p>" if pd.notna(row['humidity']) else ""}
            </div>
            """
            
            # 建立圓形標記
            folium.CircleMarker(
                location=[row['latitude'], row['longitude']],
                radius=radius,
                popup=folium.Popup(popup_content, max_width=300),
                color='black',
                weight=1,
                fillColor=color,
                fillOpacity=0.6,
                tooltip=f"{row['station_name']}: {temp:.1f}°C"
            ).add_to(m)
        
        # 添加圖例
        legend_html = '''
        <div style="position: fixed; 
                    bottom: 50px; left: 50px; width: 150px; height: 120px; 
                    background-color: white; border:2px solid grey; z-index:9999; 
                    font-size:14px; padding: 10px">
        <h4 style="margin: 5px 0;">溫度圖例</h4>
        <p><i class="fa fa-circle" style="color:blue"></i> < 20°C</p>
        <p><i class="fa fa-circle" style="color:green"></i> 20-28°C</p>
        <p><i class="fa fa-circle" style="color:orange"></i> > 28°C</p>
        <p style="font-size:12px;">圓圈大小 = 溫度高低</p>
        </div>
        '''
        m.get_root().html.add_child(folium.Element(legend_html))
        
        return m
    
    def save_map(self, map_obj, filename_prefix="temperature_map"):
        """儲存地圖"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # 儲存為HTML檔案
        html_file = os.path.join(self.output_dir, f"{filename_prefix}_{timestamp}.html")
        map_obj.save(html_file)
        print(f"地圖已儲存至: {html_file}")
        
        return html_file
    
    def generate_statistics_summary(self, df):
        """生成統計摘要"""
        valid_data = df.dropna(subset=['temperature'])
        
        if valid_data.empty:
            return None
        
        summary = {
            'total_stations': len(df),
            'valid_temperature_stations': len(valid_data),
            'temperature_stats': {
                'mean': valid_data['temperature'].mean(),
                'min': valid_data['temperature'].min(),
                'max': valid_data['temperature'].max(),
                'std': valid_data['temperature'].std()
            },
            'temperature_distribution': {
                'cold': len(valid_data[valid_data['temperature'] < 20]),
                'moderate': len(valid_data[(valid_data['temperature'] >= 20) & (valid_data['temperature'] <= 28)]),
                'hot': len(valid_data[valid_data['temperature'] > 28])
            },
            'data_time': valid_data['observation_time'].iloc[0] if len(valid_data) > 0 else None
        }
        
        return summary

def main():
    """主程式"""
    print("開始建立溫度地圖...")
    
    try:
        # 初始化視覺化器
        visualizer = TemperatureMapVisualizer()
        
        # 載入最新的溫度資料
        df, data_file = visualizer.load_latest_temperature_data()
        
        # 生成統計摘要
        summary = visualizer.generate_statistics_summary(df)
        if summary:
            print(f"\n=== 溫度統計摘要 ===")
            print(f"總測站數: {summary['total_stations']}")
            print(f"有效溫度測站數: {summary['valid_temperature_stations']}")
            print(f"平均溫度: {summary['temperature_stats']['mean']:.1f}°C")
            print(f"最高溫: {summary['temperature_stats']['max']:.1f}°C")
            print(f"最低溫: {summary['temperature_stats']['min']:.1f}°C")
            print(f"低溫測站(<20°C): {summary['temperature_distribution']['cold']}")
            print(f"適溫測站(20-28°C): {summary['temperature_distribution']['moderate']}")
            print(f"高溫測站(>28°C): {summary['temperature_distribution']['hot']}")
        
        # 建立標準溫度地圖
        print("\n建立標準溫度地圖...")
        standard_map = visualizer.create_temperature_map(df)
        if standard_map:
            visualizer.save_map(standard_map, "temperature_standard_map")
        
        # 建立溫度分佈圖（圓圈大小代表溫度）
        print("建立溫度分佈圖...")
        choropleth_map = visualizer.create_temperature_choropleth(df)
        if choropleth_map:
            visualizer.save_map(choropleth_map, "temperature_choropleth_map")
        
        print("\n地圖建立完成！")
        print(f"使用資料檔案: {data_file}")
        print(f"地圖檔案已儲存至: {visualizer.output_dir}")
        
    except Exception as e:
        print(f"程式執行錯誤: {e}")

if __name__ == "__main__":
    main()
