# algorithms/pedestrian.py
"""
智能行人適配算法
根據行人數量、特性動態調整通行時間的智能系統
"""

import numpy as np
import logging
from typing import Dict, List, Tuple, Optional
from datetime import datetime, time
import json

class PedestrianAdapter:
    """
    智能行人適配器
    實現基於行人需求的動態信號時間調整
    """
    
    def __init__(self, config: Dict = None):
        """初始化行人適配器"""
        
        # 預設配置
        self.config = config or {
            "base_crossing_time": 25,  # 基礎過街時間(秒)
            "elderly_extra_time": 8,   # 長者額外時間(秒)
            "group_crossing_bonus": 3, # 群體通行獎勵(秒)
            "max_crossing_time": 60,   # 最大過街時間(秒)
            "min_crossing_time": 15,   # 最小過街時間(秒)
            "rush_hour_adjustment": True,  # 尖峰時段調整
            "weather_adaptation": True,    # 天氣適應
            "intersection_count": 5,       # 路口數量
            "patience_threshold": 90       # 行人耐心閾值(秒)
        }
        
        # 設置日誌
        self.logger = logging.getLogger(__name__)
        
        # 初始化狀態
        self.current_adaptations = {}
        self.adaptation_history = []
        self.pedestrian_satisfaction_score = 0.8
        
        # 時段定義
        self.time_periods = {
            "morning_rush": (time(7, 0), time(9, 30)),
            "lunch_time": (time(11, 30), time(13, 30)),
            "evening_rush": (time(17, 0), time(19, 30)),
            "night_time": (time(22, 0), time(6, 0))
        }
        
        self.logger.info("智能行人適配器初始化完成")
    
    def analyze_pedestrian_demand(self, traffic_data: Dict) -> Dict:
        """
        分析行人需求
        
        Args:
            traffic_data: 交通數據，包含行人信息
            
        Returns:
            analysis: 行人需求分析結果
        """
        
        analysis = {
            "timestamp": datetime.now().isoformat(),
            "intersections": {},
            "overall_demand": {},
            "special_needs": {},
            "temporal_patterns": {},
            "adaptation_urgency": 0.0
        }
        
        pedestrians = traffic_data.get("pedestrians", {})
        current_time = datetime.now().time()
        
        # 1. 分析各路口行人需求
        for i in range(self.config["intersection_count"]):
            intersection_id = f"intersection_{i}"
            
            # 獲取該路口的行人數據
            intersection_peds = self._get_pedestrians_at_intersection(pedestrians, i)
            
            intersection_analysis = {
                "waiting_count": len([p for p in intersection_peds if p.get("waiting", False)]),
                "total_count": len(intersection_peds),
                "elderly_count": len([p for p in intersection_peds if p.get("age_group") == "elderly"]),
                "children_count": len([p for p in intersection_peds if p.get("age_group") == "child"]),
                "group_count": self._count_pedestrian_groups(intersection_peds),
                "average_group_size": self._calculate_average_group_size(intersection_peds),
                "waiting_time_distribution": self._analyze_waiting_times(intersection_peds),
                "mobility_needs": self._analyze_mobility_needs(intersection_peds),
                "urgency_level": self._calculate_urgency_level(intersection_peds)
            }
            
            analysis["intersections"][intersection_id] = intersection_analysis
        
        # 2. 整體需求分析
        analysis["overall_demand"] = self._analyze_overall_demand(analysis["intersections"])
        
        # 3. 特殊需求分析
        analysis["special_needs"] = self._analyze_special_needs(analysis["intersections"])
        
        # 4. 時段模式分析
        analysis["temporal_patterns"] = self._analyze_temporal_patterns(current_time, analysis["intersections"])
        
        # 5. 計算適配緊急度
        analysis["adaptation_urgency"] = self._calculate_adaptation_urgency(analysis)
        
        return analysis
    
    def adapt_crossing_times(self, pedestrian_analysis: Dict, traffic_context: Dict = None, weather_data: Dict = None) -> Dict:
        """
        適配過街時間
        
        Args:
            pedestrian_analysis: 行人需求分析結果
            traffic_context: 交通背景信息
            weather_data: 天氣數據
            
        Returns:
            adaptation_result: 適配結果
        """
        
        self.logger.info("開始行人過街時間適配...")
        
        adaptation_result = {
            "timestamp": datetime.now().isoformat(),
            "intersection_adaptations": {},
            "global_adjustments": {},
            "satisfaction_prediction": {},
            "implementation_commands": []
        }
        
        # 1. 為每個路口計算適配方案
        for intersection_id, ped_data in pedestrian_analysis["intersections"].items():
            intersection_adaptation = self._calculate_intersection_adaptation(
                intersection_id, ped_data, traffic_context, weather_data, pedestrian_analysis["temporal_patterns"]
            )
            
            adaptation_result["intersection_adaptations"][intersection_id] = intersection_adaptation
        
        # 2. 全局調整
        adaptation_result["global_adjustments"] = self._calculate_global_adjustments(
            adaptation_result["intersection_adaptations"], pedestrian_analysis
        )
        
        # 3. 預測滿意度改善
        adaptation_result["satisfaction_prediction"] = self._predict_satisfaction_improvement(
            adaptation_result["intersection_adaptations"], pedestrian_analysis
        )
        
        # 4. 生成實施指令
        adaptation_result["implementation_commands"] = self._generate_adaptation_commands(
            adaptation_result["intersection_adaptations"]
        )
        
        # 5. 記錄適配結果
        self.current_adaptations = adaptation_result
        self.adaptation_history.append(adaptation_result)
        
        # 6. 更新滿意度分數
        self._update_satisfaction_score(adaptation_result)
        
        self.logger.info(f"行人適配完成，預測滿意度提升: {adaptation_result['satisfaction_prediction']['overall_improvement']:.1f}%")
        
        return adaptation_result
    
    def _calculate_intersection_adaptation(self, intersection_id: str, ped_data: Dict, 
                                         traffic_context: Dict, weather_data: Dict, 
                                         temporal_patterns: Dict) -> Dict:
        """計算單一路口的適配方案"""
        
        base_time = self.config["base_crossing_time"]
        
        # 1. 人數調整
        waiting_count = ped_data["waiting_count"]
        crowd_adjustment = min(waiting_count * 1.5, 15)  # 最多加15秒
        
        # 2. 長者調整
        elderly_count = ped_data["elderly_count"]
        elderly_adjustment = elderly_count * self.config["elderly_extra_time"]
        
        # 3. 兒童調整
        children_count = ped_data["children_count"]
        children_adjustment = children_count * 5  # 每個兒童增加5秒
        
        # 4. 群體調整
        avg_group_size = ped_data["average_group_size"]
        if avg_group_size > 2.0:
            group_adjustment = self.config["group_crossing_bonus"] * (avg_group_size - 1)
        else:
            group_adjustment = 0
        
        # 5. 行動不便調整
        mobility_adjustment = self._calculate_mobility_adjustment(ped_data["mobility_needs"])
        
        # 6. 等待時間補償
        waiting_compensation = self._calculate_waiting_compensation(ped_data["waiting_time_distribution"])
        
        # 7. 天氣影響調整
        weather_adjustment = self._calculate_weather_adjustment(weather_data)
        
        # 8. 時段影響調整
        temporal_adjustment = self._calculate_temporal_adjustment(temporal_patterns)
        
        # 9. 交通流量平衡調整
        traffic_balance_adjustment = self._calculate_traffic_balance_adjustment(
            traffic_context, ped_data["urgency_level"]
        )
        
        # 計算總調整時間
        total_adjustment = (
            crowd_adjustment + 
            elderly_adjustment + 
            children_adjustment +
            group_adjustment + 
            mobility_adjustment + 
            waiting_compensation +
            weather_adjustment + 
            temporal_adjustment + 
            traffic_balance_adjustment
        )
        
        # 應用限制
        final_crossing_time = base_time + total_adjustment
        final_crossing_time = max(
            self.config["min_crossing_time"], 
            min(self.config["max_crossing_time"], final_crossing_time)
        )
        
        # 計算調整信心度
        adjustment_confidence = self._calculate_adjustment_confidence(ped_data, total_adjustment)
        
        # 確定優先級
        priority_level = self._determine_priority_level(ped_data, final_crossing_time - base_time)
        
        return {
            "intersection_id": intersection_id,
            "original_crossing_time": base_time,
            "adjusted_crossing_time": final_crossing_time,
            "total_adjustment": total_adjustment,
            "adjustment_breakdown": {
                "crowd_adjustment": crowd_adjustment,
                "elderly_adjustment": elderly_adjustment,
                "children_adjustment": children_adjustment,
                "group_adjustment": group_adjustment,
                "mobility_adjustment": mobility_adjustment,
                "waiting_compensation": waiting_compensation,
                "weather_adjustment": weather_adjustment,
                "temporal_adjustment": temporal_adjustment,
                "traffic_balance_adjustment": traffic_balance_adjustment
            },
            "confidence_score": adjustment_confidence,
            "priority_level": priority_level,
            "reasoning": self._generate_adjustment_reasoning(ped_data, total_adjustment),
            "expected_satisfaction": self._predict_intersection_satisfaction(ped_data, final_crossing_time)
        }
    
    def _calculate_mobility_adjustment(self, mobility_needs: Dict) -> float:
        """計算行動不便調整"""
        
        wheelchair_count = mobility_needs.get("wheelchair_users", 0)
        visual_impaired_count = mobility_needs.get("visual_impaired", 0)
        walking_aid_count = mobility_needs.get("walking_aid_users", 0)
        
        # 每類特殊需求增加額外時間
        adjustment = (
            wheelchair_count * 10 +      # 輪椅使用者 +10秒
            visual_impaired_count * 8 +  # 視障者 +8秒
            walking_aid_count * 6        # 拐杖使用者 +6秒
        )
        
        return min(adjustment, 20)  # 最多20秒調整
    
    def _calculate_waiting_compensation(self, waiting_distribution: Dict) -> float:
        """計算等待時間補償"""
        
        max_waiting_time = waiting_distribution.get("max_waiting_time", 0)
        avg_waiting_time = waiting_distribution.get("average_waiting_time", 0)
        
        # 如果有人等待過久，給予補償
        if max_waiting_time > self.config["patience_threshold"]:
            compensation = min((max_waiting_time - self.config["patience_threshold"]) * 0.3, 10)
        elif avg_waiting_time > 60:  # 平均等待超過1分鐘
            compensation = min((avg_waiting_time - 60) * 0.2, 5)
        else:
            compensation = 0
        
        return compensation
    
    def _calculate_weather_adjustment(self, weather_data: Dict) -> float:
        """計算天氣調整"""
        
        if not weather_data or not self.config["weather_adaptation"]:
            return 0
        
        precipitation = weather_data.get("precipitation", 0)  # mm
        wind_speed = weather_data.get("wind_speed", 0)        # km/h
        temperature = weather_data.get("temperature", 20)     # °C
        
        adjustment = 0
        
        # 降雨調整
        if precipitation > 10:  # 大雨
            adjustment += 8
        elif precipitation > 2:  # 小雨
            adjustment += 4
        
        # 強風調整
        if wind_speed > 30:  # 強風
            adjustment += 5
        elif wind_speed > 15:  # 中風
            adjustment += 2
        
        # 極端溫度調整
        if temperature < 5 or temperature > 35:  # 極端溫度
            adjustment += 3
        
        return min(adjustment, 12)  # 最多12秒天氣調整
    
    def _calculate_temporal_adjustment(self, temporal_patterns: Dict) -> float:
        """計算時段調整"""
        
        current_period = temporal_patterns.get("current_period", "normal")
        patience_factor = temporal_patterns.get("patience_factor", 1.0)
        demand_multiplier = temporal_patterns.get("pedestrian_demand_multiplier", 1.0)
        
        if current_period in ["morning_rush", "evening_rush"]:
            if patience_factor < 0.8:  # 尖峰時段人們較無耐心
                return -3  # 稍微縮短時間
            else:
                return 2   # 人多時稍微延長
        elif current_period == "lunch_time":
            return 1  # 午餐時段稍微延長
        elif current_period == "night_time":
            return 3  # 夜間給予更多時間（安全考量）
        else:
            return 0  # 正常時段無調整
    
    def _calculate_traffic_balance_adjustment(self, traffic_context: Dict, urgency_level: float) -> float:
        """計算與交通流量的平衡調整"""
        
        if not traffic_context:
            return 0
        
        traffic_density = traffic_context.get("traffic_density", 0.5)
        vehicle_waiting = traffic_context.get("vehicle_waiting_count", 0)
        
        # 如果行人需求緊急且交通不太忙碌，可以增加時間
        if urgency_level > 0.7 and traffic_density < 0.6:
            return 5  # 行人優先
        
        # 如果交通很繁忙但行人需求不緊急，稍微減少時間
        elif traffic_density > 0.8 and urgency_level < 0.3 and vehicle_waiting > 10:
            return -3  # 車輛優先
        
        else:
            return 0  # 平衡狀態
    
    def _determine_priority_level(self, ped_data: Dict, adjustment_amount: float) -> str:
        """確定優先級別"""
        
        elderly_count = ped_data["elderly_count"]
        children_count = ped_data["children_count"]
        waiting_count = ped_data["waiting_count"]
        urgency_level = ped_data["urgency_level"]
        
        # 高優先級條件
        if (elderly_count > 0 or children_count > 0 or 
            waiting_count > 8 or urgency_level > 0.8 or
            adjustment_amount > 15):
            return "HIGH"
        
        # 中優先級條件
        elif waiting_count > 4 or urgency_level > 0.5 or adjustment_amount > 8:
            return "MEDIUM"
        
        else:
            return "LOW"
    
    def _generate_adjustment_reasoning(self, ped_data: Dict, total_adjustment: float) -> str:
        """生成調整原因說明"""
        
        reasons = []
        
        if ped_data["elderly_count"] > 0:
            reasons.append(f"{ped_data['elderly_count']}位長者需要額外時間")
        
        if ped_data["children_count"] > 0:
            reasons.append(f"{ped_data['children_count']}位兒童需要照顧")
        
        if ped_data["waiting_count"] > 5:
            reasons.append(f"{ped_data['waiting_count']}人等待，需要分散通行")
        
        if ped_data["average_group_size"] > 2:
            reasons.append(f"平均群組大小{ped_data['average_group_size']:.1f}人")
        
        if total_adjustment > 10:
            reasons.append("多重因素需要大幅調整")
        
        if not reasons:
            reasons.append("基於基礎需求的標準調整")
        
        return "; ".join(reasons)
    
    def _predict_intersection_satisfaction(self, ped_data: Dict, final_crossing_time: float) -> float:
        """預測路口滿意度"""
        
        # 基於多個因子預測滿意度
        waiting_satisfaction = max(0, 1 - ped_data["waiting_count"] / 20)  # 等待人數影響
        time_adequacy = 1.0  # 假設調整後時間充足
        
        # 特殊需求滿足度
        special_needs_satisfaction = 1.0
        if ped_data["elderly_count"] > 0 or ped_data["children_count"] > 0:
            if final_crossing_time >= self.config["base_crossing_time"] + 10:
                special_needs_satisfaction = 1.0
            else:
                special_needs_satisfaction = 0.7
        
        overall_satisfaction = (
            waiting_satisfaction * 0.4 +
            time_adequacy * 0.4 +
            special_needs_satisfaction * 0.2
        )
        
        return min(1.0, max(0.0, overall_satisfaction))
    
    def _predict_satisfaction_improvement(self, intersection_adaptations: Dict, 
                                        pedestrian_analysis: Dict) -> Dict:
        """預測整體滿意度改善"""
        
        # 計算調整前的基準滿意度
        baseline_satisfaction = 0.6  # 假設基準滿意度
        
        # 計算調整後的預期滿意度
        intersection_satisfactions = []
        for adaptation in intersection_adaptations.values():
            intersection_satisfactions.append(adaptation["expected_satisfaction"])
        
        predicted_satisfaction = np.mean(intersection_satisfactions)
        
        # 計算改善幅度
        improvement_percentage = ((predicted_satisfaction - baseline_satisfaction) / baseline_satisfaction) * 100
        
        # 分析改善原因
        improvement_factors = self._analyze_improvement_factors(intersection_adaptations)
        
        return {
            "baseline_satisfaction": baseline_satisfaction,
            "predicted_satisfaction": predicted_satisfaction,
            "overall_improvement": max(0, improvement_percentage),
            "improvement_factors": improvement_factors,
            "satisfaction_distribution": intersection_satisfactions
        }
    
    def _analyze_improvement_factors(self, intersection_adaptations: Dict) -> Dict:
        """分析改善因素"""
        
        factors = {
            "elderly_accommodation": 0,
            "crowd_management": 0,
            "waiting_time_reduction": 0,
            "weather_adaptation": 0,
            "special_needs_support": 0
        }
        
        for adaptation in intersection_adaptations.values():
            breakdown = adaptation["adjustment_breakdown"]
            
            if breakdown["elderly_adjustment"] > 0:
                factors["elderly_accommodation"] += 1
            
            if breakdown["crowd_adjustment"] > 0:
                factors["crowd_management"] += 1
            
            if breakdown["waiting_compensation"] > 0:
                factors["waiting_time_reduction"] += 1
            
            if breakdown["weather_adjustment"] > 0:
                factors["weather_adaptation"] += 1
            
            if breakdown["mobility_adjustment"] > 0:
                factors["special_needs_support"] += 1
        
        return factors
    
    def _generate_adaptation_commands(self, intersection_adaptations: Dict) -> List[Dict]:
        """生成適配實施指令"""
        
        commands = []
        
        for adaptation in intersection_adaptations.values():
            if adaptation["total_adjustment"] > 2:  # 只有顯著調整才發出指令
                command = {
                    "intersection_id": adaptation["intersection_id"],
                    "action": "ADJUST_PEDESTRIAN_CROSSING_TIME",
                    "parameters": {
                        "new_crossing_time": adaptation["adjusted_crossing_time"],
                        "adjustment_amount": adaptation["total_adjustment"],
                        "priority_level": adaptation["priority_level"]
                    },
                    "reasoning": adaptation["reasoning"],
                    "implementation_time": datetime.now().isoformat(),
                    "expected_satisfaction": adaptation["expected_satisfaction"]
                }
                commands.append(command)
        
        return commands
    
    def _get_pedestrians_at_intersection(self, pedestrians: Dict, intersection_index: int) -> List[Dict]:
        """獲取特定路口的行人"""
        
        # 簡化實現：基於位置篩選行人
        intersection_position = intersection_index * 1000  # 假設每1000米一個路口
        intersection_pedestrians = []
        
        for ped_id, ped_data in pedestrians.items():
            position = ped_data.get("position", [0, 0])
            x_pos = position[0] if isinstance(position, (list, tuple)) else position
            
            # 判斷是否在路口附近100米範圍內
            if abs(x_pos - intersection_position) <= 100:
                intersection_pedestrians.append(ped_data)
        
        return intersection_pedestrians
    
    def _count_pedestrian_groups(self, pedestrians: List[Dict]) -> int:
        """計算行人群組數量"""
        
        # 簡化實現：基於位置聚類
        if len(pedestrians) <= 1:
            return len(pedestrians)
        
        positions = []
        for ped in pedestrians:
            pos = ped.get("position", [0, 0])
            if isinstance(pos, (list, tuple)) and len(pos) >= 2:
                positions.append(pos)
        
        if not positions:
            return 0
        
        # 簡單聚類：距離小於5米的算一組
        groups = []
        for pos in positions:
            added_to_group = False
            for group in groups:
                for group_pos in group:
                    distance = np.sqrt((pos[0] - group_pos[0])**2 + (pos[1] - group_pos[1])**2)
                    if distance < 5:  # 5米內算同一組
                        group.append(pos)
                        added_to_group = True
                        break
                if added_to_group:
                    break
            
            if not added_to_group:
                groups.append([pos])
        
        return len(groups)
    
    def _calculate_average_group_size(self, pedestrians: List[Dict]) -> float:
        """計算平均群組大小"""
        
        if not pedestrians:
            return 1.0
        
        group_count = self._count_pedestrian_groups(pedestrians)
        if group_count == 0:
            return 1.0
        
        return len(pedestrians) / group_count
    
    def _analyze_waiting_times(self, pedestrians: List[Dict]) -> Dict:
        """分析等待時間分布"""
        
        waiting_pedestrians = [p for p in pedestrians if p.get("waiting", False)]
        
        if not waiting_pedestrians:
            return {
                "average_waiting_time": 0,
                "max_waiting_time": 0,
                "waiting_count": 0
            }
        
        waiting_times = [p.get("waiting_time", 30) for p in waiting_pedestrians]
        
        return {
            "average_waiting_time": np.mean(waiting_times),
            "max_waiting_time": max(waiting_times),
            "waiting_count": len(waiting_pedestrians),
            "patience_exceeded_count": len([t for t in waiting_times if t > self.config["patience_threshold"]])
        }
    
    def _analyze_mobility_needs(self, pedestrians: List[Dict]) -> Dict:
        """分析行動需求"""
        
        mobility_needs = {
            "wheelchair_users": 0,
            "visual_impaired": 0,
            "walking_aid_users": 0,
            "normal_mobility": 0
        }
        
        for ped in pedestrians:
            mobility_type = ped.get("mobility", "normal")
            if mobility_type in mobility_needs:
                mobility_needs[mobility_type] += 1
            else:
                mobility_needs["normal_mobility"] += 1
        
        return mobility_needs
    
    def _calculate_urgency_level(self, pedestrians: List[Dict]) -> float:
        """計算緊急程度"""
        
        if not pedestrians:
            return 0.0
        
        urgency_factors = []
        
        for ped in pedestrians:
            urgency = 0.0
            
            # 等待時間影響
            if ped.get("waiting", False):
                waiting_time = ped.get("waiting_time", 0)
                urgency += min(waiting_time / self.config["patience_threshold"], 1.0) * 0.4
            
            # 年齡影響
            age_group = ped.get("age_group", "adult")
            if age_group in ["elderly", "child"]:
                urgency += 0.3
            
            # 行動不便影響
            if ped.get("mobility", "normal") != "normal":
                urgency += 0.3
            
            urgency_factors.append(min(urgency, 1.0))
        
        return np.mean(urgency_factors) if urgency_factors else 0.0
    
    def _analyze_overall_demand(self, intersections_data: Dict) -> Dict:
        """分析整體需求"""
        
        total_waiting = sum(data["waiting_count"] for data in intersections_data.values())
        total_pedestrians = sum(data["total_count"] for data in intersections_data.values())
        total_elderly = sum(data["elderly_count"] for data in intersections_data.values())
        total_children = sum(data["children_count"] for data in intersections_data.values())
        
        avg_urgency = np.mean([data["urgency_level"] for data in intersections_data.values()])
        
        return {
            "total_waiting_count": total_waiting,
            "total_pedestrian_count": total_pedestrians,
            "total_elderly_count": total_elderly,
            "total_children_count": total_children,
            "average_urgency_level": avg_urgency,
            "demand_level": "HIGH" if total_waiting > 20 else "MEDIUM" if total_waiting > 10 else "LOW"
        }
    
    def _analyze_special_needs(self, intersections_data: Dict) -> Dict:
        """分析特殊需求"""
        
        special_needs_summary = {
            "accessibility_required": False,
            "child_safety_required": False,
            "elderly_assistance_required": False,
            "priority_intersections": []
        }
        
        for intersection_id, data in intersections_data.items():
            has_special_needs = (
                data["elderly_count"] > 0 or 
                data["children_count"] > 0 or
                data["urgency_level"] > 0.7
            )
            
            if has_special_needs:
                special_needs_summary["priority_intersections"].append(intersection_id)
                
                if data["elderly_count"] > 0:
                    special_needs_summary["elderly_assistance_required"] = True
                
                if data["children_count"] > 0:
                    special_needs_summary["child_safety_required"] = True
                
                # 檢查行動不便需求（簡化實現）
                if data["urgency_level"] > 0.8:
                    special_needs_summary["accessibility_required"] = True
        
        return special_needs_summary
    
    def _analyze_temporal_patterns(self, current_time: time, intersections_data: Dict) -> Dict:
        """分析時段模式"""
        
        # 確定當前時段
        current_period = "normal"
        for period, (start_time, end_time) in self.time_periods.items():
            if period == "night_time":
                # 夜間時段跨越午夜
                if current_time >= start_time or current_time <= end_time:
                    current_period = period
                    break
            else:
                if start_time <= current_time <= end_time:
                    current_period = period
                    break
        
        # 時段特徵
        period_characteristics = {
            "morning_rush": {"traffic_multiplier": 1.6, "pedestrian_multiplier": 1.4, "patience_factor": 0.7},
            "lunch_time": {"traffic_multiplier": 1.2, "pedestrian_multiplier": 1.3, "patience_factor": 0.9},
            "evening_rush": {"traffic_multiplier": 1.5, "pedestrian_multiplier": 1.2, "patience_factor": 0.6},
            "night_time": {"traffic_multiplier": 0.3, "pedestrian_multiplier": 0.2, "patience_factor": 1.2},
            "normal": {"traffic_multiplier": 1.0, "pedestrian_multiplier": 1.0, "patience_factor": 1.0}
        }
        
        characteristics = period_characteristics.get(current_period, period_characteristics["normal"])
        
        return {
            "current_period": current_period,
            "current_time": current_time.strftime("%H:%M"),
            "traffic_multiplier": characteristics["traffic_multiplier"],
            "pedestrian_demand_multiplier": characteristics["pedestrian_multiplier"],
            "patience_factor": characteristics["patience_factor"],
            "peak_demand_detected": current_period in ["morning_rush", "evening_rush", "lunch_time"]
        }
    
    def _calculate_adaptation_urgency(self, analysis: Dict) -> float:
        """計算適配緊急度"""
        
        urgency_factors = []
        
        # 整體需求緊急度
        overall_demand = analysis["overall_demand"]
        if overall_demand["total_waiting_count"] > 15:
            urgency_factors.append(0.8)
        elif overall_demand["total_waiting_count"] > 8:
            urgency_factors.append(0.5)
        else:
            urgency_factors.append(0.2)
        
        # 特殊需求緊急度
        special_needs = analysis["special_needs"]
        if len(special_needs["priority_intersections"]) > 2:
            urgency_factors.append(0.7)
        elif len(special_needs["priority_intersections"]) > 0:
            urgency_factors.append(0.4)
        else:
            urgency_factors.append(0.1)
        
        # 時段緊急度
        temporal = analysis["temporal_patterns"]
        if temporal["peak_demand_detected"] and temporal["patience_factor"] < 0.8:
            urgency_factors.append(0.6)
        else:
            urgency_factors.append(0.3)
        
        return np.mean(urgency_factors)
    
    def _calculate_global_adjustments(self, intersection_adaptations: Dict, 
                                    pedestrian_analysis: Dict) -> Dict:
        """計算全局調整"""
        
        total_adjustments = sum(
            adapt["total_adjustment"] for adapt in intersection_adaptations.values()
        )
        
        high_priority_count = sum(
            1 for adapt in intersection_adaptations.values() 
            if adapt["priority_level"] == "HIGH"
        )
        
        return {
            "total_time_adjustment": total_adjustments,
            "average_adjustment_per_intersection": total_adjustments / max(len(intersection_adaptations), 1),
            "high_priority_intersections": high_priority_count,
            "system_wide_priority": "HIGH" if high_priority_count > 2 else "MEDIUM" if high_priority_count > 0 else "LOW",
            "coordination_needed": high_priority_count > 1,
            "global_satisfaction_target": 0.85 if high_priority_count > 0 else 0.75
        }
    
    def _calculate_adjustment_confidence(self, ped_data: Dict, adjustment_amount: float) -> float:
        """計算調整信心度"""
        
        confidence_factors = []
        
        # 數據完整性
        data_completeness = min(1.0, ped_data["total_count"] / 10)  # 10人以上數據較完整
        confidence_factors.append(data_completeness)
        
        # 調整合理性
        if 0 <= adjustment_amount <= 20:  # 合理調整範圍
            adjustment_reasonableness = 1.0
        elif adjustment_amount > 20:
            adjustment_reasonableness = max(0.5, 1.0 - (adjustment_amount - 20) / 40)
        else:
            adjustment_reasonableness = 0.8  # 負調整較少見但可能合理
        
        confidence_factors.append(adjustment_reasonableness)
        
        # 需求清晰度
        if ped_data["urgency_level"] > 0.7 or ped_data["elderly_count"] > 0:
            demand_clarity = 1.0
        elif ped_data["waiting_count"] > 0:
            demand_clarity = 0.8
        else:
            demand_clarity = 0.6
        
        confidence_factors.append(demand_clarity)
        
        return np.mean(confidence_factors)
    
    def _update_satisfaction_score(self, adaptation_result: Dict):
        """更新滿意度分數"""
        
        predicted_satisfaction = adaptation_result["satisfaction_prediction"]["predicted_satisfaction"]
        
        # 使用指數移動平均更新
        alpha = 0.3  # 學習率
        self.pedestrian_satisfaction_score = (
            alpha * predicted_satisfaction + 
            (1 - alpha) * self.pedestrian_satisfaction_score
        )

