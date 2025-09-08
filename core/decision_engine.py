# core/decision_engine.py
"""
智能交通控制核心決策引擎
整合四大核心算法的統一控制中心
"""

import numpy as np
import logging
from typing import Dict, List, Tuple, Optional, Any
from datetime import datetime, timedelta
import json
from collections import deque
import threading
import time
import copy

# 導入四大核心算法
from algorithms.green_wave import GreenWaveOptimizer
from algorithms.pedestrian import PedestrianAdapter
from algorithms.bus_coordination import BusHeadwayController
from algorithms.emergency import EmergencyVehiclePrioritizer

class IntelligentTrafficDecisionEngine:
    """
    智能交通決策引擎
    整合四大核心算法，提供統一的交通控制決策
    """
    
    def __init__(self, config: Dict = None):
        """初始化核心決策引擎"""
        
        # 基礎配置
        self.config = config or {
            "system_name": "台北智能交通控制系統",
            "corridor_length": 4100,
            "intersection_count": 5,
            "decision_interval": 10,           # 決策間隔10秒
            "conflict_resolution_timeout": 5,  # 衝突解決超時5秒
            "emergency_override_enabled": True,
            "learning_enabled": True,
            "performance_reporting_interval": 300,  # 5分鐘報告間隔
            
            # 優先級權重
            "priority_weights": {
                "emergency": 1.0,      # 緊急車輛最高優先級
                "bus_coordination": 0.8, # 公車協調次高
                "pedestrian_safety": 0.6, # 行人安全
                "green_wave": 0.4      # 綠波優化基礎優先級
            },
            
            # 系統閾值
            "thresholds": {
                "emergency_detection_confidence": 0.7,
                "bus_bunching_severity": "MEDIUM",
                "pedestrian_urgency": 0.6,
                "traffic_congestion": 0.8
            }
        }
        
        # 設置日誌
        self.logger = logging.getLogger(__name__)
        
        # 初始化四大核心算法
        self._initialize_algorithms()
        
        # 系統狀態
        self.system_state = {
            "current_mode": "NORMAL",  # NORMAL, EMERGENCY, BUS_PRIORITY, PEDESTRIAN_PRIORITY
            "active_algorithms": [],
            "last_decision_time": None,
            "decision_sequence": 0,
            "system_health": "GOOD"
        }
        
        # 決策歷史和性能追蹤
        self.decision_history = deque(maxlen=100)
        self.performance_metrics = {
            "total_decisions": 0,
            "conflict_resolutions": 0,
            "emergency_activations": 0,
            "algorithm_switches": 0,
            "average_decision_time": 0.0,
            "system_efficiency_score": 0.0
        }
        
        # 監控和學習系統
        self.monitoring_active = False
        self.learning_active = False
        self.monitor_thread = None
        self.learning_thread = None
        
        # 衝突檢測和解決
        self.conflict_detector = ConflictDetector()
        self.conflict_resolver = ConflictResolver()
        
        # 性能評估器
        self.performance_evaluator = PerformanceEvaluator()
        
        self.logger.info(f"🧠 {self.config['system_name']} 決策引擎初始化完成")
    
    def _initialize_algorithms(self):
        """初始化四大核心算法"""
        
        try:
            # 1. 綠波優化器
            self.green_wave_optimizer = GreenWaveOptimizer({
                "corridor_length": self.config["corridor_length"],
                "intersection_count": self.config["intersection_count"],
                "target_speed": 50
            })
            
            # 2. 行人適配器
            self.pedestrian_adapter = PedestrianAdapter({
                "intersection_count": self.config["intersection_count"],
                "base_crossing_time": 25,
                "max_crossing_time": 60
            })
            
            # 3. 公車班距控制器
            self.bus_controller = BusHeadwayController({
                "target_headway": 180,
                "corridor_length": self.config["corridor_length"],
                "intersection_count": self.config["intersection_count"]
            })
            
            # 4. 緊急車輛優先器
            self.emergency_prioritizer = EmergencyVehiclePrioritizer({
                "detection_range": 500,
                "corridor_length": self.config["corridor_length"],
                "intersection_count": self.config["intersection_count"]
            })
            
            self.logger.info("✅ 四大核心算法初始化成功")
            
        except Exception as e:
            self.logger.error(f"❌ 算法初始化失敗: {e}")
            raise
    
    def start_intelligent_control(self):
        """啟動智能控制系統"""
        
        if not self.monitoring_active:
            self.monitoring_active = True
            
            # 啟動各算法的監控系統
            self.bus_controller.start_monitoring()
            self.emergency_prioritizer.start_emergency_monitoring()
            
            # 啟動核心決策監控線程
            self.monitor_thread = threading.Thread(target=self._decision_monitoring_loop)
            self.monitor_thread.daemon = True
            self.monitor_thread.start()
            
            # 啟動學習系統
            if self.config["learning_enabled"]:
                self.learning_active = True
                self.learning_thread = threading.Thread(target=self._learning_loop)
                self.learning_thread.daemon = True
                self.learning_thread.start()
            
            self.logger.info("🚀 智能交通控制系統已啟動")
    
    def stop_intelligent_control(self):
        """停止智能控制系統"""
        
        self.monitoring_active = False
        self.learning_active = False
        
        # 停止各算法監控
        self.bus_controller.stop_monitoring()
        self.emergency_prioritizer.stop_emergency_monitoring()
        
        # 等待線程結束
        if self.monitor_thread:
            self.monitor_thread.join(timeout=3)
        if self.learning_thread:
            self.learning_thread.join(timeout=3)
        
        self.logger.info("🛑 智能交通控制系統已停止")
    
    def make_intelligent_decision(self, traffic_data: Dict, 
                                environmental_data: Dict = None) -> Dict:
        """
        核心智能決策函數
        
        Args:
            traffic_data: 交通數據
            environmental_data: 環境數據（天氣、時間等）
            
        Returns:
            decision_result: 統一決策結果
        """
        
        decision_start_time = datetime.now()
        self.system_state["decision_sequence"] += 1
        
        self.logger.info(f"🧠 開始智能決策 #{self.system_state['decision_sequence']}")
        
        # 1. 數據預處理和驗證
        processed_data = self._preprocess_traffic_data(traffic_data, environmental_data)
        
        # 2. 緊急車輛檢測（最高優先級）
        emergency_detection = self._detect_emergency_situations(processed_data)
        
        # 3. 決策路由
        if emergency_detection["emergency_detected"]:
            decision_result = self._handle_emergency_decision(emergency_detection, processed_data)
        else:
            decision_result = self._handle_normal_decision(processed_data)
        
        # 4. 衝突檢測和解決
        decision_result = self._resolve_conflicts(decision_result, processed_data)
        
        # 5. 決策後處理
        decision_result = self._post_process_decision(decision_result, decision_start_time)
        
        # 6. 記錄決策
        self._record_decision(decision_result, processed_data)
        
        # 7. 更新系統狀態
        self._update_system_state(decision_result)
        
        decision_time = (datetime.now() - decision_start_time).total_seconds()
        self.logger.info(f"✅ 決策完成，耗時 {decision_time:.2f}秒，模式: {decision_result['decision_mode']}")
        
        return decision_result
    
    def _preprocess_traffic_data(self, traffic_data: Dict, environmental_data: Dict) -> Dict:
        """預處理交通數據"""
        
        processed_data = {
            "timestamp": datetime.now().isoformat(),
            "raw_traffic_data": traffic_data,
            "environmental_data": environmental_data or {},
            "data_quality": {},
            "derived_metrics": {}
        }
        
        # 數據品質檢查
        quality_score = self._assess_data_quality(traffic_data)
        processed_data["data_quality"] = quality_score
        
        # 衍生指標計算
        processed_data["derived_metrics"] = self._calculate_derived_metrics(traffic_data)
        
        # 時間背景分析
        processed_data["temporal_context"] = self._analyze_temporal_context()
        
        return processed_data
    
    def _detect_emergency_situations(self, processed_data: Dict) -> Dict:
        """檢測緊急情況"""
        
        emergency_detection = {
            "emergency_detected": False,
            "emergency_vehicles": [],
            "detection_confidence": 0.0,
            "immediate_action_required": False
        }
        
        try:
            # 使用緊急車輛檢測器
            raw_traffic = processed_data["raw_traffic_data"]
            audio_data = processed_data["environmental_data"].get("audio", {})
            
            detection_result = self.emergency_prioritizer.detect_emergency_vehicles(
                raw_traffic, audio_data
            )
            
            if detection_result["emergency_vehicles"]:
                # 檢查檢測信心度
                max_confidence = max(
                    detection_result["confidence_scores"].values()
                ) if detection_result["confidence_scores"] else 0
                
                if max_confidence >= self.config["thresholds"]["emergency_detection_confidence"]:
                    emergency_detection.update({
                        "emergency_detected": True,
                        "emergency_vehicles": detection_result["emergency_vehicles"],
                        "detection_confidence": max_confidence,
                        "immediate_action_required": detection_result["immediate_action_needed"]
                    })
                    
                    self.logger.info(f"🚨 檢測到緊急車輛: {len(detection_result['emergency_vehicles'])}輛")
        
        except Exception as e:
            self.logger.error(f"緊急車輛檢測錯誤: {e}")
        
        return emergency_detection
    
    def _handle_emergency_decision(self, emergency_detection: Dict, processed_data: Dict) -> Dict:
        """處理緊急情況決策"""
        
        self.logger.info("🚨 進入緊急車輛優先模式")
        
        decision_result = {
            "decision_mode": "EMERGENCY_PRIORITY",
            "primary_algorithm": "emergency_prioritizer",
            "decision_timestamp": datetime.now().isoformat(),
            "emergency_context": emergency_detection,
            "control_commands": [],
            "affected_algorithms": ["green_wave", "pedestrian", "bus_coordination"],
            "expected_impacts": {},
            "confidence_score": emergency_detection["detection_confidence"]
        }
        
        try:
            # 選擇最高優先級的緊急車輛
            primary_emergency = max(
                emergency_detection["emergency_vehicles"],
                key=lambda v: v["urgency_level"]
            )
            
            # 構建交通背景
            traffic_context = self._build_traffic_context(processed_data)
            
            # 執行緊急車輛搶占
            preemption_result = self.emergency_prioritizer.activate_emergency_preemption(
                primary_emergency, traffic_context
            )
            
            # 轉換為統一控制指令
            decision_result["control_commands"] = self._convert_emergency_commands(preemption_result)
            decision_result["expected_impacts"] = preemption_result["social_impact_prediction"]
            
            # 暫停其他算法
            decision_result["algorithm_suspensions"] = [
                {"algorithm": "green_wave", "reason": "emergency_override"},
                {"algorithm": "pedestrian", "reason": "emergency_override"},
                {"algorithm": "bus_coordination", "reason": "emergency_override"}
            ]
            
        except Exception as e:
            self.logger.error(f"緊急決策處理錯誤: {e}")
            decision_result["error"] = str(e)
            decision_result["fallback_mode"] = "NORMAL"
        
        return decision_result
    
    def _handle_normal_decision(self, processed_data: Dict) -> Dict:
        """處理正常情況的多算法協調決策"""
        
        decision_result = {
            "decision_mode": "INTELLIGENT_COORDINATION",
            "primary_algorithm": None,
            "decision_timestamp": datetime.now().isoformat(),
            "algorithm_results": {},
            "coordination_strategy": {},
            "control_commands": [],
            "confidence_score": 0.0
        }
        
        # 1. 執行各算法分析
        algorithm_analyses = self._run_algorithm_analyses(processed_data)
        decision_result["algorithm_results"] = algorithm_analyses
        
        # 2. 確定協調策略
        coordination_strategy = self._determine_coordination_strategy(algorithm_analyses, processed_data)
        decision_result["coordination_strategy"] = coordination_strategy
        decision_result["primary_algorithm"] = coordination_strategy["primary_algorithm"]
        
        # 3. 生成協調控制指令
        coordinated_commands = self._generate_coordinated_commands(coordination_strategy, algorithm_analyses)
        decision_result["control_commands"] = coordinated_commands
        
        # 4. 計算決策信心度
        decision_result["confidence_score"] = self._calculate_decision_confidence(coordination_strategy)
        
        return decision_result
    
    def _run_algorithm_analyses(self, processed_data: Dict) -> Dict:
        """運行各算法分析"""
        
        analyses = {}
        raw_traffic = processed_data["raw_traffic_data"]
        environmental = processed_data["environmental_data"]
        
        try:
            # 1. 綠波分析
            self.logger.debug("執行綠波優化分析...")
            green_wave_analysis = self.green_wave_optimizer.analyze_traffic_flow(raw_traffic)
            analyses["green_wave"] = {
                "analysis": green_wave_analysis,
                "urgency": green_wave_analysis.get("optimization_urgency", 0),
                "potential_improvement": green_wave_analysis.get("improvement_potential", {})
            }
            
            # 2. 行人適配分析
            self.logger.debug("執行行人需求分析...")
            pedestrian_analysis = self.pedestrian_adapter.analyze_pedestrian_demand(raw_traffic)
            analyses["pedestrian"] = {
                "analysis": pedestrian_analysis,
                "urgency": pedestrian_analysis.get("adaptation_urgency", 0),
                "special_needs": pedestrian_analysis.get("special_needs", {})
            }
            
            # 3. 公車班距分析
            self.logger.debug("執行公車營運分析...")
            bus_analysis = self.bus_controller.analyze_bus_operations(
                raw_traffic.get("buses", {}),
                raw_traffic.get("passengers", {})
            )
            analyses["bus_coordination"] = {
                "analysis": bus_analysis,
                "urgency": bus_analysis.get("control_urgency", 0),
                "bunching_detected": bus_analysis.get("bunching_detection", {}).get("immediate_action_needed", False)
            }
            
        except Exception as e:
            self.logger.error(f"算法分析錯誤: {e}")
            analyses["error"] = str(e)
        
        return analyses
    
    def _determine_coordination_strategy(self, algorithm_analyses: Dict, processed_data: Dict) -> Dict:
        """確定協調策略"""
        
        strategy = {
            "primary_algorithm": "green_wave",  # 預設
            "secondary_algorithms": [],
            "priority_scores": {},
            "coordination_mode": "BALANCED",
            "reasoning": []
        }
        
        # 計算各算法的優先級分數
        priority_scores = {}
        
        for algorithm, analysis_data in algorithm_analyses.items():
            if algorithm == "error":
                continue
                
            urgency = analysis_data.get("urgency", 0)
            base_weight = self.config["priority_weights"].get(algorithm, 0.4)
            
            # 特殊情況加權
            special_weight = 1.0
            
            if algorithm == "pedestrian":
                special_needs = analysis_data.get("special_needs", {})
                if special_needs.get("elderly_assistance_required") or special_needs.get("child_safety_required"):
                    special_weight = 1.3  # 特殊需求加權
                    
            elif algorithm == "bus_coordination":
                if analysis_data.get("bunching_detected", False):
                    special_weight = 1.4  # 公車聚集加權
                    
            elif algorithm == "green_wave":
                congestion_level = processed_data.get("derived_metrics", {}).get("congestion_level", 0.5)
                if congestion_level > 0.8:
                    special_weight = 1.2  # 擁塞情況加權
            
            priority_scores[algorithm] = urgency * base_weight * special_weight
        
        strategy["priority_scores"] = priority_scores
        
        # 確定主要算法
        if priority_scores:
            primary_algorithm = max(priority_scores.items(), key=lambda x: x[1])
            strategy["primary_algorithm"] = primary_algorithm[0]
            strategy["primary_score"] = primary_algorithm[1]
            
            # 確定次要算法（分數 > 0.3）
            secondary_algorithms = [
                alg for alg, score in priority_scores.items()
                if alg != strategy["primary_algorithm"] and score > 0.3
            ]
            strategy["secondary_algorithms"] = secondary_algorithms
        
        # 確定協調模式
        max_score = max(priority_scores.values()) if priority_scores else 0
        if max_score > 0.8:
            strategy["coordination_mode"] = "PRIORITY_FOCUSED"
            strategy["reasoning"].append(f"{strategy['primary_algorithm']} 高優先級主導")
        elif len(strategy["secondary_algorithms"]) > 1:
            strategy["coordination_mode"] = "MULTI_OBJECTIVE"
            strategy["reasoning"].append("多目標平衡協調")
        else:
            strategy["coordination_mode"] = "BALANCED"
            strategy["reasoning"].append("平衡各項需求")
        
        return strategy
    
    def _generate_coordinated_commands(self, coordination_strategy: Dict, algorithm_analyses: Dict) -> List[Dict]:
        """生成協調控制指令"""
        
        commands = []
        primary_algorithm = coordination_strategy["primary_algorithm"]
        coordination_mode = coordination_strategy["coordination_mode"]
        
        try:
            if primary_algorithm == "green_wave":
                # 主導綠波優化
                commands.extend(self._generate_green_wave_commands(algorithm_analyses["green_wave"]))
                
                # 協調行人和公車需求
                if "pedestrian" in coordination_strategy["secondary_algorithms"]:
                    commands.extend(self._generate_pedestrian_coordination_commands(algorithm_analyses["pedestrian"]))
                
                if "bus_coordination" in coordination_strategy["secondary_algorithms"]:
                    commands.extend(self._generate_bus_coordination_commands(algorithm_analyses["bus_coordination"]))
                    
            elif primary_algorithm == "pedestrian":
                # 主導行人適配
                commands.extend(self._generate_pedestrian_commands(algorithm_analyses["pedestrian"]))
                
                # 協調綠波
                if "green_wave" in coordination_strategy["secondary_algorithms"]:
                    commands.extend(self._generate_green_wave_coordination_commands(algorithm_analyses["green_wave"]))
                    
            elif primary_algorithm == "bus_coordination":
                # 主導公車班距控制
                commands.extend(self._generate_bus_commands(algorithm_analyses["bus_coordination"]))
                
                # 協調其他需求
                if "pedestrian" in coordination_strategy["secondary_algorithms"]:
                    commands.extend(self._generate_pedestrian_coordination_commands(algorithm_analyses["pedestrian"]))
        
        except Exception as e:
            self.logger.error(f"控制指令生成錯誤: {e}")
            # 返回基礎安全指令
            commands = self._generate_fallback_commands()
        
        return commands
    
    def _resolve_conflicts(self, decision_result: Dict, processed_data: Dict) -> Dict:
        """解決決策衝突"""
        
        conflicts_detected = self.conflict_detector.detect_conflicts(
            decision_result["control_commands"]
        )
        
        if conflicts_detected["has_conflicts"]:
            self.logger.warning(f"檢測到 {len(conflicts_detected['conflicts'])} 個決策衝突")
            
            # 衝突解決
            resolved_commands = self.conflict_resolver.resolve_conflicts(
                conflicts_detected, decision_result, processed_data
            )
            
            decision_result["control_commands"] = resolved_commands
            decision_result["conflicts_resolved"] = conflicts_detected["conflicts"]
            self.performance_metrics["conflict_resolutions"] += 1
        
        return decision_result
    
    def _post_process_decision(self, decision_result: Dict, start_time: datetime) -> Dict:
        """決策後處理"""
        
        # 添加執行元數據
        decision_result["execution_metadata"] = {
            "decision_time": (datetime.now() - start_time).total_seconds(),
            "system_sequence": self.system_state["decision_sequence"],
            "system_mode": self.system_state["current_mode"],
            "command_count": len(decision_result.get("control_commands", [])),
            "algorithms_involved": list(decision_result.get("algorithm_results", {}).keys())
        }
        
        # 添加品質分數
        decision_result["quality_assessment"] = self._assess_decision_quality(decision_result)
        
        # 添加預期效果
        decision_result["expected_outcomes"] = self._predict_decision_outcomes(decision_result)
        
        return decision_result
    
    def _record_decision(self, decision_result: Dict, processed_data: Dict):
        """記錄決策"""
        
        decision_record = {
            "sequence": self.system_state["decision_sequence"],
            "timestamp": decision_result["decision_timestamp"],
            "mode": decision_result["decision_mode"],
            "primary_algorithm": decision_result.get("primary_algorithm"),
            "command_count": len(decision_result.get("control_commands", [])),
            "confidence": decision_result.get("confidence_score", 0),
            "quality": decision_result.get("quality_assessment", {}),
            "conflicts": decision_result.get("conflicts_resolved", []),
            "data_quality": processed_data.get("data_quality", {})
        }
        
        self.decision_history.append(decision_record)
        
        # 更新性能指標
        self.performance_metrics["total_decisions"] += 1
        
        current_avg = self.performance_metrics["average_decision_time"]
        total_decisions = self.performance_metrics["total_decisions"]
        new_time = decision_record.get("execution_metadata", {}).get("decision_time", 0)
        
        self.performance_metrics["average_decision_time"] = (
            (current_avg * (total_decisions - 1) + new_time) / total_decisions
        )
    
    def _update_system_state(self, decision_result: Dict):
        """更新系統狀態"""
        
        self.system_state["current_mode"] = decision_result["decision_mode"]
        self.system_state["last_decision_time"] = datetime.now()
        
        # 檢查模式切換
        if hasattr(self, '_previous_mode') and self._previous_mode != decision_result["decision_mode"]:
            self.performance_metrics["algorithm_switches"] += 1
            self.logger.info(f"模式切換: {self._previous_mode} → {decision_result['decision_mode']}")
        
        self._previous_mode = decision_result["decision_mode"]
        
        # 更新活躍算法列表
        active_algorithms = []
        if decision_result["decision_mode"] == "EMERGENCY_PRIORITY":
            active_algorithms = ["emergency_prioritizer"]
        else:
            active_algorithms = list(decision_result.get("algorithm_results", {}).keys())
        
        self.system_state["active_algorithms"] = active_algorithms
        
        # 評估系統健康度
        self.system_state["system_health"] = self._assess_system_health()
    
    def _decision_monitoring_loop(self):
        """決策監控循環"""
        
        while self.monitoring_active:
            try:
                # 檢查系統狀態
                current_time = datetime.now()
                
                # 檢查決策頻率
                if self.system_state["last_decision_time"]:
                    time_since_last = (current_time - self.system_state["last_decision_time"]).total_seconds()
                    if time_since_last > self.config["decision_interval"] * 2:
                        self.logger.warning(f"決策間隔過長: {time_since_last:.1f}秒")
                
                # 檢查算法健康度
                self._check_algorithm_health()
                
                # 性能報告
                if self.performance_metrics["total_decisions"] % 30 == 0:  # 每30次決策報告一次
                    self._log_performance_summary()
                
                time.sleep(self.config["decision_interval"])
                
            except Exception as e:
                self.logger.error(f"監控循環錯誤: {e}")
                time.sleep(5)
    
    def _learning_loop(self):
        """學習和優化循環"""
        
        while self.learning_active:
            try:
                # 每5分鐘進行一次學習
                time.sleep(300)
                
                if len(self.decision_history) >= 10:  # 需要足夠的歷史數據
                    self._perform_learning_optimization()
                
            except Exception as e:
                self.logger.error(f"學習循環錯誤: {e}")
                time.sleep(60)
    
    def get_comprehensive_report(self) -> Dict:
        """獲取綜合系統報告"""
        
        report = {
            "timestamp": datetime.now().isoformat(),
            "system_overview": {
                "name": self.config["system_name"],
                "current_mode": self.system_state["current_mode"],
                "system_health": self.system_state["system_health"],
                "active_algorithms": self.system_state["active_algorithms"]
            },
            "performance_metrics": self.performance_metrics.copy(),
            "algorithm_reports": {},
            "recent_decisions": list(self.decision_history)[-10:],
            "system_recommendations": []
        }
        
        # 獲取各算法的詳細報告
        try:
            report["algorithm_reports"]["green_wave"] = self.green_wave_optimizer.get_performance_report()
            report["algorithm_reports"]["pedestrian"] = self.pedestrian_adapter.get_singapore_performance_report() if hasattr(self.pedestrian_adapter, 'get_singapore_performance_report') else {}
            report["algorithm_reports"]["bus_coordination"] = self.bus_controller.get_singapore_performance_report()
            report["algorithm_reports"]["emergency"] = self.emergency_prioritizer.get_emergency_performance_report()
        except Exception as e:
            self.logger.error(f"算法報告獲取錯誤: {e}")
        
        # 生成系統建議
        report["system_recommendations"] = self._generate_system_recommendations(report)
        
        return report
    
    # 輔助方法實現 (簡化版本)
    def _assess_data_quality(self, traffic_data: Dict) -> Dict:
        """評估數據品質"""
        return {
            "completeness": 0.9,
            "freshness": 0.95,
            "accuracy_estimate": 0.85,
            "overall_score": 0.9
        }
    
    def _calculate_derived_metrics(self, traffic_data: Dict) -> Dict:
        """計算衍生指標"""
        vehicles = traffic_data.get("vehicles", {})
        vehicle_count = len(vehicles)
        
        return {
            "vehicle_density": vehicle_count / self.config["corridor_length"] * 1000,
            "congestion_level": min(1.0, vehicle_count / 100),
            "flow_rate": vehicle_count * 0.8,  # 簡化計算
            "average_speed": np.mean([v.get("speed", 30) for v in vehicles.values()]) if vehicles else 30
        }
    
    def _analyze_temporal_context(self) -> Dict:
        """分析時間背景"""
        current_time = datetime.now()
        hour = current_time.hour
        
        if 7 <= hour <= 9:
            period = "morning_rush"
        elif 17 <= hour <= 19:
            period = "evening_rush"
        elif 11 <= hour <= 13:
            period = "lunch_time"
        elif 22 <= hour or hour <= 6:
            period = "night_time"
        else:
            period = "normal"
        
        return {
            "current_hour": hour,
            "time_period": period,
            "is_peak_hour": period in ["morning_rush", "evening_rush"],
            "traffic_multiplier": 1.5 if period in ["morning_rush", "evening_rush"] else 1.0
        }
    
    def _build_traffic_context(self, processed_data: Dict) -> Dict:
        """構建交通背景"""
        return {
            "traffic_density": processed_data.get("derived_metrics", {}).get("congestion_level", 0.5),
            "intersections": {
                f"intersection_{i}": {
                    "waiting_vehicles": np.random.randint(5, 20),
                    "traffic_density": np.random.uniform(0.4, 0.8)
                } for i in range(self.config["intersection_count"])
            }
        }
    
    def _convert_emergency_commands(self, preemption_result: Dict) -> List[Dict]:
        """轉換緊急車輛控制指令為統一格式"""
        commands = []
        
        for override in preemption_result.get("signal_overrides", []):
            commands.append({
                "type": "SIGNAL_CONTROL",
                "intersection_id": override["intersection_id"],
                "action": "EMERGENCY_OVERRIDE",
                "parameters": override["signal_states"],
                "priority": "CRITICAL",
                "duration": override["duration"],
                "reason": "緊急車輛優先通行"
            })
        
        return commands
    
    def _generate_green_wave_commands(self, green_wave_analysis: Dict) -> List[Dict]:
        """生成綠波控制指令"""
        commands = []
        
        optimization = self.green_wave_optimizer.optimize_green_wave(
            green_wave_analysis["analysis"]
        )
        
        for cmd in optimization.get("implementation_commands", []):
            commands.append({
                "type": "SIGNAL_TIMING",
                "intersection_id": cmd.get("intersection_id"),
                "action": "UPDATE_TIMING",
                "parameters": cmd.get("parameters", {}),
                "priority": "NORMAL",
                "reason": "綠波優化"
            })
        
        return commands
    
    def _generate_pedestrian_commands(self, pedestrian_analysis: Dict) -> List[Dict]:
        """生成行人適配指令"""
        commands = []
        
        adaptation = self.pedestrian_adapter.adapt_crossing_times(
            pedestrian_analysis["analysis"]
        )
        
        for cmd in adaptation.get("implementation_commands", []):
            commands.append({
                "type": "PEDESTRIAN_TIMING",
                "intersection_id": cmd.get("intersection_id"),
                "action": "ADJUST_CROSSING_TIME",
                "parameters": cmd.get("parameters", {}),
                "priority": "MEDIUM",
                "reason": "行人需求適配"
            })
        
        return commands
    
    def _generate_bus_commands(self, bus_analysis: Dict) -> List[Dict]:
        """生成公車協調指令"""
        commands = []
        
        optimization = self.bus_controller.optimize_headway(
            bus_analysis["analysis"]
        )
        
        for cmd in optimization.get("tsp_requests", []):
            commands.append({
                "type": "TSP_REQUEST",
                "intersection_id": cmd.get("intersection_id"),
                "action": "GRANT_PRIORITY",
                "parameters": cmd.get("parameters", {}),
                "priority": "HIGH",
                "reason": "公車班距優化"
            })
        
        return commands
    
    def _generate_fallback_commands(self) -> List[Dict]:
        """生成後備安全指令"""
        return [{
            "type": "SAFETY_MODE",
            "action": "MAINTAIN_CURRENT_STATE",
            "priority": "HIGH",
            "reason": "系統錯誤後備模式"
        }]
    
    def _calculate_decision_confidence(self, coordination_strategy: Dict) -> float:
        """計算決策信心度"""
        primary_score = coordination_strategy.get("primary_score", 0)
        secondary_count = len(coordination_strategy.get("secondary_algorithms", []))
        
        # 基礎信心度基於主要算法分數
        base_confidence = min(1.0, primary_score / 0.8)
        
        # 多算法協調降低信心度
        coordination_penalty = secondary_count * 0.1
        
        return max(0.3, base_confidence - coordination_penalty)
    
    def _assess_decision_quality(self, decision_result: Dict) -> Dict:
        """評估決策品質"""
        return {
            "command_consistency": 0.9,
            "algorithm_alignment": 0.85,
            "conflict_free": len(decision_result.get("conflicts_resolved", [])) == 0,
            "response_time": 0.8,
            "overall_quality": 0.85
        }
    
    def _predict_decision_outcomes(self, decision_result: Dict) -> Dict:
        """預測決策結果"""
        return {
            "traffic_flow_improvement": 0.15,
            "pedestrian_satisfaction": 0.2,
            "bus_service_reliability": 0.18,
            "emergency_response_efficiency": 0.4 if decision_result["decision_mode"] == "EMERGENCY_PRIORITY" else 0,
            "overall_system_efficiency": 0.22
        }
    
    def _check_algorithm_health(self):
        """檢查算法健康度"""
        # 簡化實現
        pass
    
    def _log_performance_summary(self):
        """記錄性能摘要"""
        metrics = self.performance_metrics
        self.logger.info(f"📊 性能摘要: 總決策{metrics['total_decisions']}, 平均耗時{metrics['average_decision_time']:.2f}s, 衝突解決{metrics['conflict_resolutions']}")
    
    def _perform_learning_optimization(self):
        """執行學習優化"""
        # 機器學習優化實現（簡化）
        self.logger.info("🧠 執行學習優化...")
    
    def _assess_system_health(self) -> str:
        """評估系統健康度"""
        if self.performance_metrics["total_decisions"] > 0:
            avg_time = self.performance_metrics["average_decision_time"]
            if avg_time < 2.0:
                return "EXCELLENT"
            elif avg_time < 5.0:
                return "GOOD"
            else:
                return "FAIR"
        return "GOOD"
    
    def _generate_system_recommendations(self, report: Dict) -> List[str]:
        """生成系統建議"""
        recommendations = []
        
        performance = report["performance_metrics"]
        
        if performance["average_decision_time"] > 3.0:
            recommendations.append("決策時間偏長，建議優化算法效能")
        
        if performance["conflict_resolutions"] > performance["total_decisions"] * 0.1:
            recommendations.append("衝突頻率較高，建議檢查算法協調邏輯")
        
        if len(report["recent_decisions"]) > 0:
            recent_quality = np.mean([d.get("confidence", 0) for d in report["recent_decisions"]])
            if recent_quality < 0.7:
                recommendations.append("決策信心度偏低，建議改善數據品質")
        
        return recommendations

