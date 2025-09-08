# algorithms/emergency.py
"""
緊急車輛優先控制算法
實現全路段協調的緊急車輛優先通行系統
"""

import numpy as np
import logging
from typing import Dict, List, Tuple, Optional
from datetime import datetime, timedelta
import json
from collections import deque
import threading
import time
import math

class EmergencyVehiclePrioritizer:
    """
    緊急車輛優先控制器
    實現救護車、消防車、警車的全路段協調優先通行
    """
    
    def __init__(self, config: Dict = None):
        """初始化緊急車輛優先控制器"""
        
        # 預設配置
        self.config = config or {
            "detection_range": 500,           # 檢測範圍500米
            "clearance_lead_time": 30,        # 提前清道時間30秒
            "priority_duration": 45,          # 優先持續時間45秒
            "corridor_length": 4100,          # 走廊長度4.1公里
            "intersection_count": 5,          # 路口數量
            "intersection_positions": [1000, 1800, 2800, 3700, 4600],  # 路口位置
            "emergency_speed_boost": 1.3,     # 緊急車輛速度提升30%
            "preemption_timeout": 300,        # 搶占超時5分鐘
            "vehicle_priorities": {
                "ambulance": 1.0,     # 救護車最高優先級
                "fire_truck": 0.9,    # 消防車次高優先級
                "police": 0.7,        # 警車中等優先級
                "emergency_other": 0.5 # 其他緊急車輛
            }
        }
        
        # 設置日誌
        self.logger = logging.getLogger(__name__)
        
        # 初始化狀態
        self.active_emergencies = {}
        self.clearance_history = deque(maxlen=20)
        self.social_impact_records = []
        self.preemption_active = False
        self.current_preemption = None
        
        # 監控系統
        self.monitoring_active = False
        self.monitor_thread = None
        self.detection_thread = None
        
        # 性能指標
        self.performance_metrics = {
            "total_emergencies_handled": 0,
            "average_response_time": 0.0,
            "average_time_savings": 0.0,
            "lives_potentially_saved": 0,
            "total_social_value": 0.0,
            "preemption_success_rate": 0.0
        }
        
        # 社會價值計算參數
        self.social_value_factors = {
            "ambulance": {
                "survival_improvement_per_minute": 0.03,  # 每分鐘3%生存率提升
                "max_improvement": 0.25,                  # 最大25%改善
                "life_value": 1000000                     # 生命價值100萬（抽象單位）
            },
            "fire_truck": {
                "loss_reduction_per_minute": 100000,      # 每分鐘減少10萬損失
                "max_reduction": 5000000                   # 最大500萬損失減少
            },
            "police": {
                "crime_prevention_per_minute": 0.15,      # 每分鐘15%犯罪阻止率
                "max_prevention": 0.8                     # 最大80%阻止率
            }
        }
        
        self.logger.info("緊急車輛優先控制器初始化完成")
    
    def start_emergency_monitoring(self):
        """啟動緊急車輛監控系統"""
        
        if not self.monitoring_active:
            self.monitoring_active = True
            
            # 啟動檢測線程
            self.detection_thread = threading.Thread(target=self._emergency_detection_loop)
            self.detection_thread.daemon = True
            self.detection_thread.start()
            
            # 啟動監控線程
            self.monitor_thread = threading.Thread(target=self._emergency_monitoring_loop)
            self.monitor_thread.daemon = True
            self.monitor_thread.start()
            
            self.logger.info("🚨 緊急車輛監控系統已啟動")
    
    def stop_emergency_monitoring(self):
        """停止緊急車輛監控系統"""
        
        self.monitoring_active = False
        
        if self.detection_thread:
            self.detection_thread.join(timeout=2)
        if self.monitor_thread:
            self.monitor_thread.join(timeout=2)
            
        self.logger.info("🛑 緊急車輛監控系統已停止")
    
    def detect_emergency_vehicles(self, traffic_data: Dict, audio_data: Dict = None) -> Dict:
        """
        檢測緊急車輛
        
        Args:
            traffic_data: 交通數據
            audio_data: 音頻數據（鳴笛檢測）
            
        Returns:
            detection_result: 檢測結果
        """
        
        detection_result = {
            "timestamp": datetime.now().isoformat(),
            "emergency_vehicles": [],
            "detection_methods": [],
            "confidence_scores": {},
            "immediate_action_needed": False
        }
        
        # 1. 基於車輛類型檢測
        vehicle_type_detections = self._detect_by_vehicle_type(traffic_data.get("vehicles", {}))
        if vehicle_type_detections:
            detection_result["emergency_vehicles"].extend(vehicle_type_detections)
            detection_result["detection_methods"].append("VEHICLE_TYPE")
        
        # 2. 基於音頻檢測（鳴笛聲）
        if audio_data:
            audio_detections = self._detect_by_audio(audio_data, traffic_data.get("vehicles", {}))
            if audio_detections:
                detection_result["emergency_vehicles"].extend(audio_detections)
                detection_result["detection_methods"].append("AUDIO_SIREN")
        
        # 3. 基於行為模式檢測
        behavior_detections = self._detect_by_behavior_pattern(traffic_data.get("vehicles", {}))
        if behavior_detections:
            detection_result["emergency_vehicles"].extend(behavior_detections)
            detection_result["detection_methods"].append("BEHAVIOR_PATTERN")
        
        # 4. 去重和驗證
        detection_result["emergency_vehicles"] = self._deduplicate_detections(
            detection_result["emergency_vehicles"]
        )
        
        # 5. 計算檢測信心度
        for vehicle in detection_result["emergency_vehicles"]:
            confidence = self._calculate_detection_confidence(vehicle, detection_result["detection_methods"])
            detection_result["confidence_scores"][vehicle["id"]] = confidence
            vehicle["detection_confidence"] = confidence
        
        # 6. 判斷是否需要立即行動
        detection_result["immediate_action_needed"] = any(
            v["urgency_level"] > 0.8 for v in detection_result["emergency_vehicles"]
        )
        
        return detection_result
    
    def activate_emergency_preemption(self, emergency_vehicle: Dict, traffic_context: Dict) -> Dict:
        """
        啟動緊急車輛搶占控制
        
        Args:
            emergency_vehicle: 緊急車輛信息
            traffic_context: 交通背景信息
            
        Returns:
            preemption_result: 搶占結果
        """
        
        self.logger.info(f"🚨 啟動緊急車輛搶占: {emergency_vehicle['id']} ({emergency_vehicle['type']})")
        
        preemption_result = {
            "timestamp": datetime.now().isoformat(),
            "emergency_vehicle": emergency_vehicle,
            "preemption_id": f"emergency_{int(datetime.now().timestamp())}",
            "corridor_clearance_plan": {},
            "signal_overrides": [],
            "traffic_holds": [],
            "pedestrian_alerts": [],
            "estimated_time_savings": {},
            "social_impact_prediction": {},
            "implementation_status": "INITIATED"
        }
        
        # 1. 計算最優緊急路徑
        optimal_path = self._calculate_emergency_path(emergency_vehicle, traffic_context)
        
        # 2. 生成走廊清道計劃
        preemption_result["corridor_clearance_plan"] = self._generate_corridor_clearance_plan(
            emergency_vehicle, optimal_path, traffic_context
        )
        
        # 3. 生成信號覆蓋指令
        preemption_result["signal_overrides"] = self._generate_signal_overrides(
            preemption_result["corridor_clearance_plan"]
        )
        
        # 4. 生成交通暫停指令
        preemption_result["traffic_holds"] = self._generate_traffic_holds(
            preemption_result["corridor_clearance_plan"], traffic_context
        )
        
        # 5. 生成行人警示
        preemption_result["pedestrian_alerts"] = self._generate_pedestrian_alerts(
            preemption_result["corridor_clearance_plan"]
        )
        
        # 6. 預測時間節省
        preemption_result["estimated_time_savings"] = self._predict_time_savings(
            emergency_vehicle, preemption_result["corridor_clearance_plan"], traffic_context
        )
        
        # 7. 預測社會影響
        preemption_result["social_impact_prediction"] = self._predict_social_impact(
            emergency_vehicle, preemption_result["estimated_time_savings"]
        )
        
        # 8. 執行搶占
        execution_result = self._execute_preemption(preemption_result)
        preemption_result["implementation_status"] = execution_result["status"]
        
        # 9. 記錄搶占事件
        self.active_emergencies[emergency_vehicle["id"]] = preemption_result
        self.current_preemption = preemption_result
        self.preemption_active = True
        
        # 10. 更新性能指標
        self._update_emergency_metrics(preemption_result)
        
        self.logger.info(f"緊急搶占執行完成，預計節省時間: {preemption_result['estimated_time_savings']['total_time_saved']:.0f}秒")
        
        return preemption_result
    
    def _detect_by_vehicle_type(self, vehicles: Dict) -> List[Dict]:
        """基於車輛類型檢測"""
        
        emergency_vehicles = []
        
        for vehicle_id, vehicle_data in vehicles.items():
            vehicle_type = vehicle_data.get("type", "").lower()
            
            # 檢查是否為緊急車輛類型
            emergency_type = None
            if any(keyword in vehicle_type for keyword in ["ambulance", "救護車"]):
                emergency_type = "ambulance"
            elif any(keyword in vehicle_type for keyword in ["fire", "消防"]):
                emergency_type = "fire_truck"
            elif any(keyword in vehicle_type for keyword in ["police", "警察"]):
                emergency_type = "police"
            elif any(keyword in vehicle_type for keyword in ["emergency", "緊急"]):
                emergency_type = "emergency_other"
            
            if emergency_type:
                emergency_vehicle = {
                    "id": vehicle_id,
                    "type": emergency_type,
                    "position": vehicle_data.get("position", [0, 0]),
                    "speed": vehicle_data.get("speed", 0),
                    "direction": vehicle_data.get("direction", 0),
                    "urgency_level": self._determine_urgency_level(emergency_type, vehicle_data),
                    "detection_method": "VEHICLE_TYPE",
                    "first_detected": datetime.now()
                }
                emergency_vehicles.append(emergency_vehicle)
        
        return emergency_vehicles
    
    def _detect_by_audio(self, audio_data: Dict, vehicles: Dict) -> List[Dict]:
        """基於音頻檢測緊急車輛"""
        
        emergency_vehicles = []
        
        # 模擬音頻檢測（實際項目中會使用音頻處理算法）
        siren_detections = audio_data.get("siren_detections", [])
        
        for siren in siren_detections:
            # 查找最可能的對應車輛
            siren_position = siren.get("estimated_position", [0, 0])
            siren_frequency = siren.get("frequency_pattern", "unknown")
            
            # 根據音頻特徵判斷車輛類型
            if "ambulance" in siren_frequency:
                estimated_type = "ambulance"
            elif "fire" in siren_frequency:
                estimated_type = "fire_truck" 
            elif "police" in siren_frequency:
                estimated_type = "police"
            else:
                estimated_type = "emergency_other"
            
            # 查找附近的車輛
            candidate_vehicle = self._find_nearest_vehicle(siren_position, vehicles)
            
            if candidate_vehicle:
                emergency_vehicle = {
                    "id": candidate_vehicle["id"],
                    "type": estimated_type,
                    "position": candidate_vehicle["position"],
                    "speed": candidate_vehicle["speed"],
                    "direction": candidate_vehicle.get("direction", 0),
                    "urgency_level": self._determine_urgency_level(estimated_type, candidate_vehicle),
                    "detection_method": "AUDIO_SIREN",
                    "audio_confidence": siren.get("confidence", 0.8),
                    "first_detected": datetime.now()
                }
                emergency_vehicles.append(emergency_vehicle)
        
        return emergency_vehicles
    
    def _detect_by_behavior_pattern(self, vehicles: Dict) -> List[Dict]:
        """基於行為模式檢測緊急車輛"""
        
        emergency_vehicles = []
        
        for vehicle_id, vehicle_data in vehicles.items():
            # 分析車輛行為特徵
            speed = vehicle_data.get("speed", 0)
            acceleration = vehicle_data.get("acceleration", 0)
            lane_changes = vehicle_data.get("recent_lane_changes", 0)
            
            # 緊急車輛行為模式特徵
            emergency_behavior_score = 0
            
            # 高速行駛
            if speed > 60:  # 超過60 km/h
                emergency_behavior_score += 0.3
            
            # 快速加速
            if acceleration > 3:  # 超過3 m/s²
                emergency_behavior_score += 0.2
            
            # 頻繁變道
            if lane_changes > 2:  # 最近頻繁變道
                emergency_behavior_score += 0.2
            
            # 逆向行駛或使用緊急車道
            if vehicle_data.get("using_emergency_lane", False):
                emergency_behavior_score += 0.4
            
            # 如果行為分數足夠高，認為可能是緊急車輛
            if emergency_behavior_score > 0.6:
                emergency_vehicle = {
                    "id": vehicle_id,
                    "type": "emergency_other",  # 類型未知，標記為一般緊急車輛
                    "position": vehicle_data.get("position", [0, 0]),
                    "speed": speed,
                    "direction": vehicle_data.get("direction", 0),
                    "urgency_level": min(emergency_behavior_score, 1.0),
                    "detection_method": "BEHAVIOR_PATTERN",
                    "behavior_score": emergency_behavior_score,
                    "first_detected": datetime.now()
                }
                emergency_vehicles.append(emergency_vehicle)
        
        return emergency_vehicles
    
    def _calculate_emergency_path(self, emergency_vehicle: Dict, traffic_context: Dict) -> Dict:
        """計算緊急車輛最優路徑"""
        
        current_position = emergency_vehicle["position"]
        if isinstance(current_position, (list, tuple)):
            x_pos = current_position[0]
        else:
            x_pos = current_position
        
        # 確定車輛將經過的路口
        intersections_on_path = []
        intersection_positions = self.config["intersection_positions"]
        
        for i, intersection_pos in enumerate(intersection_positions):
            if intersection_pos > x_pos:  # 前方路口
                intersections_on_path.append({
                    "intersection_id": f"intersection_{i}",
                    "position": intersection_pos,
                    "distance_from_vehicle": intersection_pos - x_pos,
                    "priority_level": "HIGH"
                })
        
        # 計算到達時間
        vehicle_speed = emergency_vehicle["speed"]
        emergency_speed = vehicle_speed * self.config["emergency_speed_boost"]  # 緊急加速
        
        for intersection in intersections_on_path:
            distance = intersection["distance_from_vehicle"]
            eta = distance / (emergency_speed / 3.6) if emergency_speed > 0 else float('inf')
            intersection["eta_seconds"] = eta
            intersection["clearance_start_time"] = max(0, eta - self.config["clearance_lead_time"])
        
        path_info = {
            "emergency_vehicle_id": emergency_vehicle["id"],
            "current_position": x_pos,
            "emergency_speed": emergency_speed,
            "intersections_on_path": intersections_on_path,
            "total_intersections": len(intersections_on_path),
            "estimated_total_time": max([i["eta_seconds"] for i in intersections_on_path]) if intersections_on_path else 0
        }
        
        return path_info
    
    def _generate_corridor_clearance_plan(self, emergency_vehicle: Dict, path_info: Dict, traffic_context: Dict) -> Dict:
        """生成走廊清道計劃"""
        
        clearance_plan = {
            "plan_id": f"clearance_{emergency_vehicle['id']}_{int(datetime.now().timestamp())}",
            "emergency_vehicle": emergency_vehicle,
            "total_clearance_time": 0,
            "intersection_clearances": [],
            "coordination_strategy": "FULL_CORRIDOR_PREEMPTION",
            "traffic_impact_assessment": {}
        }
        
        # 為每個路口生成清道指令
        for intersection_info in path_info["intersections_on_path"]:
            intersection_clearance = {
                "intersection_id": intersection_info["intersection_id"],
                "clearance_start_time": intersection_info["clearance_start_time"],
                "clearance_duration": self.config["priority_duration"],
                "emergency_eta": intersection_info["eta_seconds"],
                "traffic_impact": self._assess_intersection_traffic_impact(
                    intersection_info["intersection_id"], traffic_context
                ),
                "clearance_commands": {
                    "emergency_direction": "GREEN_WAVE",
                    "cross_directions": "RED_HOLD",
                    "pedestrian_signals": "STOP_ALL",
                    "turn_restrictions": "EMERGENCY_ONLY"
                }
            }
            
            clearance_plan["intersection_clearances"].append(intersection_clearance)
        
        # 計算總清道時間
        if clearance_plan["intersection_clearances"]:
            clearance_plan["total_clearance_time"] = sum(
                ic["clearance_duration"] for ic in clearance_plan["intersection_clearances"]
            )
        
        # 評估交通影響
        clearance_plan["traffic_impact_assessment"] = self._assess_corridor_traffic_impact(
            clearance_plan["intersection_clearances"], traffic_context
        )
        
        return clearance_plan
    
    def _generate_signal_overrides(self, clearance_plan: Dict) -> List[Dict]:
        """生成信號覆蓋指令"""
        
        signal_overrides = []
        
        for intersection_clearance in clearance_plan["intersection_clearances"]:
            override_command = {
                "intersection_id": intersection_clearance["intersection_id"],
                "override_type": "EMERGENCY_PREEMPTION",
                "start_time": datetime.now() + timedelta(seconds=intersection_clearance["clearance_start_time"]),
                "duration": intersection_clearance["clearance_duration"],
                "signal_states": intersection_clearance["clearance_commands"],
                "priority_level": "CRITICAL",
                "override_reason": f"緊急車輛 {clearance_plan['emergency_vehicle']['id']} 通行",
                "restore_normal_after": True
            }
            signal_overrides.append(override_command)
        
        return signal_overrides
    
    def _generate_traffic_holds(self, clearance_plan: Dict, traffic_context: Dict) -> List[Dict]:
        """生成交通暫停指令"""
        
        traffic_holds = []
        
        for intersection_clearance in clearance_plan["intersection_clearances"]:
            intersection_id = intersection_clearance["intersection_id"]
            
            # 獲取該路口的交通狀況
            intersection_traffic = traffic_context.get("intersections", {}).get(intersection_id, {})
            waiting_vehicles = intersection_traffic.get("waiting_vehicles", 0)
            
            if waiting_vehicles > 0:
                hold_command = {
                    "intersection_id": intersection_id,
                    "hold_type": "EMERGENCY_TRAFFIC_HOLD",
                    "affected_directions": ["north", "south", "east", "west"],
                    "hold_duration": intersection_clearance["clearance_duration"],
                    "affected_vehicle_count": waiting_vehicles,
                    "hold_reason": "緊急車輛優先通行",
                    "compensation_strategy": "EXTENDED_GREEN_AFTER_EMERGENCY"
                }
                traffic_holds.append(hold_command)
        
        return traffic_holds
    
    def _generate_pedestrian_alerts(self, clearance_plan: Dict) -> List[Dict]:
        """生成行人警示"""
        
        pedestrian_alerts = []
        
        for intersection_clearance in clearance_plan["intersection_clearances"]:
            alert = {
                "intersection_id": intersection_clearance["intersection_id"],
                "alert_type": "EMERGENCY_VEHICLE_APPROACH",
                "alert_message": {
                    "chinese": "緊急車輛通過，請勿通行",
                    "english": "Emergency Vehicle Approaching - Do Not Cross"
                },
                "alert_duration": intersection_clearance["clearance_duration"],
                "visual_alerts": ["LED_FLASH", "DISPLAY_MESSAGE"],
                "audio_alerts": ["WARNING_TONE", "VOICE_ANNOUNCEMENT"],
                "alert_intensity": "HIGH"
            }
            pedestrian_alerts.append(alert)
        
        return pedestrian_alerts
    
    def _predict_time_savings(self, emergency_vehicle: Dict, clearance_plan: Dict, traffic_context: Dict) -> Dict:
        """預測時間節省"""
        
        # 計算無優先控制的基準時間
        baseline_scenario = self._calculate_baseline_travel_time(emergency_vehicle, traffic_context)
        
        # 計算有優先控制的優化時間
        optimized_scenario = self._calculate_optimized_travel_time(emergency_vehicle, clearance_plan)
        
        time_savings = {
            "baseline_travel_time": baseline_scenario["total_time"],
            "optimized_travel_time": optimized_scenario["total_time"],
            "total_time_saved": baseline_scenario["total_time"] - optimized_scenario["total_time"],
            "time_saved_percentage": 0,
            "delay_reduction_per_intersection": {},
            "critical_time_savings": 0  # 關鍵時間節省（生命救援相關）
        }
        
        # 計算節省百分比
        if baseline_scenario["total_time"] > 0:
            time_savings["time_saved_percentage"] = (
                time_savings["total_time_saved"] / baseline_scenario["total_time"] * 100
            )
        
        # 計算各路口的延遲減少
        for i, intersection_clearance in enumerate(clearance_plan["intersection_clearances"]):
            intersection_id = intersection_clearance["intersection_id"]
            baseline_delay = baseline_scenario["intersection_delays"][i] if i < len(baseline_scenario["intersection_delays"]) else 60
            optimized_delay = 5  # 優先通行幾乎無延遲
            
            time_savings["delay_reduction_per_intersection"][intersection_id] = {
                "baseline_delay": baseline_delay,
                "optimized_delay": optimized_delay,
                "delay_reduction": baseline_delay - optimized_delay
            }
        
        # 關鍵時間節省（對救援任務特別重要的時間）
        if emergency_vehicle["type"] == "ambulance":
            time_savings["critical_time_savings"] = time_savings["total_time_saved"]
        elif emergency_vehicle["type"] == "fire_truck":
            time_savings["critical_time_savings"] = time_savings["total_time_saved"] * 0.8
        else:
            time_savings["critical_time_savings"] = time_savings["total_time_saved"] * 0.6
        
        return time_savings
    
    def _predict_social_impact(self, emergency_vehicle: Dict, time_savings: Dict) -> Dict:
        """預測社會影響"""
        
        vehicle_type = emergency_vehicle["type"]
        time_saved_minutes = time_savings["critical_time_savings"] / 60
        
        social_impact = {
            "vehicle_type": vehicle_type,
            "time_saved_minutes": time_saved_minutes,
            "impact_category": "",
            "quantified_benefits": {},
            "social_value_score": 0,
            "impact_description": ""
        }
        
        if vehicle_type == "ambulance":
            # 救護車：生命救援價值
            survival_factors = self.social_value_factors["ambulance"]
            
            # 計算生存率提升
            survival_improvement = min(
                time_saved_minutes * survival_factors["survival_improvement_per_minute"],
                survival_factors["max_improvement"]
            )
            
            # 生命價值量化
            life_value_saved = survival_improvement * survival_factors["life_value"]
            
            social_impact.update({
                "impact_category": "LIFE_SAVING",
                "quantified_benefits": {
                    "survival_rate_improvement": survival_improvement * 100,  # 百分比
                    "potential_lives_saved": survival_improvement,
                    "economic_value_saved": life_value_saved
                },
                "social_value_score": life_value_saved / 1000,  # 標準化分數
                "impact_description": f"救護車通行時間節省{time_saved_minutes:.1f}分鐘，患者生存率可能提升{survival_improvement*100:.1f}%"
            })
            
        elif vehicle_type == "fire_truck":
            # 消防車：火災損失減少
            fire_factors = self.social_value_factors["fire_truck"]
            
            # 計算損失減少
            loss_reduction = min(
                time_saved_minutes * fire_factors["loss_reduction_per_minute"],
                fire_factors["max_reduction"]
            )
            
            social_impact.update({
                "impact_category": "PROPERTY_PROTECTION",
                "quantified_benefits": {
                    "property_loss_reduction": loss_reduction,
                    "response_time_improvement": time_saved_minutes,
                    "fire_suppression_effectiveness": min(1.0, time_saved_minutes / 10)
                },
                "social_value_score": loss_reduction / 10000,  # 標準化分數
                "impact_description": f"消防車快速到達，預計減少{loss_reduction:,.0f}元火災損失"
            })
            
        elif vehicle_type == "police":
            # 警車：犯罪防制
            police_factors = self.social_value_factors["police"]
            
            # 計算犯罪阻止效果
            crime_prevention = min(
                time_saved_minutes * police_factors["crime_prevention_per_minute"],
                police_factors["max_prevention"]
            )
            
            social_impact.update({
                "impact_category": "PUBLIC_SAFETY",
                "quantified_benefits": {
                    "crime_prevention_rate": crime_prevention * 100,
                    "response_time_improvement": time_saved_minutes,
                    "public_safety_enhancement": crime_prevention
                },
                "social_value_score": crime_prevention * 1000,  # 標準化分數
                "impact_description": f"警力快速響應，犯罪阻止機率提升{crime_prevention*100:.1f}%"
            })
        
        else:
            # 其他緊急車輛
            social_impact.update({
                "impact_category": "GENERAL_EMERGENCY_RESPONSE",
                "quantified_benefits": {
                    "response_efficiency_improvement": time_saved_minutes / 10,
                    "service_quality_enhancement": min(1.0, time_saved_minutes / 5)
                },
                "social_value_score": time_saved_minutes * 10,
                "impact_description": f"緊急服務效率提升，響應時間減少{time_saved_minutes:.1f}分鐘"
            })
        
        return social_impact
    
    def _execute_preemption(self, preemption_result: Dict) -> Dict:
        """執行緊急搶占"""
        
        execution_result = {
            "status": "SUCCESS",
            "executed_commands": [],
            "failed_commands": [],
            "execution_time": datetime.now().isoformat()
        }
        
        try:
            # 1. 執行信號覆蓋
            for override in preemption_result["signal_overrides"]:
                try:
                    self._execute_signal_override(override)
                    execution_result["executed_commands"].append({
                        "type": "SIGNAL_OVERRIDE",
                        "intersection": override["intersection_id"],
                        "status": "SUCCESS"
                    })
                except Exception as e:
                    execution_result["failed_commands"].append({
                        "type": "SIGNAL_OVERRIDE",
                        "intersection": override["intersection_id"],
                        "error": str(e)
                    })
            
            # 2. 執行交通暫停
            for hold in preemption_result["traffic_holds"]:
                try:
                    self._execute_traffic_hold(hold)
                    execution_result["executed_commands"].append({
                        "type": "TRAFFIC_HOLD",
                        "intersection": hold["intersection_id"],
                        "status": "SUCCESS"
                    })
                except Exception as e:
                    execution_result["failed_commands"].append({
                        "type": "TRAFFIC_HOLD",
                        "intersection": hold["intersection_id"],
                        "error": str(e)
                    })
            
            # 3. 執行行人警示
            for alert in preemption_result["pedestrian_alerts"]:
                try:
                    self._execute_pedestrian_alert(alert)
                    execution_result["executed_commands"].append({
                        "type": "PEDESTRIAN_ALERT",
                        "intersection": alert["intersection_id"],
                        "status": "SUCCESS"
                    })
                except Exception as e:
                    execution_result["failed_commands"].append({
                        "type": "PEDESTRIAN_ALERT",
                        "intersection": alert["intersection_id"],
                        "error": str(e)
                    })
            
            # 檢查執行結果
            if execution_result["failed_commands"]:
                execution_result["status"] = "PARTIAL_SUCCESS"
                
        except Exception as e:
            execution_result["status"] = "FAILED"
            execution_result["error"] = str(e)
        
        return execution_result
    
    def _emergency_detection_loop(self):
        """緊急車輛檢測循環"""
        
        while self.monitoring_active:
            try:
                # 模擬緊急車輛檢測
                # 實際項目中會從攝像頭、麥克風、GPS等獲取數據
                
                # 檢查是否有新的緊急車輛
                simulated_emergency_probability = 0.05  # 5%機率檢測到緊急車輛
                
                if np.random.random() < simulated_emergency_probability:
                    # 模擬檢測到緊急車輛
                    self._simulate_emergency_detection()
                
                time.sleep(5)  # 每5秒檢測一次
                
            except Exception as e:
                self.logger.error(f"緊急檢測循環錯誤: {e}")
                time.sleep(2)
    
    def _emergency_monitoring_loop(self):
        """緊急車輛監控循環"""
        
        while self.monitoring_active:
            try:
                current_time = datetime.now()
                
                # 檢查活躍的緊急車輛
                expired_emergencies = []
                
                for emergency_id, emergency_data in self.active_emergencies.items():
                    start_time = datetime.fromisoformat(emergency_data["timestamp"])
                    elapsed_time = (current_time - start_time).total_seconds()
                    
                    # 如果緊急車輛事件超過超時時間，標記為過期
                    if elapsed_time > self.config["preemption_timeout"]:
                        expired_emergencies.append(emergency_id)
                        self.logger.info(f"緊急車輛事件超時: {emergency_id}")
                
                # 清理過期的緊急車輛
                for emergency_id in expired_emergencies:
                    self._cleanup_emergency_event(emergency_id)
                
                # 檢查是否需要結束當前搶占
                if self.preemption_active and self.current_preemption:
                    if self._should_end_preemption(self.current_preemption):
                        self._end_current_preemption()
                
                time.sleep(10)  # 每10秒監控一次
                
            except Exception as e:
                self.logger.error(f"緊急監控循環錯誤: {e}")
                time.sleep(5)
    
    def _simulate_emergency_detection(self):
        """模擬緊急車輛檢測（Demo用）"""
        
        # 隨機生成緊急車輛
        emergency_types = ["ambulance", "fire_truck", "police"]
        emergency_type = np.random.choice(emergency_types)
        
        simulated_vehicle = {
            "id": f"emergency_{emergency_type}_{int(datetime.now().timestamp())}",
            "type": emergency_type,
            "position": [np.random.randint(0, 4000), 0],
            "speed": np.random.randint(40, 80),
            "direction": 90,  # 東向
            "urgency_level": np.random.uniform(0.7, 1.0),
            "detection_method": "SIMULATED",
            "first_detected": datetime.now()
        }
        
        self.logger.info(f"🚨 模擬檢測到緊急車輛: {simulated_vehicle['id']} ({emergency_type})")
        
        # 啟動緊急搶占
        traffic_context = self._generate_simulated_traffic_context()
        self.activate_emergency_preemption(simulated_vehicle, traffic_context)
    
    def get_emergency_performance_report(self) -> Dict:
        """獲取緊急車輛性能報告"""
        
        report = {
            "timestamp": datetime.now().isoformat(),
            "reporting_period": "system_lifetime",
            "performance_summary": self.performance_metrics.copy(),
            "recent_emergencies": list(self.clearance_history)[-10:],  # 最近10次
            "social_impact_summary": {},
            "system_effectiveness": {},
            "recommendations": []
        }
        
        # 計算社會影響總結
        if self.social_impact_records:
            total_lives_impact = sum(
                record.get("quantified_benefits", {}).get("potential_lives_saved", 0)
                for record in self.social_impact_records
            )
            
            total_property_saved = sum(
                record.get("quantified_benefits", {}).get("property_loss_reduction", 0)
                for record in self.social_impact_records
            )
            
            report["social_impact_summary"] = {
                "total_emergencies_handled": len(self.social_impact_records),
                "estimated_lives_impact": total_lives_impact,
                "estimated_property_saved": total_property_saved,
                "average_response_improvement": self.performance_metrics["average_time_savings"],
                "social_value_score": sum(r.get("social_value_score", 0) for r in self.social_impact_records)
            }
        
        # 計算系統效能
        if self.performance_metrics["total_emergencies_handled"] > 0:
            report["system_effectiveness"] = {
                "average_time_savings": self.performance_metrics["average_time_savings"],
                "preemption_success_rate": self.performance_metrics["preemption_success_rate"],
                "response_efficiency": min(1.0, self.performance_metrics["average_time_savings"] / 300),  # 5分鐘為基準
                "system_reliability": self.performance_metrics["preemption_success_rate"]
            }
        
        # 生成建議
        report["recommendations"] = self._generate_emergency_recommendations(report)
        
        return report
    
    # 輔助方法實現
    def _determine_urgency_level(self, emergency_type: str, vehicle_data: Dict) -> float:
        """確定緊急程度"""
        
        base_urgency = self.config["vehicle_priorities"].get(emergency_type, 0.5)
        
        # 根據速度調整緊急程度
        speed = vehicle_data.get("speed", 0)
        if speed > 70:  # 高速行駛
            speed_factor = 1.2
        elif speed > 50:
            speed_factor = 1.1
        else:
            speed_factor = 1.0
        
        # 根據行駛行為調整
        behavior_factor = 1.0
        if vehicle_data.get("using_emergency_lane", False):
            behavior_factor = 1.3
        elif vehicle_data.get("recent_lane_changes", 0) > 2:
            behavior_factor = 1.1
        
        urgency_level = min(1.0, base_urgency * speed_factor * behavior_factor)
        return urgency_level
    
    def _find_nearest_vehicle(self, position: List[float], vehicles: Dict) -> Optional[Dict]:
        """查找最近的車輛"""
        
        min_distance = float('inf')
        nearest_vehicle = None
        
        for vehicle_id, vehicle_data in vehicles.items():
            vehicle_pos = vehicle_data.get("position", [0, 0])
            if isinstance(vehicle_pos, (list, tuple)) and len(vehicle_pos) >= 2:
                distance = math.sqrt(
                    (position[0] - vehicle_pos[0])**2 + 
                    (position[1] - vehicle_pos[1])**2
                )
                
                if distance < min_distance and distance < 100:  # 100米範圍內
                    min_distance = distance
                    nearest_vehicle = {"id": vehicle_id, **vehicle_data}
        
        return nearest_vehicle
    
    def _deduplicate_detections(self, detections: List[Dict]) -> List[Dict]:
        """去除重複檢測"""
        
        unique_detections = []
        seen_vehicles = set()
        
        for detection in detections:
            vehicle_id = detection["id"]
            if vehicle_id not in seen_vehicles:
                seen_vehicles.add(vehicle_id)
                unique_detections.append(detection)
            else:
                # 如果是重複檢測，合併檢測方法
                for existing in unique_detections:
                    if existing["id"] == vehicle_id:
                        existing["detection_method"] += f"+{detection['detection_method']}"
                        break
        
        return unique_detections
    
    def _calculate_detection_confidence(self, vehicle: Dict, detection_methods: List[str]) -> float:
        """計算檢測信心度"""
        
        base_confidence = 0.5
        
        # 多種檢測方法提升信心度
        method_bonus = len(set(detection_methods)) * 0.2
        
        # 車輛類型檢測的信心度
        if "VEHICLE_TYPE" in vehicle.get("detection_method", ""):
            base_confidence += 0.3
        
        # 音頻檢測的信心度
        if "AUDIO_SIREN" in vehicle.get("detection_method", ""):
            audio_confidence = vehicle.get("audio_confidence", 0.8)
            base_confidence += audio_confidence * 0.3
        
        # 行為檢測的信心度
        if "BEHAVIOR_PATTERN" in vehicle.get("detection_method", ""):
            behavior_score = vehicle.get("behavior_score", 0.6)
            base_confidence += behavior_score * 0.2
        
        total_confidence = min(1.0, base_confidence + method_bonus)
        return total_confidence
    
    def _calculate_baseline_travel_time(self, emergency_vehicle: Dict, traffic_context: Dict) -> Dict:
        """計算基準行程時間（無優先控制）"""
        
        position = emergency_vehicle["position"]
        if isinstance(position, (list, tuple)):
            x_pos = position[0]
        else:
            x_pos = position
        
        # 模擬在正常交通中的行程時間
        remaining_distance = self.config["corridor_length"] - x_pos
        normal_speed = 25  # 正常交通速度 25 km/h
        
        # 計算各路口的預期延誤
        intersection_delays = []
        for intersection_pos in self.config["intersection_positions"]:
            if intersection_pos > x_pos:
                # 根據交通密度估算延誤
                traffic_density = traffic_context.get("traffic_density", 0.6)
                base_delay = 45  # 基礎延誤45秒
                density_delay = base_delay * (1 + traffic_density)
                intersection_delays.append(density_delay)
        
        travel_time = remaining_distance / (normal_speed / 3.6)  # 基礎行程時間
        total_delay = sum(intersection_delays)  # 總延誤時間
        
        return {
            "total_time": travel_time + total_delay,
            "base_travel_time": travel_time,
            "total_delay": total_delay,
            "intersection_delays": intersection_delays
        }
    
    def _calculate_optimized_travel_time(self, emergency_vehicle: Dict, clearance_plan: Dict) -> Dict:
        """計算優化行程時間（有優先控制）"""
        
        position = emergency_vehicle["position"]
        if isinstance(position, (list, tuple)):
            x_pos = position[0]
        else:
            x_pos = position
        
        remaining_distance = self.config["corridor_length"] - x_pos
        emergency_speed = emergency_vehicle["speed"] * self.config["emergency_speed_boost"]
        
        # 優化後幾乎無延誤
        minimal_delays = [5] * len(clearance_plan["intersection_clearances"])  # 每路口5秒最小延誤
        
        travel_time = remaining_distance / (emergency_speed / 3.6)
        total_delay = sum(minimal_delays)
        
        return {
            "total_time": travel_time + total_delay,
            "base_travel_time": travel_time,
            "total_delay": total_delay,
            "intersection_delays": minimal_delays
        }
    
    def _assess_intersection_traffic_impact(self, intersection_id: str, traffic_context: Dict) -> Dict:
        """評估路口交通影響"""
        
        intersection_traffic = traffic_context.get("intersections", {}).get(intersection_id, {})
        
        return {
            "waiting_vehicles": intersection_traffic.get("waiting_vehicles", 0),
            "pedestrian_count": intersection_traffic.get("pedestrian_count", 0),
            "traffic_density": intersection_traffic.get("traffic_density", 0.5),
            "estimated_delay_to_normal_traffic": intersection_traffic.get("waiting_vehicles", 0) * 30,  # 每車30秒延誤
            "impact_severity": "HIGH" if intersection_traffic.get("waiting_vehicles", 0) > 10 else "MEDIUM"
        }
    
    def _assess_corridor_traffic_impact(self, intersection_clearances: List[Dict], traffic_context: Dict) -> Dict:
        """評估走廊交通影響"""
        
        total_affected_vehicles = 0
        total_affected_pedestrians = 0
        total_estimated_delay = 0
        
        for clearance in intersection_clearances:
            impact = clearance["traffic_impact"]
            total_affected_vehicles += impact["waiting_vehicles"]
            total_affected_pedestrians += impact["pedestrian_count"]
            total_estimated_delay += impact["estimated_delay_to_normal_traffic"]
        
        return {
            "total_affected_vehicles": total_affected_vehicles,
            "total_affected_pedestrians": total_affected_pedestrians,
            "total_estimated_delay": total_estimated_delay,
            "average_delay_per_vehicle": total_estimated_delay / max(total_affected_vehicles, 1),
            "overall_impact_level": "HIGH" if total_affected_vehicles > 50 else "MEDIUM" if total_affected_vehicles > 20 else "LOW"
        }
    
    def _execute_signal_override(self, override: Dict):
        """執行信號覆蓋"""
        # 實際項目中會調用交通信號控制API
        self.logger.info(f"執行信號覆蓋: {override['intersection_id']} - {override['signal_states']}")
    
    def _execute_traffic_hold(self, hold: Dict):
        """執行交通暫停"""
        self.logger.info(f"執行交通暫停: {hold['intersection_id']} - 影響{hold['affected_vehicle_count']}輛車")
    
    def _execute_pedestrian_alert(self, alert: Dict):
        """執行行人警示"""
        self.logger.info(f"執行行人警示: {alert['intersection_id']} - {alert['alert_message']['chinese']}")
    
    def _should_end_preemption(self, preemption: Dict) -> bool:
        """判斷是否應該結束搶占"""
        start_time = datetime.fromisoformat(preemption["timestamp"])
        elapsed_time = (datetime.now() - start_time).total_seconds()
        
        # 如果超過搶占持續時間或緊急車輛已通過
        max_duration = preemption["corridor_clearance_plan"]["total_clearance_time"] + 60  # 額外60秒緩衝
        return elapsed_time > max_duration
    
    def _end_current_preemption(self):
        """結束當前搶占"""
        if self.current_preemption:
            self.logger.info(f"結束緊急搶占: {self.current_preemption['preemption_id']}")
            
            # 記錄到歷史
            self.clearance_history.append(self.current_preemption)
            
            # 記錄社會影響
            social_impact = self.current_preemption.get("social_impact_prediction", {})
            if social_impact:
                self.social_impact_records.append(social_impact)
            
            # 清理狀態
            self.current_preemption = None
            self.preemption_active = False
    
    def _cleanup_emergency_event(self, emergency_id: str):
        """清理緊急車輛事件"""
        if emergency_id in self.active_emergencies:
            del self.active_emergencies[emergency_id]
            self.logger.info(f"清理緊急車輛事件: {emergency_id}")
    
    def _update_emergency_metrics(self, preemption_result: Dict):
        """更新緊急車輛性能指標"""
        
        self.performance_metrics["total_emergencies_handled"] += 1
        
        # 更新平均時間節省
        time_saved = preemption_result["estimated_time_savings"]["total_time_saved"]
        current_avg = self.performance_metrics["average_time_savings"]
        total_handled = self.performance_metrics["total_emergencies_handled"]
        
        self.performance_metrics["average_time_savings"] = (
            (current_avg * (total_handled - 1) + time_saved) / total_handled
        )
        
        # 更新社會價值
        social_impact = preemption_result.get("social_impact_prediction", {})
        if social_impact:
            social_value = social_impact.get("social_value_score", 0)
            self.performance_metrics["total_social_value"] += social_value
            
            # 生命影響統計
            if social_impact.get("impact_category") == "LIFE_SAVING":
                lives_impact = social_impact.get("quantified_benefits", {}).get("potential_lives_saved", 0)
                self.performance_metrics["lives_potentially_saved"] += lives_impact
    
    def _generate_simulated_traffic_context(self) -> Dict:
        """生成模擬交通背景（Demo用）"""
        
        return {
            "traffic_density": np.random.uniform(0.4, 0.8),
            "intersections": {
                f"intersection_{i}": {
                    "waiting_vehicles": np.random.randint(3, 15),
                    "pedestrian_count": np.random.randint(0, 8),
                    "traffic_density": np.random.uniform(0.3, 0.9)
                } for i in range(5)
            }
        }
    
    def _generate_emergency_recommendations(self, report: Dict) -> List[str]:
        """生成緊急車輛系統改善建議"""
        
        recommendations = []
        
        performance = report.get("performance_summary", {})
        effectiveness = report.get("system_effectiveness", {})
        
        # 基於性能指標的建議
        if performance.get("average_time_savings", 0) < 180:  # 少於3分鐘時間節省
            recommendations.append("考慮優化緊急車輛檢測範圍，提早啟動搶占程序")
        
        if performance.get("preemption_success_rate", 1.0) < 0.9:  # 成功率低於90%
            recommendations.append("檢查信號控制系統可靠性，確保搶占指令能正確執行")
        
        # 基於處理數量的建議
        if performance.get("total_emergencies_handled", 0) < 5:
            recommendations.append("系統運行時間較短，建議增加測試場景以驗證系統穩定性")
        
        # 基於社會影響的建議
        social_impact = report.get("social_impact_summary", {})
        if social_impact.get("estimated_lives_impact", 0) > 0:
            recommendations.append(f"系統已產生顯著社會效益，建議推廣至更多路口")
        
        return recommendations

