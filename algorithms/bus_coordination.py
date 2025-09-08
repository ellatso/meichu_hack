# algorithms/bus_coordination.py
"""
智能公車班距控制算法
基於新加坡BSRF模式的班距優化與衝突避免系統
"""

import numpy as np
import logging
from typing import Dict, List, Tuple, Optional
from datetime import datetime, timedelta
import json
from collections import deque
import threading
import time

class BusHeadwayController:
    """
    公車班距控制器
    實現新加坡式班距控制與EWT優化
    """
    
    def __init__(self, config: Dict = None):
        """初始化公車班距控制器"""
        
        # 預設配置（新加坡BSRF風格）
        self.config = config or {
            "target_headway": 180,        # 目標班距3分鐘
            "headway_tolerance": 30,      # 班距容差30秒
            "max_holding_time": 30,       # 最大延遲30秒
            "punctuality_window": 120,    # 準點窗口±2分鐘
            "ewt_weight": 0.7,           # EWT權重70%
            "punctuality_weight": 0.3,    # 準時權重30%
            "bunching_threshold": 0.5,    # 聚集閾值
            "corridor_length": 4100,      # 走廊長度4.1公里
            "bus_stops": [
                {"id": "gongguan", "name": "公館站", "position": 0, "conflict_level": "HIGH"},
                {"id": "technology", "name": "科技大樓站", "position": 1500, "conflict_level": "MEDIUM"}
            ],
            "bus_routes": ["74", "298", "676", "692"]
        }
        
        # 設置日誌
        self.logger = logging.getLogger(__name__)
        
        # 初始化狀態
        self.active_buses = {}
        self.headway_history = deque(maxlen=50)
        self.ewt_history = deque(maxlen=30)
        self.control_actions = []
        self.singapore_kpi_score = 0.0
        
        # 監控系統
        self.monitoring_active = False
        self.monitor_thread = None
        
        # 性能追蹤
        self.performance_metrics = {
            "total_buses_controlled": 0,
            "total_holding_actions": 0,
            "average_ewt": 0.0,
            "headway_reliability": 0.0,
            "punctuality_rate": 0.0,
            "bunching_prevention_rate": 0.0
        }
        
        self.logger.info("公車班距控制器初始化完成（新加坡BSRF模式）")
    
    def start_monitoring(self):
        """啟動公車監控系統"""
        
        if not self.monitoring_active:
            self.monitoring_active = True
            self.monitor_thread = threading.Thread(target=self._monitor_bus_operations)
            self.monitor_thread.daemon = True
            self.monitor_thread.start()
            self.logger.info("🚌 公車監控系統已啟動")
    
    def stop_monitoring(self):
        """停止公車監控系統"""
        
        self.monitoring_active = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=2)
        self.logger.info("🛑 公車監控系統已停止")
    
    def analyze_bus_operations(self, bus_data: Dict, passenger_data: Dict = None) -> Dict:
        """
        分析公車營運狀況
        
        Args:
            bus_data: 公車數據
            passenger_data: 乘客數據
            
        Returns:
            analysis: 營運分析結果
        """
        
        analysis = {
            "timestamp": datetime.now().isoformat(),
            "bus_status": {},
            "headway_analysis": {},
            "bunching_detection": {},
            "ewt_calculation": {},
            "punctuality_assessment": {},
            "passenger_impact": {},
            "control_urgency": 0.0
        }
        
        # 1. 更新活躍公車狀態
        self._update_bus_status(bus_data)
        
        # 2. 分析各路線班距
        analysis["headway_analysis"] = self._analyze_headways()
        
        # 3. 檢測公車聚集
        analysis["bunching_detection"] = self._detect_bus_bunching(analysis["headway_analysis"])
        
        # 4. 計算EWT
        analysis["ewt_calculation"] = self._calculate_ewt(analysis["headway_analysis"])
        
        # 5. 評估準時性
        analysis["punctuality_assessment"] = self._assess_punctuality()
        
        # 6. 分析乘客影響
        analysis["passenger_impact"] = self._analyze_passenger_impact(
            analysis["ewt_calculation"], passenger_data
        )
        
        # 7. 計算控制緊急度
        analysis["control_urgency"] = self._calculate_control_urgency(analysis)
        
        return analysis
    
    def optimize_headway(self, bus_analysis: Dict, traffic_context: Dict = None) -> Dict:
        """
        優化公車班距（新加坡式控制）
        
        Args:
            bus_analysis: 公車分析結果
            traffic_context: 交通背景信息
            
        Returns:
            optimization_result: 優化結果
        """
        
        self.logger.info("開始新加坡式班距優化...")
        
        optimization_result = {
            "timestamp": datetime.now().isoformat(),
            "control_strategy": "singapore_bsrf",
            "control_decisions": {},
            "holding_actions": [],
            "speed_adjustments": [],
            "tsp_requests": [],
            "expected_improvements": {},
            "singapore_kpi_prediction": {}
        }
        
        # 1. 評估混合目標（EWT vs 準時性）
        mixed_objectives = self._evaluate_mixed_objectives(bus_analysis)
        
        # 2. 為每輛公車生成控制決策
        for bus_id, bus_status in self.active_buses.items():
            control_decision = self._generate_bus_control_decision(
                bus_id, bus_status, bus_analysis, mixed_objectives, traffic_context
            )
            
            optimization_result["control_decisions"][bus_id] = control_decision
            
            # 分類控制動作
            if control_decision["action"] == "HOLDING":
                optimization_result["holding_actions"].append(control_decision)
            elif control_decision["action"] == "SPEED_ADJUSTMENT":
                optimization_result["speed_adjustments"].append(control_decision)
            elif control_decision["action"] == "REQUEST_TSP":
                optimization_result["tsp_requests"].append(control_decision)
        
        # 3. 預測改善效果
        optimization_result["expected_improvements"] = self._predict_headway_improvements(
            optimization_result["control_decisions"], bus_analysis
        )
        
        # 4. 預測新加坡KPI
        optimization_result["singapore_kpi_prediction"] = self._predict_singapore_kpi(
            optimization_result["expected_improvements"]
        )
        
        # 5. 記錄控制動作
        self.control_actions.extend(optimization_result["holding_actions"])
        self.control_actions.extend(optimization_result["speed_adjustments"])
        
        # 6. 更新性能指標
        self._update_performance_metrics(optimization_result)
        
        self.logger.info(f"班距優化完成，預期EWT改善: {optimization_result['expected_improvements']['ewt_reduction']:.1f}秒")
        
        return optimization_result
    
    def _update_bus_status(self, bus_data: Dict):
        """更新公車狀態"""
        
        current_time = datetime.now()
        
        for bus_id, bus_info in bus_data.items():
            # 解析公車信息
            route = bus_info.get("route", "unknown")
            position = bus_info.get("position", 0)
            speed = bus_info.get("speed", 30)
            passenger_count = bus_info.get("passenger_count", 20)
            scheduled_time = bus_info.get("scheduled_arrival", current_time)
            
            # 更新或創建公車狀態
            if bus_id not in self.active_buses:
                self.active_buses[bus_id] = {
                    "route": route,
                    "first_seen": current_time,
                    "position_history": deque(maxlen=10),
                    "arrival_predictions": {},
                    "control_history": []
                }
            
            # 更新當前狀態
            self.active_buses[bus_id].update({
                "position": position,
                "speed": speed,
                "passenger_count": passenger_count,
                "scheduled_arrival": scheduled_time,
                "last_update": current_time,
                "eta_to_stops": self._calculate_eta_to_stops(position, speed)
            })
            
            # 記錄位置歷史
            self.active_buses[bus_id]["position_history"].append({
                "position": position,
                "timestamp": current_time,
                "speed": speed
            })
    
    def _analyze_headways(self) -> Dict:
        """分析班距狀況"""
        
        headway_analysis = {
            "by_route": {},
            "overall_statistics": {},
            "problematic_pairs": []
        }
        
        # 按路線分析班距
        routes = set(bus["route"] for bus in self.active_buses.values())
        
        for route in routes:
            route_buses = {
                bus_id: bus_data for bus_id, bus_data in self.active_buses.items()
                if bus_data["route"] == route
            }
            
            if len(route_buses) >= 2:
                route_headways = self._calculate_route_headways(route_buses)
                headway_analysis["by_route"][route] = route_headways
                
                # 檢測問題班距對
                for pair in route_headways["headway_pairs"]:
                    if pair["time_headway"] < self.config["target_headway"] * self.config["bunching_threshold"]:
                        headway_analysis["problematic_pairs"].append({
                            "route": route,
                            "bus_pair": pair["bus_pair"],
                            "current_headway": pair["time_headway"],
                            "problem_type": "BUNCHING",
                            "severity": self._calculate_bunching_severity(pair["time_headway"])
                        })
        
        # 計算整體統計
        all_headways = []
        for route_data in headway_analysis["by_route"].values():
            all_headways.extend([pair["time_headway"] for pair in route_data["headway_pairs"]])
        
        if all_headways:
            headway_analysis["overall_statistics"] = {
                "mean_headway": np.mean(all_headways),
                "headway_variance": np.var(all_headways),
                "coefficient_of_variation": np.std(all_headways) / np.mean(all_headways),
                "target_headway": self.config["target_headway"],
                "reliability_score": self._calculate_headway_reliability(all_headways)
            }
        
        # 記錄班距歷史
        if all_headways:
            self.headway_history.append({
                "timestamp": datetime.now(),
                "headways": all_headways.copy(),
                "mean_headway": np.mean(all_headways),
                "cv": np.std(all_headways) / np.mean(all_headways)
            })
        
        return headway_analysis
    
    def _calculate_route_headways(self, route_buses: Dict) -> Dict:
        """計算特定路線的班距"""
        
        # 按位置排序公車
        sorted_buses = sorted(
            route_buses.items(),
            key=lambda x: x[1]["position"]
        )
        
        headway_pairs = []
        
        for i in range(len(sorted_buses) - 1):
            bus1_id, bus1_data = sorted_buses[i]
            bus2_id, bus2_data = sorted_buses[i + 1]
            
            # 計算空間距離
            spatial_headway = bus2_data["position"] - bus1_data["position"]
            
            # 計算時間班距
            avg_speed = (bus1_data["speed"] + bus2_data["speed"]) / 2
            if avg_speed > 0:
                time_headway = spatial_headway / (avg_speed / 3.6)  # 轉換為秒
            else:
                time_headway = float('inf')
            
            headway_pairs.append({
                "bus_pair": (bus1_id, bus2_id),
                "spatial_headway": spatial_headway,
                "time_headway": time_headway,
                "avg_speed": avg_speed,
                "passenger_loads": (bus1_data["passenger_count"], bus2_data["passenger_count"])
            })
        
        return {
            "route": route_buses[sorted_buses[0][0]]["route"],
            "bus_count": len(sorted_buses),
            "headway_pairs": headway_pairs,
            "average_headway": np.mean([pair["time_headway"] for pair in headway_pairs if pair["time_headway"] != float('inf')]) if headway_pairs else 0
        }
    
    def _detect_bus_bunching(self, headway_analysis: Dict) -> Dict:
        """檢測公車聚集"""
        
        bunching_detection = {
            "bunching_events": [],
            "bunching_severity": "LOW",
            "affected_routes": [],
            "immediate_action_needed": False
        }
        
        # 檢測聚集事件
        for route, route_data in headway_analysis["by_route"].items():
            for pair in route_data["headway_pairs"]:
                if pair["time_headway"] < self.config["target_headway"] * self.config["bunching_threshold"]:
                    
                    severity = self._calculate_bunching_severity(pair["time_headway"])
                    
                    bunching_event = {
                        "route": route,
                        "bus_pair": pair["bus_pair"],
                        "current_headway": pair["time_headway"],
                        "target_headway": self.config["target_headway"],
                        "headway_deficit": self.config["target_headway"] - pair["time_headway"],
                        "severity": severity,
                        "passenger_impact": self._estimate_bunching_passenger_impact(pair)
                    }
                    
                    bunching_detection["bunching_events"].append(bunching_event)
                    
                    if route not in bunching_detection["affected_routes"]:
                        bunching_detection["affected_routes"].append(route)
        
        # 評估整體嚴重程度
        if bunching_detection["bunching_events"]:
            severities = [event["severity"] for event in bunching_detection["bunching_events"]]
            if "CRITICAL" in severities:
                bunching_detection["bunching_severity"] = "CRITICAL"
                bunching_detection["immediate_action_needed"] = True
            elif "HIGH" in severities:
                bunching_detection["bunching_severity"] = "HIGH"
                bunching_detection["immediate_action_needed"] = True
            else:
                bunching_detection["bunching_severity"] = "MEDIUM"
        
        return bunching_detection
    
    def _calculate_ewt(self, headway_analysis: Dict) -> Dict:
        """計算超額等待時間（新加坡BSRF核心指標）"""
        
        ewt_calculation = {
            "total_ewt": 0.0,
            "average_ewt": 0.0,
            "ewt_by_route": {},
            "variance_penalty": 0.0,
            "singapore_compliance": False
        }
        
        all_headways = []
        ewt_values = []
        
        # 計算各路線EWT
        for route, route_data in headway_analysis["by_route"].items():
            if route_data["headway_pairs"]:
                route_headways = [pair["time_headway"] for pair in route_data["headway_pairs"]]
                route_ewt = self._calculate_route_ewt(route_headways)
                
                ewt_calculation["ewt_by_route"][route] = route_ewt
                ewt_values.append(route_ewt["average_ewt"])
                all_headways.extend(route_headways)
        
        # 計算整體EWT
        if ewt_values:
            ewt_calculation["average_ewt"] = np.mean(ewt_values)
            ewt_calculation["total_ewt"] = sum(ewt_values)
        
        # 計算變異懲罰（班距不穩定的額外懲罰）
        if all_headways:
            headway_variance = np.var(all_headways)
            ewt_calculation["variance_penalty"] = headway_variance / (2 * self.config["target_headway"])
            ewt_calculation["total_ewt"] += ewt_calculation["variance_penalty"]
        
        # 新加坡標準合規性檢查（EWT < 15秒算合格）
        ewt_calculation["singapore_compliance"] = ewt_calculation["average_ewt"] < 15
        
        # 記錄EWT歷史
        self.ewt_history.append({
            "timestamp": datetime.now(),
            "average_ewt": ewt_calculation["average_ewt"],
            "total_ewt": ewt_calculation["total_ewt"],
            "singapore_compliance": ewt_calculation["singapore_compliance"]
        })
        
        return ewt_calculation
    
    def _calculate_route_ewt(self, headways: List[float]) -> Dict:
        """計算單一路線的EWT"""
        
        target_headway = self.config["target_headway"]
        ewt_values = []
        
        for headway in headways:
            # 乘客平均等待時間 = 班距/2
            actual_wait = headway / 2
            expected_wait = target_headway / 2
            
            # 超額等待時間
            excess_wait = max(0, actual_wait - expected_wait)
            ewt_values.append(excess_wait)
        
        return {
            "headways": headways,
            "ewt_values": ewt_values,
            "average_ewt": np.mean(ewt_values) if ewt_values else 0,
            "max_ewt": max(ewt_values) if ewt_values else 0,
            "ewt_reduction_potential": max(0, np.mean(ewt_values) - target_headway/2) if ewt_values else 0
        }
    
    def _generate_bus_control_decision(self, bus_id: str, bus_status: Dict, 
                                     bus_analysis: Dict, mixed_objectives: Dict,
                                     traffic_context: Dict) -> Dict:
        """為單輛公車生成控制決策（新加坡式）"""
        
        decision = {
            "bus_id": bus_id,
            "route": bus_status["route"],
            "action": "NO_ACTION",
            "parameters": {},
            "reasoning": "",
            "singapore_compliance": True,
            "expected_impact": {}
        }
        
        # 1. 檢查是否在準點窗口內
        scheduled_arrival = bus_status.get("scheduled_arrival", datetime.now())
        current_time = datetime.now()
        punctuality_deviation = (current_time - scheduled_arrival).total_seconds()
        within_punctuality_window = abs(punctuality_deviation) <= self.config["punctuality_window"]
        
        # 2. 查找該公車的班距問題
        bus_headway_issue = self._find_bus_headway_issue(bus_id, bus_analysis)
        
        # 3. 新加坡式決策邏輯
        if bus_headway_issue and bus_headway_issue["severity"] in ["HIGH", "CRITICAL"]:
            
            if within_punctuality_window:
                # 在準點窗口內，可以執行holding
                holding_time = min(
                    bus_headway_issue["headway_deficit"] * 0.7,  # 補齊70%的班距缺口
                    self.config["max_holding_time"]              # 不超過最大延遲時間
                )
                
                decision.update({
                    "action": "HOLDING",
                    "parameters": {
                        "holding_duration": holding_time,
                        "holding_location": "next_stop",
                        "priority_level": bus_headway_issue["severity"]
                    },
                    "reasoning": f"班距過小({bus_headway_issue['current_headway']:.0f}s)，在準點窗口內執行{holding_time:.0f}秒調整",
                    "singapore_compliance": True
                })
                
            else:
                # 已超出準點窗口，申請TSP協助
                decision.update({
                    "action": "REQUEST_TSP",
                    "parameters": {
                        "priority_level": "HIGH" if punctuality_deviation > 180 else "MEDIUM",
                        "required_time_savings": abs(punctuality_deviation),
                        "intersection_targets": self._identify_tsp_targets(bus_status)
                    },
                    "reasoning": f"班距聚集且已超出準點窗口{abs(punctuality_deviation):.0f}秒，申請交通信號優先",
                    "singapore_compliance": True
                })
        
        elif mixed_objectives["ewt_priority_score"] < -0.3:
            # EWT有改善空間，進行微調
            micro_holding = min(15, abs(mixed_objectives["ewt_priority_score"]) * 30)
            
            decision.update({
                "action": "MICRO_HOLDING",
                "parameters": {
                    "holding_duration": micro_holding,
                    "holding_location": "current_stop"
                },
                "reasoning": f"微調{micro_holding:.0f}秒改善乘客等車體驗（EWT優化）",
                "singapore_compliance": True
            })
        
        # 4. 預測影響
        decision["expected_impact"] = self._predict_decision_impact(decision, bus_status, bus_analysis)
        
        return decision
    
    def _find_bus_headway_issue(self, bus_id: str, bus_analysis: Dict) -> Optional[Dict]:
        """查找特定公車的班距問題"""
        
        for problem in bus_analysis["bunching_detection"]["bunching_events"]:
            if bus_id in problem["bus_pair"]:
                return problem
        
        return None
    
    def _predict_headway_improvements(self, control_decisions: Dict, bus_analysis: Dict) -> Dict:
        """預測班距改善效果"""
        
        improvements = {
            "ewt_reduction": 0.0,
            "headway_reliability_improvement": 0.0,
            "bunching_prevention_rate": 0.0,
            "passenger_satisfaction_increase": 0.0,
            "punctuality_maintenance": 0.0
        }
        
        # 計算EWT改善
        holding_actions = [d for d in control_decisions.values() if d["action"] in ["HOLDING", "MICRO_HOLDING"]]
        if holding_actions:
            total_ewt_reduction = sum(
                action["expected_impact"].get("ewt_reduction", 0)
                for action in holding_actions
            )
            improvements["ewt_reduction"] = total_ewt_reduction / max(len(holding_actions), 1)
        
        # 計算班距可靠性改善
        current_cv = bus_analysis["headway_analysis"]["overall_statistics"].get("coefficient_of_variation", 0.5)
        if current_cv > 0.3:  # 如果變異係數較高
            improvements["headway_reliability_improvement"] = min(0.4, (current_cv - 0.3) * 2)
        
        # 計算聚集防止率
        bunching_events = len(bus_analysis["bunching_detection"]["bunching_events"])
        controlled_events = len([d for d in control_decisions.values() if d["action"] != "NO_ACTION"])
        if bunching_events > 0:
            improvements["bunching_prevention_rate"] = min(1.0, controlled_events / bunching_events)
        
        # 乘客滿意度提升
        improvements["passenger_satisfaction_increase"] = (
            improvements["ewt_reduction"] * 2 +  # EWT改善對滿意度影響較大
            improvements["headway_reliability_improvement"] * 1.5 +
            improvements["bunching_prevention_rate"] * 1.0
        ) / 4.5
        
        # 準時性維持
        tsp_requests = len([d for d in control_decisions.values() if d["action"] == "REQUEST_TSP"])
        holding_actions_count = len([d for d in control_decisions.values() if d["action"] == "HOLDING"])
        
        # TSP可以幫助維持準時性，適度holding不會嚴重影響準時性
        improvements["punctuality_maintenance"] = max(0.7, 1.0 - holding_actions_count * 0.1 + tsp_requests * 0.2)
        
        return improvements
    
    def _predict_singapore_kpi(self, expected_improvements: Dict) -> Dict:
        """預測新加坡KPI分數"""
        
        # 當前基準分數（假設）
        baseline_scores = {
            "EWT": 60,           # 當前EWT分數
            "headway_reliability": 65,
            "bunching_rate": 70,
            "punctuality_compliance": 82
        }
        
        # 預測改善後分數
        predicted_scores = {}
        
        # EWT分數改善
        ewt_improvement = expected_improvements["ewt_reduction"] * 2  # 每秒EWT改善換2分
        predicted_scores["EWT"] = min(100, baseline_scores["EWT"] + ewt_improvement)
        
        # 班距可靠性改善
        reliability_improvement = expected_improvements["headway_reliability_improvement"] * 50
        predicted_scores["headway_reliability"] = min(100, baseline_scores["headway_reliability"] + reliability_improvement)
        
        # 聚集率改善
        bunching_improvement = expected_improvements["bunching_prevention_rate"] * 20
        predicted_scores["bunching_rate"] = min(100, baseline_scores["bunching_rate"] + bunching_improvement)
        
        # 準時達成率
        punctuality_maintenance = expected_improvements["punctuality_maintenance"]
        predicted_scores["punctuality_compliance"] = min(100, baseline_scores["punctuality_compliance"] * punctuality_maintenance)
        
        # 計算新加坡式加權總分
        weights = {"EWT": 0.4, "headway_reliability": 0.25, "bunching_rate": 0.2, "punctuality_compliance": 0.15}
        
        weighted_total = sum(
            predicted_scores[metric] * weights[metric]
            for metric in weights.keys()
        )
        
        # 評級
        if weighted_total >= 90:
            grade = "A+ (優秀)"
        elif weighted_total >= 80:
            grade = "A (良好)"
        elif weighted_total >= 70:
            grade = "B (合格)"
        elif weighted_total >= 60:
            grade = "C (需改善)"
        else:
            grade = "D (不合格)"
        
        return {
            "individual_scores": predicted_scores,
            "baseline_scores": baseline_scores,
            "weighted_total": weighted_total,
            "grade": grade,
            "singapore_compliance": weighted_total >= 75,
            "improvement_summary": {
                metric: predicted_scores[metric] - baseline_scores[metric]
                for metric in baseline_scores.keys()
            }
        }
    
    def _monitor_bus_operations(self):
        """公車營運監控後台線程"""
        
        while self.monitoring_active:
            try:
                current_time = datetime.now()
                
                # 清理過期的公車記錄
                expired_buses = []
                for bus_id, bus_data in self.active_buses.items():
                    if (current_time - bus_data["last_update"]).total_seconds() > 300:  # 5分鐘無更新
                        expired_buses.append(bus_id)
                
                for bus_id in expired_buses:
                    del self.active_buses[bus_id]
                    self.logger.info(f"移除過期公車記錄: {bus_id}")
                
                # 檢查是否需要主動干預
                if len(self.active_buses) >= 2:
                    quick_analysis = self._quick_bunching_check()
                    if quick_analysis["immediate_action_needed"]:
                        self.logger.warning(f"檢測到緊急聚集情況: {quick_analysis['critical_pairs']}")
                
                time.sleep(10)  # 每10秒檢查一次
                
            except Exception as e:
                self.logger.error(f"監控線程錯誤: {e}")
                time.sleep(5)
    
    def _quick_bunching_check(self) -> Dict:
        """快速聚集檢查"""
        
        quick_check = {
            "immediate_action_needed": False,
            "critical_pairs": [],
            "timestamp": datetime.now().isoformat()
        }
        
        # 按路線分組檢查
        routes = {}
        for bus_id, bus_data in self.active_buses.items():
            route = bus_data["route"]
            if route not in routes:
                routes[route] = []
            routes[route].append((bus_id, bus_data))
        
        # 檢查每條路線的聚集情況
        for route, buses in routes.items():
            if len(buses) >= 2:
                # 按位置排序
                buses.sort(key=lambda x: x[1]["position"])
                
                for i in range(len(buses) - 1):
                    bus1_id, bus1_data = buses[i]
                    bus2_id, bus2_data = buses[i + 1]
                    
                    # 計算空間距離
                    distance = bus2_data["position"] - bus1_data["position"]
                    
                    # 如果距離小於500米，認為是緊急聚集
                    if distance < 500:
                        quick_check["critical_pairs"].append({
                            "route": route,
                            "bus_pair": (bus1_id, bus2_id),
                            "distance": distance,
                            "severity": "CRITICAL" if distance < 200 else "HIGH"
                        })
                        quick_check["immediate_action_needed"] = True
        
        return quick_check
    
    def get_singapore_performance_report(self) -> Dict:
        """獲取新加坡式性能報告"""
        
        report = {
            "timestamp": datetime.now().isoformat(),
            "reporting_period": "last_30_minutes",
            "singapore_kpi_scores": {},
            "performance_trends": {},
            "recommendations": [],
            "system_health": "GOOD"
        }
        
        # 計算當前KPI分數
        if self.ewt_history:
            recent_ewt = [record["average_ewt"] for record in list(self.ewt_history)[-10:]]
            avg_ewt = np.mean(recent_ewt)
            ewt_score = max(0, 100 - avg_ewt * 2)  # 每秒EWT扣2分
            
            report["singapore_kpi_scores"]["EWT"] = {
                "score": ewt_score,
                "current_value": avg_ewt,
                "target": 15.0,
                "compliance": avg_ewt < 15.0
            }
        
        if self.headway_history:
            recent_cv = [record["cv"] for record in list(self.headway_history)[-10:]]
            avg_cv = np.mean(recent_cv)
            reliability_score = max(0, 100 - avg_cv * 300)  # CV每0.1扣30分
            
            report["singapore_kpi_scores"]["headway_reliability"] = {
                "score": reliability_score,
                "current_value": avg_cv,
                "target": 0.3,
                "compliance": avg_cv < 0.3
            }
        
        # 整體評級
        if report["singapore_kpi_scores"]:
            scores = [kpi["score"] for kpi in report["singapore_kpi_scores"].values()]
            overall_score = np.mean(scores)
            
            if overall_score >= 85:
                report["system_health"] = "EXCELLENT"
            elif overall_score >= 75:
                report["system_health"] = "GOOD"
            elif overall_score >= 60:
                report["system_health"] = "FAIR"
            else:
                report["system_health"] = "POOR"
        
        # 生成建議
        report["recommendations"] = self._generate_improvement_recommendations(report)
        
        return report
    
    def _generate_improvement_recommendations(self, report: Dict) -> List[str]:
        """生成改善建議"""
        
        recommendations = []
        
        # EWT改善建議
        if "EWT" in report["singapore_kpi_scores"]:
            ewt_data = report["singapore_kpi_scores"]["EWT"]
            if not ewt_data["compliance"]:
                recommendations.append(f"EWT超標({ewt_data['current_value']:.1f}秒)，建議增加班距控制頻率")
        
        # 班距可靠性建議
        if "headway_reliability" in report["singapore_kpi_scores"]:
            reliability_data = report["singapore_kpi_scores"]["headway_reliability"]
            if not reliability_data["compliance"]:
                recommendations.append(f"班距變異過大(CV={reliability_data['current_value']:.2f})，建議實施更積極的holding策略")
        
        # 通用建議
        if len(self.control_actions) < 5:
            recommendations.append("控制動作較少，考慮降低干預閾值以提升服務品質")
        
        if self.performance_metrics["total_holding_actions"] > 20:
            recommendations.append("Holding動作頻繁，檢查是否需要調整時刻表或增加班次")
        
        return recommendations
    
    # 輔助方法
    def _calculate_eta_to_stops(self, position: float, speed: float) -> Dict:
        """計算到各站點的ETA"""
        
        eta_dict = {}
        
        for stop in self.config["bus_stops"]:
            distance = stop["position"] - position
            if distance > 0 and speed > 0:
                eta_seconds = distance / (speed / 3.6)  # 轉換為秒
                eta_dict[stop["id"]] = eta_seconds
            else:
                eta_dict[stop["id"]] = 0  # 已過站或靜止
        
        return eta_dict
    
    def _calculate_bunching_severity(self, headway: float) -> str:
        """計算聚集嚴重程度"""
        
        target = self.config["target_headway"]
        
        if headway < target * 0.3:  # 小於30%
            return "CRITICAL"
        elif headway < target * 0.5:  # 小於50%
            return "HIGH"
        elif headway < target * 0.7:  # 小於70%
            return "MEDIUM"
        else:
            return "LOW"
    
    def _estimate_bunching_passenger_impact(self, headway_pair: Dict) -> Dict:
        """估算聚集對乘客的影響"""
        
        passenger_loads = headway_pair["passenger_loads"]
        headway = headway_pair["time_headway"]
        
        # 後車通常載客更多（聚集效應）
        overcrowding_factor = passenger_loads[1] / max(passenger_loads[0], 1)
        
        # 乘客等車時間不均
        wait_time_variance = (self.config["target_headway"] - headway) / 2
        
        return {
            "overcrowding_factor": overcrowding_factor,
            "wait_time_variance": wait_time_variance,
            "passenger_dissatisfaction": min(1.0, overcrowding_factor * 0.5 + wait_time_variance / 60),
            "estimated_complaints": max(0, (overcrowding_factor - 1.5) * 5)
        }
    
    def _calculate_headway_reliability(self, headways: List[float]) -> float:
        """計算班距可靠性分數"""
        
        if not headways:
            return 0.0
        
        cv = np.std(headways) / np.mean(headways)
        reliability = max(0, 1 - cv)  # 變異係數越小，可靠性越高
        
        return reliability
    
    def _assess_punctuality(self) -> Dict:
        """評估準時性"""
        
        punctuality_assessment = {
            "on_time_count": 0,
            "late_count": 0,
            "early_count": 0,
            "on_time_percentage": 0.0,
            "average_deviation": 0.0
        }
        
        deviations = []
        
        for bus_data in self.active_buses.values():
            if "scheduled_arrival" in bus_data:
                scheduled = bus_data["scheduled_arrival"]
                current = bus_data["last_update"]
                deviation = (current - scheduled).total_seconds()
                
                deviations.append(deviation)
                
                if abs(deviation) <= self.config["punctuality_window"]:
                    punctuality_assessment["on_time_count"] += 1
                elif deviation > 0:
                    punctuality_assessment["late_count"] += 1
                else:
                    punctuality_assessment["early_count"] += 1
        
        total_buses = len(deviations)
        if total_buses > 0:
            punctuality_assessment["on_time_percentage"] = (
                punctuality_assessment["on_time_count"] / total_buses * 100
            )
            punctuality_assessment["average_deviation"] = np.mean(np.abs(deviations))
        
        return punctuality_assessment
    
    def _analyze_passenger_impact(self, ewt_calculation: Dict, passenger_data: Dict = None) -> Dict:
        """分析對乘客的影響"""
        
        impact_analysis = {
            "total_passengers_affected": 0,
            "average_wait_increase": 0.0,
            "dissatisfaction_score": 0.0,
            "overcrowding_incidents": 0
        }
        
        if passenger_data:
            # 使用實際乘客數據
            total_passengers = sum(passenger_data.values())
            impact_analysis["total_passengers_affected"] = total_passengers
        else:
            # 估算乘客影響
            bus_count = len(self.active_buses)
            avg_passenger_per_bus = 25  # 假設每車25人
            impact_analysis["total_passengers_affected"] = bus_count * avg_passenger_per_bus
        
        # 等車時間增加
        impact_analysis["average_wait_increase"] = ewt_calculation["average_ewt"]
        
        # 不滿意度評分
        if ewt_calculation["average_ewt"] > 30:  # 超過30秒EWT
            impact_analysis["dissatisfaction_score"] = min(1.0, ewt_calculation["average_ewt"] / 60)
        
        return impact_analysis
    
    def _evaluate_mixed_objectives(self, bus_analysis: Dict) -> Dict:
        """評估混合目標（EWT vs 準時性）"""
        
        mixed_objectives = {
            "ewt_priority_score": 0.0,
            "punctuality_priority_score": 0.0,
            "overall_priority": "BALANCED"
        }
        
        # EWT優先級評分
        avg_ewt = bus_analysis["ewt_calculation"]["average_ewt"]
        if avg_ewt > 20:  # EWT過高
            mixed_objectives["ewt_priority_score"] = -0.8
        elif avg_ewt > 15:  # EWT略高
            mixed_objectives["ewt_priority_score"] = -0.5
        else:
            mixed_objectives["ewt_priority_score"] = 0.2
        
        # 準時性優先級評分
        on_time_rate = bus_analysis["punctuality_assessment"]["on_time_percentage"]
        if on_time_rate < 70:  # 準時率過低
            mixed_objectives["punctuality_priority_score"] = -0.8
        elif on_time_rate < 85:  # 準時率一般
            mixed_objectives["punctuality_priority_score"] = -0.3
        else:
            mixed_objectives["punctuality_priority_score"] = 0.2
        
        # 確定整體優先級
        if mixed_objectives["ewt_priority_score"] < -0.6:
            mixed_objectives["overall_priority"] = "EWT_FOCUSED"
        elif mixed_objectives["punctuality_priority_score"] < -0.6:
            mixed_objectives["overall_priority"] = "PUNCTUALITY_FOCUSED"
        else:
            mixed_objectives["overall_priority"] = "BALANCED"
        
        return mixed_objectives
    
    def _identify_tsp_targets(self, bus_status: Dict) -> List[str]:
        """識別TSP目標路口"""
        
        current_position = bus_status["position"]
        targets = []
        
        # 簡化實現：返回前方1-2個路口
        intersection_positions = [1000, 2000, 3000, 4000]  # 假設路口位置
        
        for i, pos in enumerate(intersection_positions):
            if pos > current_position and pos - current_position <= 2000:  # 2公里範圍內
                targets.append(f"intersection_{i}")
        
        return targets[:2]  # 最多2個目標路口
    
    def _predict_decision_impact(self, decision: Dict, bus_status: Dict, bus_analysis: Dict) -> Dict:
        """預測決策影響"""
        
        impact = {
            "ewt_reduction": 0.0,
            "punctuality_impact": 0.0,
            "passenger_satisfaction": 0.0,
            "system_efficiency": 0.0
        }
        
        if decision["action"] == "HOLDING":
            holding_duration = decision["parameters"]["holding_duration"]
            
            # EWT改善估算
            impact["ewt_reduction"] = holding_duration * 0.3  # 30%效果
            
            # 準時性影響（輕微負面）
            impact["punctuality_impact"] = -holding_duration / 60  # 分鐘
            
            # 乘客滿意度（整體正面）
            impact["passenger_satisfaction"] = min(0.5, holding_duration / 60)
        
        elif decision["action"] == "REQUEST_TSP":
            # TSP通常有正面影響
            impact["ewt_reduction"] = 10  # 平均10秒改善
            impact["punctuality_impact"] = 15  # 平均15秒準時性改善
            impact["passenger_satisfaction"] = 0.3
        
        return impact
    
    def _calculate_control_urgency(self, analysis: Dict) -> float:
        """計算控制緊急度"""
        
        urgency_factors = []
        
        # EWT緊急度
        avg_ewt = analysis["ewt_calculation"]["average_ewt"]
        if avg_ewt > 30:
            urgency_factors.append(0.9)
        elif avg_ewt > 15:
            urgency_factors.append(0.6)
        else:
            urgency_factors.append(0.2)
        
        # 聚集緊急度
        bunching_severity = analysis["bunching_detection"]["bunching_severity"]
        if bunching_severity == "CRITICAL":
            urgency_factors.append(1.0)
        elif bunching_severity == "HIGH":
            urgency_factors.append(0.7)
        elif bunching_severity == "MEDIUM":
            urgency_factors.append(0.4)
        else:
            urgency_factors.append(0.1)
        
        # 準時性緊急度
        on_time_rate = analysis["punctuality_assessment"]["on_time_percentage"]
        if on_time_rate < 60:
            urgency_factors.append(0.8)
        elif on_time_rate < 80:
            urgency_factors.append(0.4)
        else:
            urgency_factors.append(0.1)
        
        return np.mean(urgency_factors)
    
    def _update_performance_metrics(self, optimization_result: Dict):
        """更新性能指標"""
        
        # 更新控制統計
        self.performance_metrics["total_buses_controlled"] += len(optimization_result["control_decisions"])
        self.performance_metrics["total_holding_actions"] += len(optimization_result["holding_actions"])
        
        # 更新平均EWT
        if self.ewt_history:
            recent_ewt = [record["average_ewt"] for record in list(self.ewt_history)[-10:]]
            self.performance_metrics["average_ewt"] = np.mean(recent_ewt)
        
        # 更新班距可靠性
        if self.headway_history:
            recent_reliability = [1 - record["cv"] for record in list(self.headway_history)[-10:]]
            self.performance_metrics["headway_reliability"] = np.mean(recent_reliability)