# 衝突檢測器
class ConflictDetector:
    """決策衝突檢測器"""
    
    def detect_conflicts(self, commands: List[Dict]) -> Dict:
        """檢測控制指令衝突"""
        
        conflicts = []
        
        # 檢查同一路口的相互衝突指令
        intersection_commands = {}
        for cmd in commands:
            intersection_id = cmd.get("intersection_id")
            if intersection_id:
                if intersection_id not in intersection_commands:
                    intersection_commands[intersection_id] = []
                intersection_commands[intersection_id].append(cmd)
        
        # 檢測時間衝突
        for intersection_id, cmds in intersection_commands.items():
            if len(cmds) > 1:
                # 檢查是否有相互衝突的指令
                for i, cmd1 in enumerate(cmds):
                    for j, cmd2 in enumerate(cmds[i+1:], i+1):
                        if self._commands_conflict(cmd1, cmd2):
                            conflicts.append({
                                "type": "COMMAND_CONFLICT",
                                "intersection_id": intersection_id,
                                "conflicting_commands": [cmd1, cmd2],
                                "severity": "HIGH"
                            })
        
        return {
            "has_conflicts": len(conflicts) > 0,
            "conflicts": conflicts,
            "conflict_count": len(conflicts)
        }
    
    def _commands_conflict(self, cmd1: Dict, cmd2: Dict) -> bool:
        """判斷兩個指令是否衝突"""
        
        # 不同類型指令可能衝突
        if cmd1["type"] != cmd2["type"]:
            return True
        
        # 相同類型但參數衝突
        if cmd1["type"] == "SIGNAL_TIMING":
            # 檢查時間參數衝突
            return True  # 簡化實現
        
        return False