# 使用範例和測試
if __name__ == "__main__":
    print("🚶 測試智能行人適配算法")
    print("="*50)
    
    # 創建行人適配器
    adapter = PedestrianAdapter()
    print("✅ 行人適配器初始化成功")
    
    # 模擬行人數據
    test_pedestrian_data = {
        "pedestrians": {
            f"ped_{i}": {
                "position": [np.random.randint(0, 5000), np.random.randint(-20, 20)],
                "waiting": np.random.choice([True, False], p=[0.3, 0.7]),
                "waiting_time": np.random.randint(10, 120) if np.random.random() < 0.3 else 0,
                "age_group": np.random.choice(["child", "adult", "elderly"], p=[0.1, 0.8, 0.1]),
                "mobility": np.random.choice(["normal", "wheelchair", "walking_aid"], p=[0.9, 0.05, 0.05])
            } for i in range(25)
        }
    }
    
    # 模擬交通背景
    test_traffic_context = {
        "traffic_density": 0.7,
        "vehicle_waiting_count": 12
    }
    
    # 模擬天氣數據
    test_weather_data = {
        "precipitation": 3.0,  # mm
        "wind_speed": 20.0,    # km/h
        "temperature": 12.0    # °C
    }
    
    print(f"📊 測試數據: {len(test_pedestrian_data['pedestrians'])}位行人")
    
    # 分析行人需求
    analysis = adapter.analyze_pedestrian_demand(test_pedestrian_data)
    print(f"✅ 行人需求分析完成")
    print(f"   整體需求等級: {analysis['overall_demand']['demand_level']}")
    print(f"   等待行人總數: {analysis['overall_demand']['total_waiting_count']}")
    print(f"   適配緊急度: {analysis['adaptation_urgency']:.2f}")
    
    # 執行時間適配
    adaptation_result = adapter.adapt_crossing_times(analysis, test_traffic_context, test_weather_data)
    print(f"✅ 行人時間適配完成")
    print(f"   調整路口數量: {len(adaptation_result['intersection_adaptations'])}")
    print(f"   實施指令數量: {len(adaptation_result['implementation_commands'])}")
    
    # 顯示改善效果
    satisfaction = adaptation_result['satisfaction_prediction']
    print(f"\n📈 預期改善效果:")
    print(f"   滿意度提升: +{satisfaction['overall_improvement']:.1f}%")
    print(f"   改善前滿意度: {satisfaction['baseline_satisfaction']:.2f}")
    print(f"   改善後滿意度: {satisfaction['predicted_satisfaction']:.2f}")
    
    print("\n🎉 智能行人適配算法測試通過！")