# STM32智能教室监控系统 - Render部署版本（修复版）

from flask import Flask, request, jsonify, render_template_string
import json
import os
import datetime
import time
from collections import deque

app = Flask(__name__)

# 全局变量存储最新数据
latest_data = {
    'device_id': 'STM32_Classroom_001',
    'timestamp': 0,
    'temperature_ds18b20': 0.0,
    'temperature_dht11': 0.0,
    'humidity': 0.0,
    'light_level': 0,
    'motion_middle': 0,
    'motion_back': 0,
    'person_present': 0,
    'motor_status': 0,
    'wifi_connected': 0
}

# 历史数据存储（最近50条记录，节省内存）
history_data = deque(maxlen=50)

@app.route('/api/sensor-data', methods=['POST'])
def receive_sensor_data():
    """接收STM32发送的传感器数据"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No data received'}), 400
        
        print(f"收到STM32数据: {data}")
        
        # 更新全局数据
        global latest_data
        latest_data.update(data)
        latest_data['received_at'] = datetime.datetime.now().isoformat()
        
        # 存储到历史数据
        history_data.append(data.copy())
        
        print("数据已存储到内存")
        return jsonify({'status': 'success', 'message': 'Data received'})
        
    except Exception as e:
        print(f"处理数据时出错: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/')
def index():
    """主监控页面"""
    return render_template_string(HTML_TEMPLATE, data=latest_data)

@app.route('/api/current-data')
def get_current_data():
    """获取当前数据"""
    return jsonify(latest_data)

@app.route('/api/history')
def get_history():
    """获取历史数据"""
    return jsonify(list(history_data))

@app.route('/api/status')
def get_status():
    """获取系统状态"""
    status = {
        'server_running': True,
        'last_update': latest_data.get('received_at', 'Never'),
        'data_count': len(history_data),
        'platform': 'Render',
        'database_connected': False
    }
    return jsonify(status)

# HTML模板
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>STM32智能教室监控系统</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; background-color: #f5f5f5; }
        .container { max-width: 1200px; margin: 0 auto; }
        .header { text-align: center; color: #333; margin-bottom: 30px; }
        .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 20px; }
        .card { background: white; padding: 20px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        .card h3 { margin-top: 0; color: #2c3e50; }
        .status { display: flex; justify-content: space-between; margin: 10px 0; }
        .status-label { font-weight: bold; }
        .status-value { color: #27ae60; }
        .status-value.offline { color: #e74c3c; }
        .chart-container { height: 300px; margin-top: 20px; }
        .refresh-btn { background: #3498db; color: white; border: none; padding: 10px 20px; border-radius: 5px; cursor: pointer; }
        .refresh-btn:hover { background: #2980b9; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🏫 STM32智能教室监控系统</h1>
            <p>实时监控教室环境状态</p>
        </div>
        
        <div class="grid">
            <!-- 温度监控 -->
            <div class="card">
                <h3>🌡️ 温度监控</h3>
                <div class="status">
                    <span class="status-label">DS18B20温度:</span>
                    <span class="status-value">{{ "%.2f"|format(data.temperature_ds18b20) }}°C</span>
                </div>
                <div class="status">
                    <span class="status-label">DHT11温度:</span>
                    <span class="status-value">{{ "%.1f"|format(data.temperature_dht11) }}°C</span>
                </div>
                <div class="status">
                    <span class="status-label">湿度:</span>
                    <span class="status-value">{{ "%.1f"|format(data.humidity) }}%</span>
                </div>
            </div>
            
            <!-- 环境监控 -->
            <div class="card">
                <h3>🌍 环境监控</h3>
                <div class="status">
                    <span class="status-label">光照强度:</span>
                    <span class="status-value">{{ data.light_level }}</span>
                </div>
                <div class="status">
                    <span class="status-label">光照状态:</span>
                    <span class="status-value">{{ "白天" if data.light_level < 2000 else "夜晚" }}</span>
                </div>
                <div class="status">
                    <span class="status-label">WiFi状态:</span>
                    <span class="status-value {{ 'offline' if not data.wifi_connected else '' }}">
                        {{ "已连接" if data.wifi_connected else "未连接" }}
                    </span>
                </div>
            </div>
            
            <!-- 人员检测 -->
            <div class="card">
                <h3>👥 人员检测</h3>
                <div class="status">
                    <span class="status-label">中排区域:</span>
                    <span class="status-value {{ 'offline' if not data.motion_middle else '' }}">
                        {{ "有人" if data.motion_middle else "无人" }}
                    </span>
                </div>
                <div class="status">
                    <span class="status-label">后排区域:</span>
                    <span class="status-value {{ 'offline' if not data.motion_back else '' }}">
                        {{ "有人" if data.motion_back else "无人" }}
                    </span>
                </div>
                <div class="status">
                    <span class="status-label">教室状态:</span>
                    <span class="status-value {{ 'offline' if not data.person_present else '' }}">
                        {{ "有人" if data.person_present else "无人" }}
                    </span>
                </div>
            </div>
            
            <!-- 设备状态 -->
            <div class="card">
                <h3>⚙️ 设备状态</h3>
                <div class="status">
                    <span class="status-label">风扇状态:</span>
                    <span class="status-value {{ 'offline' if not data.motor_status else '' }}">
                        {{ "运行中" if data.motor_status else "已停止" }}
                    </span>
                </div>
                <div class="status">
                    <span class="status-label">最后更新:</span>
                    <span class="status-value">{{ data.received_at or "从未" }}</span>
                </div>
                <div class="status">
                    <span class="status-label">设备ID:</span>
                    <span class="status-value">{{ data.device_id }}</span>
                </div>
            </div>
        </div>
        
        <!-- 数据图表 -->
        <div class="card">
            <h3>📊 温度变化趋势</h3>
            <div class="chart-container">
                <canvas id="temperatureChart"></canvas>
            </div>
        </div>
        
        <div style="text-align: center; margin-top: 20px;">
            <button class="refresh-btn" onclick="refreshData()">🔄 刷新数据</button>
        </div>
    </div>

    <script>
        let temperatureChart;
        
        // 初始化图表
        function initChart() {
            const ctx = document.getElementById('temperatureChart').getContext('2d');
            temperatureChart = new Chart(ctx, {
                type: 'line',
                data: {
                    labels: [],
                    datasets: [{
                        label: 'DS18B20温度',
                        data: [],
                        borderColor: 'rgb(75, 192, 192)',
                        tension: 0.1
                    }, {
                        label: 'DHT11温度',
                        data: [],
                        borderColor: 'rgb(255, 99, 132)',
                        tension: 0.1
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: {
                        y: {
                            beginAtZero: false,
                            title: {
                                display: true,
                                text: '温度 (°C)'
                            }
                        },
                        x: {
                            title: {
                                display: true,
                                text: '时间'
                            }
                        }
                    }
                }
            });
        }
        
        // 刷新数据
        function refreshData() {
            fetch('/api/current-data')
                .then(response => response.json())
                .then(data => {
                    location.reload();
                });
        }
        
        // 获取历史数据并更新图表
        function updateChart() {
            fetch('/api/history')
                .then(response => response.json())
                .then(data => {
                    const labels = data.map(item => new Date(item.timestamp * 1000).toLocaleTimeString());
                    const ds18b20Data = data.map(item => item.temperature_ds18b20);
                    const dht11Data = data.map(item => item.temperature_dht11);
                    
                    temperatureChart.data.labels = labels;
                    temperatureChart.data.datasets[0].data = ds18b20Data;
                    temperatureChart.data.datasets[1].data = dht11Data;
                    temperatureChart.update();
                });
        }
        
        // 页面加载完成后初始化
        document.addEventListener('DOMContentLoaded', function() {
            initChart();
            updateChart();
            
            // 每30秒自动刷新数据
            setInterval(updateChart, 30000);
        });
    </script>
</body>
</html>
'''

if __name__ == '__main__':
    print("=== STM32智能教室监控系统 ===")
    print("Render部署版本（修复版）")
    print("正在启动...")
    
    # 获取端口（Render会自动设置PORT环境变量）
    port = int(os.environ.get('PORT', 8080))
    
    print(f"服务器启动在端口: {port}")
    print("API接口: /api/sensor-data")
    print("监控页面: /")
    
    # 启动应用
    app.run(host='0.0.0.0', port=port, debug=False)
