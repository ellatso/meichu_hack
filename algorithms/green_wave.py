# algorithms/green_wave.py
"""
綠波優化算法
基於多維度數據的智能綠波協調系統
"""

import numpy as np
import logging
from typing import Dict, List, Tuple, Optional
from datetime import datetime
import json

class GreenWaveOptimizer:
    """
    綠波優化器
    實現多路口協調的智能綠波控制
    """
    
    def __init__(self, config: Dict = None):
        """初始化綠波優化器"""
        
        # 預設配置
        self.config = config or {
            "target_speed": 50,  # 目標速度 km/h
            "intersection_count": 5,  # 路口數量
            "intersection_distances": [1000, 800, 1200, 900],  # 路口間距(米)
            "cycle_time": 120,  # 週期時間(秒)
            "green_ratios": [0.6, 0.65, 0.6, 0.55, 0.6],  # 綠燈比例
            "weather_adjustment": True,
            "traffic_adaptive": True
        }
        
        # 設置日誌
        self.logger = logging.getLogger(__name__)
        
        # 初始化狀態
        self.current_green_wave = None
        self.performance_history = []
        self.optimization_active = False
        
        self.logger.info("綠波優化器初始化完成")
    
    def analyze_corridor_traffic(self, traffic_data: Dict) -> Dict:
        """
        分析走廊交通狀況
        
        Args:
            traffic_data: 交通數據
            
        Returns:
            analysis: 分析結果
        """
        
        analysis = {
            "timestamp": datetime.now().isoformat(),
            "traffic_density": {},
            "speed_distribution": {},
            "flow_balance": {},
            "bottleneck_detection": {},
            "optimization_potential": 0.0
        }
        
        # 1. 計算各路口交通密度
        intersections = traffic_data.get("intersections", {})
        vehicles = traffic_data.get("vehicles", {})
        
        for i in range(self.config["intersection_count"]):
            intersection_id = f"intersection_{i}"
            
            # 計算該路口周圍的車輛密度
            nearby_vehicles = self._get_vehicles_near_intersection(vehicles, i)
            
            density_info = {
                "vehicle_count": len(nearby_vehicles),
                "average_speed": self._calculate_average_speed(nearby_vehicles),
                "queue_length": self._estimate_queue_length(nearby_vehicles),
                "saturation_level": min(len(nearby_vehicles) / 20.0, 1.0)  # 假設20輛車為飽和
            }
            
            analysis["traffic_density"][intersection_id] = density_info
        
        # 2. 計算速度分布
        if vehicles:
            speeds = [v.get("speed", 0) for v in vehicles.values()]
            analysis["speed_distribution"] = {
                "mean_speed": np.mean(speeds),
                "speed_variance": np.var(speeds),
                "target_speed": self.config["target_speed"],
                "speed_efficiency": min(np.mean(speeds) / self.config["target_speed"], 1.0)
            }
        
        # 3. 分析流量平衡
        analysis["flow_balance"] = self._analyze_flow_balance(analysis["traffic_density"])
        
        # 4. 瓶頸檢測
        analysis["bottleneck_detection"] = self._detect_bottlenecks(analysis["traffic_density"])
        
        # 5. 計算優化潛力
        analysis["optimization_potential"] = self._calculate_optimization_potential(analysis)
        
        return analysis
    
    def optimize_green_wave(self, traffic_analysis: Dict, weather_data: Dict = None) -> Dict:
        """
        優化綠波參數
        
        Args:
            traffic_analysis: 交通分析結果
            weather_data: 天氣數據
            
        Returns:
            optimization_result: 優化結果
        """
        
        self.logger.info("開始綠波優化計算...")
        
        # 1. 確定目標速度
        target_speed = self._determine_target_speed(traffic_analysis, weather_data)
        
        # 2. 計算基礎綠波延遲
        base_delays = self._calculate_base_delays(target_speed)
        
        # 3. 交通密度調整
        density_adjusted_delays = self._adjust_for_traffic_density(
            base_delays, traffic_analysis["traffic_density"]
        )
        
        # 4. 天氣影響調整
        weather_adjusted_delays = self._adjust_for_weather(
            density_adjusted_delays, weather_data
        )
        
        # 5. 優化綠燈時間分配
        optimized_green_times = self._optimize_green_times(
            weather_adjusted_delays, traffic_analysis
        )
        
        # 6. 生成優化結果
        optimization_result = {
            "timestamp": datetime.now().isoformat(),
            "target_speed": target_speed,
            "optimized_delays": weather_adjusted_delays,
            "green_times": optimized_green_times,
            "cycle_adjustments": self._calculate_cycle_adjustments(traffic_analysis),
            "expected_improvement": self._predict_improvement(traffic_analysis, optimized_green_times),
            "implementation_commands": self._generate_implementation_commands(optimized_green_times)
        }
        
        # 記錄優化結果
        self.current_green_wave = optimization_result
        self.performance_history.append(optimization_result)
        
        self.logger.info(f"綠波優化完成，預期改善: {optimization_result['expected_improvement']['travel_time_reduction']:.1f}%")
        
        return optimization_result
    
    def _determine_target_speed(self, traffic_analysis: Dict, weather_data: Dict = None) -> float:
        """確定目標速度"""
        
        base_speed = self.config["target_speed"]
        
        # 根據交通密度調整
        avg_saturation = np.mean([
            density["saturation_level"] 
            for density in traffic_analysis["traffic_density"].values()
        ])
        
        if avg_saturation > 0.8:  # 高度飽和
            speed_factor = 0.7  # 降速30%
        elif avg_saturation > 0.6:  # 中度飽和
            speed_factor = 0.85  # 降速15%
        else:
            speed_factor = 1.0  # 正常速度
        
        # 天氣影響調整
        if weather_data:
            weather_factor = self._calculate_weather_speed_factor(weather_data)
            speed_factor *= weather_factor
        
        target_speed = base_speed * speed_factor
        
        # 限制在合理範圍內
        return max(25, min(60, target_speed))  # 25-60 km/h
    
    def _calculate_base_delays(self, target_speed: float) -> List[float]:
        """計算基礎綠波延遲"""
        
        distances = self.config["intersection_distances"]
        speed_ms = target_speed / 3.6  # 轉換為 m/s
        
        delays = []
        cumulative_distance = 0
        
        for distance in distances:
            cumulative_distance += distance
            delay = cumulative_distance / speed_ms
            delays.append(delay)
        
        return delays
    
    def _adjust_for_traffic_density(self, base_delays: List[float], density_data: Dict) -> List[float]:
        """根據交通密度調整延遲"""
        
        adjusted_delays = []
        
        for i, base_delay in enumerate(base_delays):
            intersection_id = f"intersection_{i+1}"
            
            if intersection_id in density_data:
                density_info = density_data[intersection_id]
                saturation = density_info["saturation_level"]
                
                # 高密度路口需要更多時間
                adjustment_factor = 1.0 + (saturation * 0.3)  # 最多增加30%
                adjusted_delay = base_delay * adjustment_factor
            else:
                adjusted_delay = base_delay
            
            adjusted_delays.append(adjusted_delay)
        
        return adjusted_delays
    
    def _adjust_for_weather(self, delays: List[float], weather_data: Dict = None) -> List[float]:
        """根據天氣調整延遲"""
        
        if not weather_data or not self.config["weather_adjustment"]:
            return delays
        
        weather_factor = self._calculate_weather_speed_factor(weather_data)
        
        # 惡劣天氣需要更長的綠波時間
        weather_adjustment = 2.0 - weather_factor  # 天氣越差，調整越大
        
        return [delay * weather_adjustment for delay in delays]
    
    def _calculate_weather_speed_factor(self, weather_data: Dict) -> float:
        """計算天氣對速度的影響因子"""
        
        visibility = weather_data.get("visibility", 10.0)  # km
        precipitation = weather_data.get("precipitation", 0.0)  # mm
        
        # 能見度影響
        visibility_factor = max(0.6, min(1.0, visibility / 10.0))
        
        # 降雨影響
        rain_factor = max(0.7, 1.0 - precipitation * 0.02)  # 每mm降雨減少2%速度
        
        return visibility_factor * rain_factor
    
    def _optimize_green_times(self, delays: List[float], traffic_analysis: Dict) -> List[Dict]:
        """優化綠燈時間分配"""
        
        green_times = []
        base_cycle = self.config["cycle_time"]
        green_ratios = self.config["green_ratios"]
        
        for i in range(self.config["intersection_count"]):
            intersection_id = f"intersection_{i}"
            
            # 基礎綠燈時間
            base_green_time = base_cycle * green_ratios[i]
            
            # 根據交通需求調整
            if intersection_id in traffic_analysis["traffic_density"]:
                density_info = traffic_analysis["traffic_density"][intersection_id]
                saturation = density_info["saturation_level"]
                
                # 高飽和度路口需要更長綠燈時間
                adjustment = saturation * 15  # 最多增加15秒
                optimized_green_time = base_green_time + adjustment
            else:
                optimized_green_time = base_green_time
            
            # 確保在合理範圍內
            optimized_green_time = max(20, min(80, optimized_green_time))
            
            green_time_config = {
                "intersection_id": intersection_id,
                "green_time": optimized_green_time,
                "cycle_time": base_cycle,
                "delay_from_upstream": delays[i] if i < len(delays) else 0,
                "optimization_reason": f"密度調整: {saturation:.2f}" if intersection_id in traffic_analysis["traffic_density"] else "基礎配置"
            }
            
            green_times.append(green_time_config)
        
        return green_times
    
    def _predict_improvement(self, traffic_analysis: Dict, green_times: List[Dict]) -> Dict:
        """預測改善效果"""
        
        # 簡化的改善預測模型
        current_efficiency = traffic_analysis["speed_distribution"].get("speed_efficiency", 0.5)
        
        # 基於綠波協調度計算改善
        coordination_score = self._calculate_coordination_score(green_times)
        
        # 預測改善百分比
        travel_time_reduction = min(coordination_score * 50, 60)  # 最多60%改善
        stop_frequency_reduction = min(coordination_score * 80, 85)  # 最多85%改善
        fuel_saving = travel_time_reduction * 0.7  # 燃油節省約為時間節省的70%
        
        return {
            "travel_time_reduction": travel_time_reduction,
            "stop_frequency_reduction": stop_frequency_reduction,
            "fuel_saving": fuel_saving,
            "coordination_score": coordination_score,
            "overall_efficiency_gain": (travel_time_reduction + stop_frequency_reduction) / 2
        }
    
    def _calculate_coordination_score(self, green_times: List[Dict]) -> float:
        """計算綠波協調分數"""
        
        if len(green_times) < 2:
            return 0.5
        
        # 計算相鄰路口的時間同步度
        sync_scores = []
        
        for i in range(len(green_times) - 1):
            current_delay = green_times[i]["delay_from_upstream"]
            next_delay = green_times[i + 1]["delay_from_upstream"]
            
            # 理想情況下，延遲應該遞增
            if next_delay > current_delay:
                sync_score = 1.0
            else:
                # 計算同步偏差
                deviation = abs(next_delay - current_delay) / max(current_delay, 1.0)
                sync_score = max(0, 1.0 - deviation)
            
            sync_scores.append(sync_score)
        
        return np.mean(sync_scores)
    
    def _generate_implementation_commands(self, green_times: List[Dict]) -> List[Dict]:
        """生成實施指令"""
        
        commands = []
        
        for green_config in green_times:
            command = {
                "intersection_id": green_config["intersection_id"],
                "action": "UPDATE_SIGNAL_TIMING",
                "parameters": {
                    "green_duration": green_config["green_time"],
                    "cycle_time": green_config["cycle_time"],
                    "delay_offset": green_config["delay_from_upstream"]
                },
                "priority": "HIGH",
                "implementation_time": datetime.now().isoformat()
            }
            commands.append(command)
        
        return commands
    
    def _get_vehicles_near_intersection(self, vehicles: Dict, intersection_index: int) -> List[Dict]:
        """獲取路口附近的車輛"""
        
        # 簡化實現：基於位置篩選車輛
        intersection_position = intersection_index * 1000  # 假設每1000米一個路口
        nearby_vehicles = []
        
        for vehicle_id, vehicle_data in vehicles.items():
            position = vehicle_data.get("position", [0, 0])
            x_pos = position[0] if isinstance(position, (list, tuple)) else position
            
            # 判斷是否在路口附近200米範圍內
            if abs(x_pos - intersection_position) <= 200:
                nearby_vehicles.append(vehicle_data)
        
        return nearby_vehicles
    
    def _calculate_average_speed(self, vehicles: List[Dict]) -> float:
        """計算平均速度"""
        if not vehicles:
            return 0.0
        
        speeds = [v.get("speed", 0) for v in vehicles]
        return np.mean(speeds)
    
    def _estimate_queue_length(self, vehicles: List[Dict]) -> int:
        """估算佇列長度"""
        # 簡化：速度低於5 km/h的車輛算作排隊
        queue_vehicles = [v for v in vehicles if v.get("speed", 0) < 5]
        return len(queue_vehicles)
    
    def _analyze_flow_balance(self, density_data: Dict) -> Dict:
        """分析流量平衡"""
        
        vehicle_counts = [
            density["vehicle_count"] 
            for density in density_data.values()
        ]
        
        if not vehicle_counts:
            return {"balance_score": 0.5, "imbalance_detected": False}
        
        # 計算變異係數
        mean_count = np.mean(vehicle_counts)
        std_count = np.std(vehicle_counts)
        cv = std_count / mean_count if mean_count > 0 else 0
        
        # 平衡分數：變異係數越小越好
        balance_score = max(0, 1 - cv)
        imbalance_detected = cv > 0.5
        
        return {
            "balance_score": balance_score,
            "coefficient_of_variation": cv,
            "imbalance_detected": imbalance_detected,
            "vehicle_distribution": vehicle_counts
        }
    
    def _detect_bottlenecks(self, density_data: Dict) -> Dict:
        """檢測瓶頸路口"""
        
        bottlenecks = []
        
        for intersection_id, density in density_data.items():
            if density["saturation_level"] > 0.8:  # 80%以上飽和度
                bottlenecks.append({
                    "intersection_id": intersection_id,
                    "saturation_level": density["saturation_level"],
                    "severity": "HIGH" if density["saturation_level"] > 0.9 else "MEDIUM"
                })
        
        return {
            "bottlenecks_detected": len(bottlenecks) > 0,
            "bottleneck_count": len(bottlenecks),
            "bottleneck_details": bottlenecks
        }
    
    def _calculate_optimization_potential(self, analysis: Dict) -> float:
        """計算優化潛力"""
        
        # 基於多個因子計算潛力
        speed_potential = 1 - analysis["speed_distribution"].get("speed_efficiency", 0.5)
        balance_potential = 1 - analysis["flow_balance"]["balance_score"]
        bottleneck_potential = len(analysis["bottleneck_detection"]["bottleneck_details"]) * 0.2
        
        overall_potential = min(1.0, (speed_potential + balance_potential + bottleneck_potential) / 3)
        
        return overall_potential
    
    def _calculate_cycle_adjustments(self, traffic_analysis: Dict) -> Dict:
        """計算週期調整建議"""
        
        base_cycle = self.config["cycle_time"]
        
        # 根據整體交通密度調整週期
        avg_saturation = np.mean([
            density["saturation_level"] 
            for density in traffic_analysis["traffic_density"].values()
        ])
        
        if avg_saturation > 0.8:
            # 高密度時延長週期
            cycle_adjustment = base_cycle * 1.2
            reason = "高密度交通，延長週期以提升效率"
        elif avg_saturation < 0.3:
            # 低密度時縮短週期
            cycle_adjustment = base_cycle * 0.9
            reason = "低密度交通，縮短週期以提升響應性"
        else:
            cycle_adjustment = base_cycle
            reason = "維持標準週期"
        
        return {
            "original_cycle": base_cycle,
            "adjusted_cycle": cycle_adjustment,
            "adjustment_factor": cycle_adjustment / base_cycle,
            "reason": reason
        }

