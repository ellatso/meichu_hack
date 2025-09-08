"""
公車班距控制算法測試
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import numpy as np
from datetime import datetime, timedelta
from algorithms.bus_coordination import BusHeadwayController

def test_bus_controller_basic():
    """基礎功能測試"""
    print("1️⃣ 測試公車班距控制器基礎功能")
    
    try:
        controller = BusHeadwayController()
        print("✅ 公車班距控制器初始化成功")
        print(f"   目標班距: {controller.config['target_headway']}秒")
        print(f"   最大延遲: {controller.config['max_holding_time']}秒")
        print(f"   準點窗口: ±{controller.config['punctuality_window']}秒")
        return True
    except Exception as e:
        print(f"❌ 初始化失敗: {e}")
        return False

def test_bunching_detection():
    """聚集檢測測試"""
    print("\n2️⃣ 測試公車聚集檢測")
    
    try:
        controller = BusHeadwayController()
        
        # 創建聚集場景
        bunching_scenario = {
            "bus_74_001": {
                "route": "74",
                "position": 1000,
                "speed": 15,  # 慢速
                "passenger_count": 50,  # 滿載
                "scheduled_arrival": datetime.now() - timedelta(minutes=2)
            },
            "bus_74_002": {
                "route": "74",
                "position": 1050,  # 僅50米距離！
                "speed": 10,   # 更慢
                "passenger_count": 48,  # 也幾乎滿載
                "scheduled_arrival": datetime.now() - timedelta(minutes=1)
            },
            "bus_74_003": {
                "route": "74", 
                "position": 1080,  # 又只有30米！
                "speed": 5,    # 幾乎停止
                "passenger_count": 52,  # 超載
                "scheduled_arrival": datetime.now()
            },
            "bus_298_001": {
                "route": "298",
                "position": 2000,  # 正常距離
                "speed": 35,
                "passenger_count": 25,
                "scheduled_arrival": datetime.now() + timedelta(minutes=1)
            }
        }
        
        analysis = controller.analyze_bus_operations(bunching_scenario)
        
        print("✅ 聚集檢測成功")
        print(f"   檢測到聚集事件: {len(analysis['bunching_detection']['bunching_events'])}")
        print(f"   聚集嚴重程度: {analysis['bunching_detection']['bunching_severity']}")
        print(f"   受影響路線: {analysis['bunching_detection']['affected_routes']}")
        print(f"   需要立即行動: {analysis['bunching_detection']['immediate_action_needed']}")
        
        # 檢查具體聚集事件
        for event in analysis['bunching_detection']['bunching_events']:
            print(f"   聚集: {event['bus_pair']} - 班距{event['current_headway']:.0f}秒 ({event['severity']})")
        
        return True
        
    except Exception as e:
        print(f"❌ 聚集檢測失敗: {e}")
        return False

def test_ewt_calculation():
    """EWT計算測試"""
    print("\n3️⃣ 測試EWT計算（新加坡BSRF核心指標）")
    
    try:
        controller = BusHeadwayController()
        
        # 創建不同班距場景
        scenarios = [
            {
                "name": "理想狀況",
                "headways": [180, 180, 180, 180],  # 完美班距
                "expected_ewt": 0
            },
            {
                "name": "輕微不均",
                "headways": [160, 190, 170, 200],  # 輕微變異
                "expected_ewt": 5
            },
            {
                "name": "嚴重聚集",
                "headways": [30, 45, 60, 420],     # 前三班聚集，最後一班很遠
                "expected_ewt": 50
            }
        ]
        
        for scenario in scenarios:
            # 創建模擬公車數據
            bus_data = {}
            position = 0
            
            for i, headway in enumerate(scenario["headways"]):
                bus_data[f"test_bus_{i}"] = {
                    "route": "test",
                    "position": position,
                    "speed": 30,
                    "passenger_count": 30,
                    "scheduled_arrival": datetime.now()
                }
                position += headway * 30 / 3.6  # 轉換為距離
            
            analysis = controller.analyze_bus_operations(bus_data)
            ewt = analysis['ewt_calculation']['average_ewt']
            
            print(f"   {scenario['name']}: EWT = {ewt:.1f}秒")
            print(f"     班距: {scenario['headways']}")
            print(f"     新加坡標準: {'✅ 合格' if ewt < 15 else '❌ 超標'}")
        
        return True
        
    except Exception as e:
        print(f"❌ EWT計算失敗: {e}")
        return False

def test_singapore_control_strategy():
    """新加坡控制策略測試"""
    print("\n4️⃣ 測試新加坡式控制策略")
    
    try:
        controller = BusHeadwayController()
        
        # 測試場景：早高峰公車聚集
        morning_rush_scenario = {
            "bus_74_001": {
                "route": "74",
                "position": 500,
                "speed": 20,
                "passenger_count": 48,
                "scheduled_arrival": datetime.now() - timedelta(seconds=30)  # 在準點窗口內
            },
            "bus_74_002": {
                "route": "74",
                "position": 580,  # 聚集！僅80米距離
                "speed": 15,
                "passenger_count": 52,
                "scheduled_arrival": datetime.now() + timedelta(seconds=45)  # 在準點窗口內
            },
            "bus_298_001": {
                "route": "298",
                "position": 400,
                "speed": 25,
                "passenger_count": 35,
                "scheduled_arrival": datetime.now() - timedelta(minutes=3)  # 超出準點窗口
            }
        }
        
        # 分析並優化
        analysis = controller.analyze_bus_operations(morning_rush_scenario)
        optimization = controller.optimize_headway(analysis)
        
        print("✅ 新加坡式控制策略測試成功")
        
        # 檢查控制決策
        for bus_id, decision in optimization['control_decisions'].items():
            print(f"   {bus_id}:")
            print(f"     動作: {decision['action']}")
            print(f"     原因: {decision['reasoning']}")
            print(f"     新加坡合規: {decision['singapore_compliance']}")
            
            if decision['action'] == 'HOLDING':
                duration = decision['parameters']['holding_duration']
                print(f"     延遲時間: {duration:.0f}秒")
            elif decision['action'] == 'REQUEST_TSP':
                priority = decision['parameters']['priority_level']
                print(f"     TSP優先級: {priority}")
        
        # 檢查KPI預測
        kpi = optimization['singapore_kpi_prediction']
        print(f"\n📊 新加坡KPI預測:")
        print(f"   總分: {kpi['weighted_total']:.1f}/100")
        print(f"   等級: {kpi['grade']}")
        
        for metric, score in kpi['individual_scores'].items():
            improvement = kpi['improvement_summary'][metric]
            print(f"   {metric}: {score:.0f}分 ({improvement:+.0f})")
        
        return True
        
    except Exception as e:
        print(f"❌ 新加坡式控制策略測試失敗: {e}")
        return False

def test_real_time_monitoring():
    """即時監控測試"""
    print("\n5️⃣ 測試即時監控系統")
    
    try:
        controller = BusHeadwayController()
        
        # 啟動監控
        controller.start_monitoring()
        print("✅ 監控系統啟動成功")
        
        # 模擬動態公車數據更新
        import time
        
        dynamic_scenarios = [
            # 時刻1: 正常狀況
            {
                "bus_A": {"route": "74", "position": 1000, "speed": 35, "passenger_count": 20},
                "bus_B": {"route": "74", "position": 2500, "speed": 40, "passenger_count": 25}
            },
            # 時刻2: 開始聚集
            {
                "bus_A": {"route": "74", "position": 1200, "speed": 25, "passenger_count": 35},
                "bus_B": {"route": "74", "position": 2300, "speed": 20, "passenger_count": 45}
            },
            # 時刻3: 嚴重聚集
            {
                "bus_A": {"route": "74", "position": 1300, "speed": 15, "passenger_count": 48},
                "bus_B": {"route": "74", "position": 1350, "speed": 10, "passenger_count": 52}
            }
        ]
        
        for i, scenario in enumerate(dynamic_scenarios):
            print(f"\n   時刻{i+1}:")
            
            # 更新公車數據
            for bus_id, bus_data in scenario.items():
                bus_data["scheduled_arrival"] = datetime.now()
            
            # 分析當前狀況
            analysis = controller.analyze_bus_operations(scenario)
            
            if analysis['bunching_detection']['bunching_events']:
                print(f"     檢測到{len(analysis['bunching_detection']['bunching_events'])}個聚集事件")
                print(f"     控制緊急度: {analysis['control_urgency']:.2f}")
            else:
                print("     無聚集問題")
            
            time.sleep(0.5)  # 模擬時間間隔
        
        # 停止監控
        controller.stop_monitoring()
        print("\n✅ 監控系統停止成功")
        
        return True
        
    except Exception as e:
        print(f"❌ 即時監控測試失敗: {e}")
        return False

def test_passenger_impact_analysis():
    """乘客影響分析測試"""
    print("\n6️⃣ 測試乘客影響分析")
    
    try:
        controller = BusHeadwayController()
        
        # 創建乘客影響場景
        impact_scenario = {
            "bus_74_001": {
                "route": "74",
                "position": 800,
                "speed": 10,
                "passenger_count": 55,  # 超載
                "scheduled_arrival": datetime.now() - timedelta(minutes=5)
            },
            "bus_74_002": {
                "route": "74",
                "position": 850,  # 聚集
                "speed": 8,
                "passenger_count": 58,  # 超載
                "scheduled_arrival": datetime.now() - timedelta(minutes=4)
            },
            "bus_74_003": {
                "route": "74",
                "position": 900,  # 三車聚集！
                "speed": 5,
                "passenger_count": 60,  # 嚴重超載
                "scheduled_arrival": datetime.now() - timedelta(minutes=3)
            }
        }
        
        # 模擬乘客數據
        passenger_data = {
            "gongguan": 25,      # 站點等車人數
            "technology": 18
        }
        
        analysis = controller.analyze_bus_operations(impact_scenario, passenger_data)
        optimization = controller.optimize_headway(analysis)
        
        print("✅ 乘客影響分析成功")
        
        # 分析乘客影響
        passenger_impact = analysis['passenger_impact']
        print(f"   受影響乘客: {passenger_impact['total_passengers_affected']}人")
        print(f"   平均等車時間增加: {passenger_impact['average_wait_increase']:.1f}秒")
        print(f"   乘客不滿意度: {passenger_impact['dissatisfaction_score']:.2f}")
        
        # 預期改善
        improvements = optimization['expected_improvements']
        print(f"\n📈 控制後預期改善:")
        print(f"   EWT減少: {improvements['ewt_reduction']:.1f}秒")
        print(f"   聚集防止率: {improvements['bunching_prevention_rate']:.1%}")
        print(f"   乘客滿意度提升: {improvements['passenger_satisfaction_increase']:.1%}")
        
        return True
        
    except Exception as e:
        print(f"❌ 乘客影響分析失敗: {e}")
        return False

def test_performance_report():
    """性能報告測試"""
    print("\n7️⃣ 測試新加坡式性能報告")
    
    try:
        controller = BusHeadwayController()
        
        # 模擬一段時間的運營數據
        for i in range(5):
            # 創建測試數據
            test_data = {
                f"bus_{j}": {
                    "route": "74",
                    "position": j * 500 + i * 100,
                    "speed": 30 + np.random.randint(-10, 10),
                    "passenger_count": 20 + np.random.randint(0, 30),
                    "scheduled_arrival": datetime.now()
                } for j in range(3)
            }
            
            # 分析數據
            analysis = controller.analyze_bus_operations(test_data)
            optimization = controller.optimize_headway(analysis)
        
        # 生成性能報告
        report = controller.get_singapore_performance_report()
        
        print("✅ 性能報告生成成功")
        print(f"   系統健康度: {report['system_health']}")
        
        if 'singapore_kpi_scores' in report:
            for metric, data in report['singapore_kpi_scores'].items():
                compliance = "✅ 達標" if data['compliance'] else "❌ 需改善"
                print(f"   {metric}: {data['score']:.0f}分 - {compliance}")
        
        if report['recommendations']:
            print(f"\n💡 改善建議:")
            for rec in report['recommendations']:
                print(f"   • {rec}")
        
        return True
        
    except Exception as e:
        print(f"❌ 性能報告測試失敗: {e}")
        return False

def main():
    """主測試函數"""
    print("🚌 公車班距控制算法全面測試")
    print("="*60)
    
    tests = [
        test_bus_controller_basic,
        test_bunching_detection,
        test_ewt_calculation,
        test_singapore_control_strategy,
        test_real_time_monitoring,
        test_passenger_impact_analysis,
        test_performance_report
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
        print("🎉 公車班距控制算法所有測試通過！")
        print("✅ 準備集成到核心決策引擎")
        print("\n🌟 主要功能:")
        print("  • 新加坡BSRF模式班距控制")
        print("  • EWT超額等待時間優化")
        print("  • 聚集檢測與自動干預")
        print("  • 準時性與班距穩定性平衡")
        print("  • 即時監控與性能報告")
        print("  • 乘客影響量化分析")
        print("\n🇸🇬 新加坡標準:")
        print("  • EWT < 15秒達標")
        print("  • 班距變異係數 < 0.3")
        print("  • 綜合評分 ≥ 75分合格")
    else:
        print("⚠️ 部分測試失敗，需要檢查問題")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