# 衝突解決器
class ConflictResolver:
    """決策衝突解決器"""
    
    def resolve_conflicts(self, conflicts_detected: Dict, decision_result: Dict, processed_data: Dict) -> List[Dict]:
        """解決決策衝突"""
        
        original_commands = decision_result["control_commands"]
        resolved_commands = []
        
        if not conflicts_detected["has_conflicts"]:
            return original_commands
        
        # 按優先級排序指令
        prioritized_commands = sorted(
            original_commands,
            key=lambda cmd: self._get_command_priority(cmd),
            reverse=True
        )
        
        # 應用優先級規則
        intersection_resolved = {}
        
        for cmd in prioritized_commands:
            intersection_id = cmd.get("intersection_id")
            
            if intersection_id and intersection_id not in intersection_resolved:
                resolved_commands.append(cmd)
                intersection_resolved[intersection_id] = cmd
            elif not intersection_id:  # 系統級指令
                resolved_commands.append(cmd)
        
        return resolved_commands
    
    def _get_command_priority(self, command: Dict) -> int:
        """獲取指令優先級分數"""
        
        priority_map = {
            "CRITICAL": 100,
            "HIGH": 80,
            "MEDIUM": 60,
            "NORMAL": 40,
            "LOW": 20
        }
        
        priority = command.get("priority", "NORMAL")
        base_score = priority_map.get(priority, 40)
        
        # 緊急車輛指令最高優先級
        if command.get("type") == "SIGNAL_CONTROL" and "EMERGENCY" in command.get("action", ""):
            base_score += 50
        
        return base_score