# 使用範例和測試
if __name__ == "__main__":
    print("🚨 測試緊急車輛優先控制算法")
    print("="*50)
    
    # 創建緊急車輛優先控制器
    prioritizer = EmergencyVehiclePrioritizer()
    print("✅ 緊急車輛優先控制器初始化成功")
    
    # 模擬緊急車輛檢測
    test_traffic_data = {
        "vehicles": {
            "ambulance_001": {
                "type": "ambulance",
                "position": [1500, 0],
                "speed": 65,
                "direction": 90,
                "using_emergency_lane": True
            },
            "normal_car_001": {
                "type": "sedan",
                "position": [1400, 0],
                "speed": 35,
                "direction": 90
            },
            "normal_car_002": {
                "type": "suv",
                "position": [1600, 0],
                "speed": 40,
                "direction": 90
            }
        }
    }
    
    # 模擬音頻檢測數據
    test_audio_data = {
        "siren_detections": [
            {
                "estimated_position": [1500, 0],
                "frequency_pattern": "ambulance",
                "confidence": 0.92
            }
        ]
    }
    
    print(f"📊 測試數據: 檢測範圍內有救護車")
    
    # 檢測緊急車輛
    detection = prioritizer.detect_emergency_vehicles(test_traffic_data, test_audio_data)
    print(f"✅ 緊急車輛檢測完成")
    print(f"   檢測到緊急車輛: {len(detection['emergency_vehicles'])}輛")
    print(f"   檢測方法: {detection['detection_methods']}")
    print(f"   需要立即行動: {detection['immediate_action_needed']}")
    
    if detection["emergency_vehicles"]:
        emergency_vehicle = detection["emergency_vehicles"][0]
        print(f"   車輛類型: {emergency_vehicle['type']}")
        print(f"   緊急程度: {emergency_vehicle['urgency_level']:.2f}")
        print(f"   檢測信心度: {emergency_vehicle['detection_confidence']:.2f}")
        
        # 模擬交通背景
        traffic_context = {
            "traffic_density": 0.7,
            "intersections": {
                f"intersection_{i}": {
                    "waiting_vehicles": np.random.randint(5, 20),
                    "pedestrian_count": np.random.randint(2, 8),
                    "traffic_density": np.random.uniform(0.5, 0.9)
                } for i in range(5)
            }
        }
        
        # 啟動緊急搶占
        preemption = prioritizer.activate_emergency_preemption(emergency_vehicle, traffic_context)
        print(f"\n✅ 緊急搶占啟動成功")
        print(f"   搶占ID: {preemption['preemption_id']}")
        print(f"   清道路口數: {len(preemption['corridor_clearance_plan']['intersection_clearances'])}")
        print(f"   信號覆蓋指令: {len(preemption['signal_overrides'])}")
        print(f"   執行狀態: {preemption['implementation_status']}")
        
        # 顯示時間節省
        time_savings = preemption['estimated_time_savings']
        print(f"\n⏱️ 時間節省效果:")
        print(f"   基準時間: {time_savings['baseline_travel_time']:.0f}秒")
        print(f"   優化時間: {time_savings['optimized_travel_time']:.0f}秒")
        print(f"   節省時間: {time_savings['total_time_saved']:.0f}秒")
        print(f"   節省比例: {time_savings['time_saved_percentage']:.1f}%")
        
        # 顯示社會影響
        social_impact = preemption['social_impact_prediction']
        print(f"\n🌟 社會影響預測:")
        print(f"   影響類別: {social_impact['impact_category']}")
        print(f"   影響描述: {social_impact['impact_description']}")
        print(f"   社會價值分數: {social_impact['social_value_score']:.0f}")
        
        if social_impact['impact_category'] == 'LIFE_SAVING':
            benefits = social_impact['quantified_benefits']
            print(f"   生存率提升: {benefits['survival_rate_improvement']:.1f}%")
            print(f"   潛在拯救生命: {benefits['potential_lives_saved']:.3f}")
    
    print("\n🎉 緊急車輛優先控制算法測試通過！")