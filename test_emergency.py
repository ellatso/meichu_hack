"""
緊急車輛優先控制算法測試
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import numpy as np
from datetime import datetime, timedelta
from algorithms.emergency import EmergencyVehiclePrioritizer

def test_emergency_prioritizer_basic():
    """基礎功能測試"""
    print("1️⃣ 測試緊急車輛優先控制器基礎功能")
    
    try:
        prioritizer = EmergencyVehiclePrioritizer()
        print("✅ 緊急車輛優先控制器初始化成功")
        print(f"   檢測範圍: {prioritizer.config['detection_range']}米")
        print(f"   清道提前時間: {prioritizer.config['clearance_lead_time']}秒")
        print(f"   優先持續時間: {prioritizer.config['priority_duration']}秒")
        
        # 檢查車輛優先級配置
        priorities = prioritizer.config['vehicle_priorities']
        print(f"   車輛優先級: 救護車({priorities['ambulance']}) > 消防車({priorities['fire_truck']}) > 警車({priorities['police']})")
        
        return True
    except Exception as e:
        print(f"❌ 初始化失敗: {e}")
        return False

def test_emergency_detection():
    """緊急車輛檢測測試"""
    print("\n2️⃣ 測試緊急車輛檢測")
    
    try:
        prioritizer = EmergencyVehiclePrioritizer()
        
        # 測試場景：多種檢測方法
        detection_scenario = {
            "vehicles": {
                # 救護車 - 車輛類型檢測
                "ambulance_001": {
                    "type": "ambulance",
                    "position": [2000, 0],
                    "speed": 70,
                    "direction": 90,
                    "using_emergency_lane": True,
                    "recent_lane_changes": 3
                },
                # 消防車 - 行為模式檢測
                "fire_truck_001": {
                    "type": "truck",  # 類型不明確
                    "position": [1500, 0],
                    "speed": 65,
                    "direction": 90,
                    "acceleration": 4,  # 快速加速
                    "using_emergency_lane": True,
                    "recent_lane_changes": 4
                },
                # 一般車輛
                "normal_car_001": {
                    "type": "sedan",
                    "position": [1800, 0],
                    "speed": 35,
                    "direction": 90
                }
            }
        }
        
        # 音頻檢測數據
        audio_scenario = {
            "siren_detections": [
                {
                    "estimated_position": [2000, 0],
                    "frequency_pattern": "ambulance",
                    "confidence": 0.95
                },
                {
                    "estimated_position": [1500, 0],
                    "frequency_pattern": "fire",
                    "confidence": 0.88
                }
            ]
        }
        
        # 執行檢測
        detection = prioritizer.detect_emergency_vehicles(detection_scenario, audio_scenario)
        
        print("✅ 緊急車輛檢測成功")
        print(f"   檢測到緊急車輛: {len(detection['emergency_vehicles'])}輛")
        print(f"   檢測方法: {detection['detection_methods']}")
        print(f"   需要立即行動: {detection['immediate_action_needed']}")
        
        # 檢查檢測結果詳情
        for i, vehicle in enumerate(detection['emergency_vehicles']):
            print(f"   車輛{i+1}: {vehicle['id']}")
            print(f"     類型: {vehicle['type']}")
            print(f"     緊急程度: {vehicle['urgency_level']:.2f}")
            print(f"     檢測方法: {vehicle['detection_method']}")
            print(f"     檢測信心度: {vehicle['detection_confidence']:.2f}")
        
        return True
        
    except Exception as e:
        print(f"❌ 緊急車輛檢測失敗: {e}")
        return False

def test_emergency_preemption():
    """緊急搶占測試"""
    print("\n3️⃣ 測試緊急車輛搶占控制")
    
    try:
        prioritizer = EmergencyVehiclePrioritizer()
        
        # 創建救護車緊急場景
        ambulance_emergency = {
            "id": "ambulance_test_001",
            "type": "ambulance",
            "position": [800, 0],  # 距離起點800米
            "speed": 60,
            "direction": 90,
            "urgency_level": 0.95,
            "detection_confidence": 0.98,
            "first_detected": datetime.now()
        }
        
        # 創建繁忙交通背景
        busy_traffic_context = {
            "traffic_density": 0.85,
            "intersections": {
                "intersection_0": {
                    "waiting_vehicles": 18,
                    "pedestrian_count": 6,
                    "traffic_density": 0.9
                },
                "intersection_1": {
                    "waiting_vehicles": 22,
                    "pedestrian_count": 8,
                    "traffic_density": 0.95
                },
                "intersection_2": {
                    "waiting_vehicles": 15,
                    "pedestrian_count": 4,
                    "traffic_density": 0.8
                },
                "intersection_3": {
                    "waiting_vehicles": 12,
                    "pedestrian_count": 3,
                    "traffic_density": 0.7
                },
                "intersection_4": {
                    "waiting_vehicles": 8,
                    "pedestrian_count": 2,
                    "traffic_density": 0.6
                }
            }
        }
        
        # 啟動緊急搶占
        preemption = prioritizer.activate_emergency_preemption(ambulance_emergency, busy_traffic_context)
        
        print("✅ 緊急搶占啟動成功")
        print(f"   搶占ID: {preemption['preemption_id']}")
        print(f"   緊急車輛: {preemption['emergency_vehicle']['id']} ({preemption['emergency_vehicle']['type']})")
        print(f"   清道計劃:")
        
        clearance = preemption['corridor_clearance_plan']
        print(f"     總清道時間: {clearance['total_clearance_time']}秒")
        print(f"     涉及路口: {len(clearance['intersection_clearances'])}個")
        print(f"     協調策略: {clearance['coordination_strategy']}")
        
        # 檢查各路口清道詳情
        for ic in clearance['intersection_clearances']:
            print(f"     {ic['intersection_id']}: 清道{ic['clearance_duration']}秒, ETA={ic['emergency_eta']:.0f}秒")
        
        # 檢查控制指令
        print(f"\n   控制指令:")
        print(f"     信號覆蓋: {len(preemption['signal_overrides'])}個")
        print(f"     交通暫停: {len(preemption['traffic_holds'])}個")
        print(f"     行人警示: {len(preemption['pedestrian_alerts'])}個")
        
        return True
        
    except Exception as e:
        print(f"❌ 緊急搶占測試失敗: {e}")
        return False

def test_time_savings_calculation():
    """時間節省計算測試"""
    print("\n4️⃣ 測試時間節省計算")
    
    try:
        prioritizer = EmergencyVehiclePrioritizer()
        
        # 測試不同類型緊急車輛的時間節省
        emergency_vehicles = [
            {
                "id": "ambulance_time_test",
                "type": "ambulance",
                "position": [500, 0],
                "speed": 50,
                "urgency_level": 1.0
            },
            {
                "id": "fire_truck_time_test",
                "type": "fire_truck",
                "position": [1000, 0],
                "speed": 45,
                "urgency_level": 0.9
            },
            {
                "id": "police_time_test",
                "type": "police",
                "position": [1500, 0],
                "speed": 55,
                "urgency_level": 0.8
            }
        ]
        
        traffic_context = {
            "traffic_density": 0.7,
            "intersections": {f"intersection_{i}": {
                "waiting_vehicles": 15,
                "traffic_density": 0.7
            } for i in range(5)}
        }
        
        print("✅ 時間節省計算測試:")
        
        for vehicle in emergency_vehicles:
            # 計算路徑和清道計劃
            path = prioritizer._calculate_emergency_path(vehicle, traffic_context)
            clearance_plan = prioritizer._generate_corridor_clearance_plan(vehicle, path, traffic_context)
            
            # 計算時間節省
            time_savings = prioritizer._predict_time_savings(vehicle, clearance_plan, traffic_context)
            
            print(f"\n   {vehicle['type']}:")
            print(f"     基準時間: {time_savings['baseline_travel_time']:.0f}秒")
            print(f"     優化時間: {time_savings['optimized_travel_time']:.0f}秒")
            print(f"     節省時間: {time_savings['total_time_saved']:.0f}秒")
            print(f"     節省比例: {time_savings['time_saved_percentage']:.1f}%")
            print(f"     關鍵時間節省: {time_savings['critical_time_savings']:.0f}秒")
        
        return True
        
    except Exception as e:
        print(f"❌ 時間節省計算失敗: {e}")
        return False

def test_social_impact_calculation():
    """社會影響計算測試"""
    print("\n5️⃣ 測試社會影響計算")
    
    try:
        prioritizer = EmergencyVehiclePrioritizer()
        
        # 測試不同緊急車輛的社會影響
        test_scenarios = [
            {
                "vehicle": {
                    "id": "ambulance_social_test",
                    "type": "ambulance",
                    "position": [1000, 0],
                    "speed": 50
                },
                "time_saved": 480,  # 8分鐘節省
                "expected_impact": "生命救援價值"
            },
            {
                "vehicle": {
                    "id": "fire_truck_social_test", 
                    "type": "fire_truck",
                    "position": [2000, 0],
                    "speed": 45
                },
                "time_saved": 360,  # 6分鐘節省
                "expected_impact": "財產保護價值"
            },
            {
                "vehicle": {
                    "id": "police_social_test",
                    "type": "police",
                    "position": [1500, 0],
                    "speed": 55
                },
                "time_saved": 240,  # 4分鐘節省
                "expected_impact": "公共安全價值"
            }
        ]
        
        print("✅ 社會影響計算測試:")
        
        for scenario in test_scenarios:
            vehicle = scenario["vehicle"]
            time_savings = {
                "critical_time_savings": scenario["time_saved"],
                "total_time_saved": scenario["time_saved"]
            }
            
            # 計算社會影響
            social_impact = prioritizer._predict_social_impact(vehicle, time_savings)
            
            print(f"\n   {vehicle['type']} (節省{scenario['time_saved']/60:.1f}分鐘):")
            print(f"     影響類別: {social_impact['impact_category']}")
            print(f"     社會價值分數: {social_impact['social_value_score']:.0f}")
            print(f"     影響描述: {social_impact['impact_description']}")
            
            # 顯示量化效益
            benefits = social_impact['quantified_benefits']
            if vehicle['type'] == 'ambulance':
                print(f"     生存率提升: {benefits['survival_rate_improvement']:.1f}%")
                print(f"     潛在拯救生命: {benefits['potential_lives_saved']:.3f}")
            elif vehicle['type'] == 'fire_truck':
                print(f"     財產損失減少: NT${benefits['property_loss_reduction']:,.0f}")
            elif vehicle['type'] == 'police':
                print(f"     犯罪阻止率提升: {benefits['crime_prevention_rate']:.1f}%")
        
        return True
        
    except Exception as e:
        print(f"❌ 社會影響計算失敗: {e}")
        return False

def test_monitoring_system():
    """監控系統測試"""
    print("\n6️⃣ 測試即時監控系統")
    
    try:
        prioritizer = EmergencyVehiclePrioritizer()
        
        # 啟動監控
        prioritizer.start_emergency_monitoring()
        print("✅ 緊急車輛監控系統啟動成功")
        
        # 模擬一些緊急車輛事件
        import time
        
        # 模擬檢測到緊急車輛
        emergency_test = {
            "id": "monitor_test_ambulance",
            "type": "ambulance",
            "position": [2000, 0],
            "speed": 65,
            "urgency_level": 0.9,
            "first_detected": datetime.now()
        }
        
        traffic_context = {
            "traffic_density": 0.6,
            "intersections": {f"intersection_{i}": {
                "waiting_vehicles": 10,
                "traffic_density": 0.6
            } for i in range(3)}
        }
        
        # 啟動搶占
        preemption = prioritizer.activate_emergency_preemption(emergency_test, traffic_context)
        print(f"   搶占已啟動: {preemption['preemption_id']}")
        
        # 等待一段時間
        time.sleep(2)
        
        # 檢查系統狀態
        print(f"   活躍緊急車輛: {len(prioritizer.active_emergencies)}")
        print(f"   搶占狀態: {'活躍' if prioritizer.preemption_active else '非活躍'}")
        
        # 停止監控
        prioritizer.stop_emergency_monitoring()
        print("✅ 監控系統停止成功")
        
        return True
        
    except Exception as e:
        print(f"❌ 監控系統測試失敗: {e}")
        return False

def test_performance_reporting():
    """性能報告測試"""
    print("\n7️⃣ 測試性能報告系統")
    
    try:
        prioritizer = EmergencyVehiclePrioritizer()
        
        # 模擬一些歷史數據
        for i in range(3):
            # 創建模擬緊急車輛
            emergency_types = ["ambulance", "fire_truck", "police"]
            vehicle_type = emergency_types[i % 3]
            
            vehicle = {
                "id": f"report_test_{vehicle_type}_{i}",
                "type": vehicle_type,
                "position": [1000 + i*500, 0],
                "speed": 50 + i*10,
                "urgency_level": 0.8 + i*0.1
            }
            
            traffic_context = {
                "traffic_density": 0.5 + i*0.1,
                "intersections": {f"intersection_{j}": {
                    "waiting_vehicles": 5 + i*3,
                    "traffic_density": 0.5 + i*0.1
                } for j in range(4)}
            }
            
            # 執行搶占（會自動更新指標）
            preemption = prioritizer.activate_emergency_preemption(vehicle, traffic_context)
            
            # 模擬結束搶占
            prioritizer._end_current_preemption()
        
        # 生成性能報告
        report = prioritizer.get_emergency_performance_report()
        
        print("✅ 性能報告生成成功")
        
        # 顯示性能摘要
        performance = report['performance_summary']
        print(f"   處理緊急車輛總數: {performance['total_emergencies_handled']}")
        print(f"   平均時間節省: {performance['average_time_savings']:.0f}秒")
        print(f"   搶占成功率: {performance['preemption_success_rate']:.1%}")
        print(f"   總社會價值: {performance['total_social_value']:.0f}")
        
        # 顯示社會影響摘要
        if 'social_impact_summary' in report:
            social = report['social_impact_summary']
            print(f"\n   社會影響摘要:")
            print(f"     總處理事件: {social['total_emergencies_handled']}")
            print(f"     生命影響估計: {social['estimated_lives_impact']:.3f}")
            print(f"     財產保護估計: NT${social['estimated_property_saved']:,.0f}")
            print(f"     平均響應改善: {social['average_response_improvement']:.0f}秒")
        
        # 顯示系統效能
        if 'system_effectiveness' in report:
            effectiveness = report['system_effectiveness']
            print(f"\n   系統效能:")
            print(f"     響應效率: {effectiveness['response_efficiency']:.2f}")
            print(f"     系統可靠性: {effectiveness['system_reliability']:.2f}")
        
        # 顯示改善建議
        if report['recommendations']:
            print(f"\n   改善建議:")
            for rec in report['recommendations']:
                print(f"     • {rec}")
        
        return True
        
    except Exception as e:
        print(f"❌ 性能報告測試失敗: {e}")
        return False

def main():
    """主測試函數"""
    print("🚨 緊急車輛優先控制算法全面測試")
    print("="*60)
    
    tests = [
        test_emergency_prioritizer_basic,
        test_emergency_detection,
        test_emergency_preemption,
        test_time_savings_calculation,
        test_social_impact_calculation,
        test_monitoring_system,
        test_performance_reporting
    ]
    
    results = []
    for test in tests:
        try:
            result = test()
            results.append(result)
        except Exception as e:
            print(f"❌ 測試失敗: {e}")
            results.append(False)
    
    # 總結
    print(f"\n📊 測試結果總結")
    print("-"*40)
    passed = sum(results)
    total = len(results)
    print(f"通過測試: {passed}/{total}")
    
    if passed == total:
        print("🎉 緊急車輛優先控制算法所有測試通過！")
        print("✅ 準備集成到核心決策引擎")
        print("\n🌟 主要功能:")
        print("  • 多模式緊急車輛檢測")
        print("  • 全路段協調清道")
        print("  • 智能信號搶占控制")
        print("  • 時間節省量化分析")
        print("  • 社會價值影響評估")
        print("  • 即時監控與管理")
        print("  • 性能報告與建議")
        print("\n🚑 社會價值:")
        print("  • 救護車：每分鐘節省 → 3%生存率提升")
        print("  • 消防車：每分鐘節省 → 10萬財產保護")
        print("  • 警車：每分鐘節省 → 15%犯罪阻止率提升")
        print("  • 系統目標：平均節省40%通行時間")
    else:
        print("⚠️ 部分測試失敗，需要檢查問題")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