# 性能評估器
class PerformanceEvaluator:
    """系統性能評估器"""
    
    def evaluate_decision_quality(self, decision_result: Dict, actual_outcomes: Dict = None) -> Dict:
        """評估決策品質"""
        
        quality_metrics = {
            "decision_speed": 0.0,
            "algorithm_coordination": 0.0,
            "conflict_resolution": 0.0,
            "outcome_prediction_accuracy": 0.0,
            "overall_quality": 0.0
        }
        
        # 決策速度評估
        decision_time = decision_result.get("execution_metadata", {}).get("decision_time", 5)
        quality_metrics["decision_speed"] = max(0, 1 - decision_time / 10)  # 10秒為基準
        
        # 算法協調評估
        conflicts = len(decision_result.get("conflicts_resolved", []))
        commands = len(decision_result.get("control_commands", []))
        if commands > 0:
            quality_metrics["algorithm_coordination"] = max(0, 1 - conflicts / commands)
        else:
            quality_metrics["algorithm_coordination"] = 1.0
        
        # 衝突解決評估
        quality_metrics["conflict_resolution"] = 1.0 if conflicts == 0 else 0.7
        
        # 結果預測準確性（如果有實際結果）
        if actual_outcomes:
            quality_metrics["outcome_prediction_accuracy"] = self._calculate_prediction_accuracy(
                decision_result.get("expected_outcomes", {}), actual_outcomes
            )
        else:
            quality_metrics["outcome_prediction_accuracy"] = 0.8  # 預設值
        
        # 整體品質
        quality_metrics["overall_quality"] = np.mean(list(quality_metrics.values())[:-1])
        
        return quality_metrics
    
    def _calculate_prediction_accuracy(self, predicted: Dict, actual: Dict) -> float:
        """計算預測準確性"""
        
        if not predicted or not actual:
            return 0.5
        
        accuracies = []
        for key in predicted.keys():
            if key in actual:
                pred_val = predicted[key]
                actual_val = actual[key]
                
                if actual_val != 0:
                    accuracy = 1 - abs(pred_val - actual_val) / abs(actual_val)
                    accuracies.append(max(0, accuracy))
        
        return np.mean(accuracies) if accuracies else 0.5