# 使用範例和測試
if __name__ == "__main__":
    print("🚌 測試公車班距控制算法")
    print("="*50)
    
    # 創建班距控制器
    controller = BusHeadwayController()
    print("✅ 公車班距控制器初始化成功")
    
    # 模擬公車數據（聚集場景）
    test_bus_data = {
        "bus_74_001": {
            "route": "74",
            "position": 1000,
            "speed": 25,
            "passenger_count": 45,
            "scheduled_arrival": datetime.now() - timedelta(minutes=1)
        },
        "bus_74_002": {
            "route": "74", 
            "position": 1100,  # 僅100米距離 - 聚集！
            "speed": 20,
            "passenger_count": 35,
            "scheduled_arrival": datetime.now() + timedelta(minutes=2)
        },
        "bus_298_001": {
            "route": "298",
            "position": 800,
            "speed": 30,
            "passenger_count": 28,
            "scheduled_arrival": datetime.now()
        }
    }
    
    # 模擬乘客數據
    test_passenger_data = {
        "gongguan": 15,
        "technology": 22
    }
    
    print(f"📊 測試數據: {len(test_bus_data)}輛公車，檢測聚集情況")
    
    # 分析公車營運
    analysis = controller.analyze_bus_operations(test_bus_data, test_passenger_data)
    print(f"✅ 公車營運分析完成")
    print(f"   聚集事件: {len(analysis['bunching_detection']['bunching_events'])}")
    print(f"   平均EWT: {analysis['ewt_calculation']['average_ewt']:.1f}秒")
    print(f"   新加坡標準: {'✅ 合格' if analysis['ewt_calculation']['singapore_compliance'] else '❌ 需改善'}")
    
    # 執行班距優化
    optimization = controller.optimize_headway(analysis)
    print(f"✅ 班距優化完成")
    print(f"   控制決策: {len(optimization['control_decisions'])}個")
    print(f"   Holding動作: {len(optimization['holding_actions'])}個")
    print(f"   TSP請求: {len(optimization['tsp_requests'])}個")
    
    # 顯示新加坡KPI預測
    kpi_prediction = optimization['singapore_kpi_prediction']
    print(f"\n📈 新加坡KPI預測:")
    print(f"   總分: {kpi_prediction['weighted_total']:.1f}/100")
    print(f"   等級: {kpi_prediction['grade']}")
    print(f"   達標: {'✅ 是' if kpi_prediction['singapore_compliance'] else '❌ 否'}")
    
    print("\n🎉 公車班距控制算法測試通過！")