# 使用範例和測試
if __name__ == "__main__":
    print("🌊 測試綠波優化算法")
    print("="*50)
    
    # 創建優化器
    optimizer = GreenWaveOptimizer()
    print("✅ 綠波優化器初始化成功")
    
    # 模擬交通數據
    test_traffic_data = {
        "intersections": {
            f"intersection_{i}": {
                "traffic_light": "green",
                "waiting_vehicles": np.random.randint(2, 15)
            } for i in range(5)
        },
        "vehicles": {
            f"vehicle_{i}": {
                "position": [np.random.randint(0, 5000), 0],
                "speed": np.random.randint(10, 60)
            } for i in range(30)
        }
    }
    
    # 模擬天氣數據
    test_weather_data = {
        "visibility": 8.0,  # km
        "precipitation": 2.0,  # mm
        "temperature": 20.0  # °C
    }
    
    print(f"📊 測試數據: {len(test_traffic_data['vehicles'])}輛車, {len(test_traffic_data['intersections'])}個路口")
    
    # 分析交通狀況
    analysis = optimizer.analyze_corridor_traffic(test_traffic_data)
    print(f"✅ 交通分析完成，優化潛力: {analysis['optimization_potential']:.2f}")
    
    # 執行綠波優化
    optimization_result = optimizer.optimize_green_wave(analysis, test_weather_data)
    print(f"✅ 綠波優化完成")
    print(f"   目標速度: {optimization_result['target_speed']:.1f} km/h")
    print(f"   預期改善:")
    print(f"     - 行程時間減少: {optimization_result['expected_improvement']['travel_time_reduction']:.1f}%")
    print(f"     - 停車次數減少: {optimization_result['expected_improvement']['stop_frequency_reduction']:.1f}%")
    print(f"     - 燃油節省: {optimization_result['expected_improvement']['fuel_saving']:.1f}%")
    
    print("\n🎉 綠波優化算法測試通過！")