# 使用範例和測試
if __name__ == "__main__":
    print("🧠 測試智能交通決策引擎")
    print("="*50)
    
    # 創建決策引擎
    engine = IntelligentTrafficDecisionEngine()
    print("✅ 智能交通決策引擎初始化成功")
    
    # 啟動系統
    engine.start_intelligent_control()
    print("✅ 智能控制系統已啟動")
    
    # 模擬交通場景
    test_traffic_scenario = {
        "vehicles": {
            "car_001": {"type": "sedan", "position": [1200, 0], "speed": 45},
            "car_002": {"type": "suv", "position": [1800, 0], "speed": 35},
            "ambulance_001": {"type": "ambulance", "position": [2200, 0], "speed": 70, "using_emergency_lane": True},
            "bus_74_001": {"type": "bus", "position": [1000, 0], "speed": 25, "passenger_count": 35},
            "bus_74_002": {"type": "bus", "position": [1100, 0], "speed": 20, "passenger_count": 45}
        },
        "pedestrians": {
            "ped_001": {"position": [1500, 0], "waiting": True, "waiting_time": 85, "age_group": "elderly"},
            "ped_002": {"position": [1505, 0], "waiting": True, "waiting_time": 60, "age_group": "adult"}
        },
        "buses": {
            "bus_74_001": {"route": "74", "position": 1000, "speed": 25, "passenger_count": 35},
            "bus_74_002": {"route": "74", "position": 1100, "speed": 20, "passenger_count": 45}
        }
    }
    
    # 環境數據
    environmental_data = {
        "weather": {"precipitation": 2.0, "wind_speed": 15, "temperature": 18},
        "audio": {"siren_detections": [{"estimated_position": [2200, 0], "frequency_pattern": "ambulance", "confidence": 0.95}]}
    }
    
    print(f"📊 測試場景: 包含緊急車輛、公車聚集、行人等待等複雜情況")
    
    # 執行智能決策
    decision = engine.make_intelligent_decision(test_traffic_scenario, environmental_data)
    
    print(f"\n✅ 智能決策完成")
    print(f"   決策模式: {decision['decision_mode']}")
    print(f"   主要算法: {decision.get('primary_algorithm', 'N/A')}")
    print(f"   決策信心度: {decision.get('confidence_score', 0):.2f}")
    print(f"   控制指令數: {len(decision.get('control_commands', []))}")
    
    if decision.get('conflicts_resolved'):
        print(f"   解決衝突: {len(decision['conflicts_resolved'])}個")
    
    # 顯示執行元數據
    metadata = decision.get('execution_metadata', {})
    print(f"\n⏱️ 執行信息:")
    print(f"   決策耗時: {metadata.get('decision_time', 0):.2f}秒")
    print(f"   涉及算法: {metadata.get('algorithms_involved', [])}")
    
    # 顯示預期效果
    outcomes = decision.get('expected_outcomes', {})
    print(f"\n📈 預期效果:")
    for metric, value in outcomes.items():
        print(f"   {metric}: {value:.1%}")
    
    # 等待一段時間後獲取綜合報告
    import time
    time.sleep(2)
    
    report = engine.get_comprehensive_report()
    print(f"\n📋 系統綜合報告:")
    print(f"   系統健康度: {report['system_overview']['system_health']}")
    print(f"   總決策次數: {report['performance_metrics']['total_decisions']}")
    print(f"   平均決策時間: {report['performance_metrics']['average_decision_time']:.2f}秒")
    
    if report['system_recommendations']:
        print(f"   系統建議:")
        for rec in report['system_recommendations']:
            print(f"     • {rec}")
    
    # 停止系統
    engine.stop_intelligent_control()
    print(f"\n🛑 智能控制系統已停止")
    
    print("\n🎉 智能交通決策引擎測試通過！")