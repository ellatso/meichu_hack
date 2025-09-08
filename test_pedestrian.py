#!/usr/bin/env python3
"""
智能行人適配算法測試
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import numpy as np
from datetime import time
from algorithms.pedestrian import PedestrianAdapter


def test_pedestrian_adapter_basic():
    print("1️⃣ 測試行人適配器基礎功能")
    try:
        adapter = PedestrianAdapter()
        print("✅ 行人適配器初始化成功")
        return True
    except Exception as e:
        print(f"❌ 初始化失敗: {e}")
        return False


def test_pedestrian_analysis():
    print("\n2️⃣ 測試行人需求分析")
    try:
        adapter = PedestrianAdapter()
        complex_scenario = {
            "pedestrians": {
                "ped_1": {"position": [50, 0], "waiting": True, "waiting_time": 95, "age_group": "elderly"},
                "ped_2": {"position": [60, 0], "waiting": True, "waiting_time": 45, "age_group": "child"},
                "ped_3": {"position": [55, 0], "waiting": False, "age_group": "adult"},
                "ped_4": {"position": [1050, 0], "waiting": True, "waiting_time": 80, "age_group": "adult"},
                "ped_5": {"position": [1060, 0], "waiting": True, "waiting_time": 70, "age_group": "adult"},
                "ped_6": {"position": [1070, 0], "waiting": True, "waiting_time": 60, "age_group": "adult"},
                "ped_7": {"position": [1080, 0], "waiting": True, "waiting_time": 50, "age_group": "adult"},
                "ped_8": {"position": [1090, 0], "waiting": True, "waiting_time": 40, "age_group": "adult"},
                "ped_9": {"position": [2050, 0], "waiting": True, "waiting_time": 30, "mobility": "wheelchair"},
                "ped_10": {"position": [2060, 0], "waiting": False, "mobility": "walking_aid"},
                "ped_11": {"position": [3050, 0], "waiting": False, "age_group": "adult"},
                "ped_12": {"position": [3060, 0], "waiting": False, "age_group": "adult"},
            }
        }
        analysis = adapter.analyze_pedestrian_demand(complex_scenario)
        print("✅ 行人需求分析成功")
        print(f"   總等待人數: {analysis['overall_demand']['total_waiting_count']}")
        print(f"   長者人數: {analysis['overall_demand']['total_elderly_count']}")
        print(f"   兒童人數: {analysis['overall_demand']['total_children_count']}")
        print(f"   需求等級: {analysis['overall_demand']['demand_level']}")
        print(f"   適配緊急度: {analysis['adaptation_urgency']:.2f}")
        special_needs = analysis["special_needs"]
        print(f"   需要長者協助: {special_needs['elderly_assistance_required']}")
        print(f"   需要兒童安全: {special_needs['child_safety_required']}")
        print(f"   需要無障礙: {special_needs['accessibility_required']}")
        return True
    except Exception as e:
        print(f"❌ 行人需求分析失敗: {e}")
        return False


def test_time_adaptation():
    print("\n3️⃣ 測試時間適配")
    try:
        adapter = PedestrianAdapter()
        high_demand_scenario = {
            "pedestrians": {
                "elderly_1": {"position": [50, 0], "waiting": True, "waiting_time": 120, "age_group": "elderly"},
                "elderly_2": {"position": [60, 0], "waiting": True, "waiting_time": 100, "age_group": "elderly"},
                "elderly_3": {"position": [70, 0], "waiting": True, "waiting_time": 90, "age_group": "elderly"},
                "child_1": {"position": [1050, 0], "waiting": True, "waiting_time": 60, "age_group": "child"},
                "child_2": {"position": [1055, 0], "waiting": True, "waiting_time": 55, "age_group": "child"},
                "wheelchair_1": {"position": [2050, 0], "waiting": True, "waiting_time": 80, "mobility": "wheelchair"},
                "wheelchair_2": {"position": [2055, 0], "waiting": True, "waiting_time": 70, "mobility": "wheelchair"},
                **{
                    f"normal_{i}": {
                        "position": [3000 + i * 5, 0],
                        "waiting": True,
                        "waiting_time": 40 + i * 5,
                        "age_group": "adult",
                    }
                    for i in range(10)
                },
            }
        }
        bad_weather = {"precipitation": 15.0, "wind_speed": 35.0, "temperature": 2.0}
        busy_traffic = {"traffic_density": 0.9, "vehicle_waiting_count": 25}
        analysis = adapter.analyze_pedestrian_demand(high_demand_scenario)
        adaptation = adapter.adapt_crossing_times(analysis, busy_traffic, bad_weather)
        print("✅ 時間適配成功")
        for inter_id, adapt in adaptation["intersection_adaptations"].items():
            if adapt["total_adjustment"] > 0:
                print(f"   {inter_id}: 原始{adapt['original_crossing_time']:.0f}s → 調整{adapt['adjusted_crossing_time']:.0f}s (+{adapt['total_adjustment']:.0f}s) | {adapt['priority_level']} | {adapt['reasoning']}")
        sat = adaptation["satisfaction_prediction"]
        print("\n📈 整體改善:")
        print(f"   滿意度提升估計: {sat['overall_improvement']:.1f}%")
        print(f"   實施指令: {len(adaptation['implementation_commands'])} 條")
        return True
    except Exception as e:
        print(f"❌ 時間適配失敗: {e}")
        return False


def test_time_period_adaptation():
    print("\n4️⃣ 測試時段適應性")
    try:
        adapter = PedestrianAdapter()
        base_scenario = {
            "pedestrians": {
                f"ped_{i}": {"position": [500, 0], "waiting": True, "waiting_time": 45, "age_group": "adult"}
                for i in range(6)
            }
        }
        time_periods = [
            ("早高峰", time(8, 30)),
            ("午餐時間", time(12, 30)),
            ("晚高峰", time(18, 30)),
            ("夜間", time(23, 30)),
            ("正常時段", time(15, 30)),
        ]
        results = []
        for period_name, _test_time in time_periods:
            adapter._analyze_temporal_patterns = lambda t, data: {
                "current_period": period_name.lower().replace("高峰", "_rush").replace("時間", "_time"),
                "patience_factor": 0.7 if "高峰" in period_name else 1.0,
                "pedestrian_demand_multiplier": 1.4 if "高峰" in period_name else 1.0,
                "peak_demand_detected": "高峰" in period_name,
            }
            analysis = adapter.analyze_pedestrian_demand(base_scenario)
            adaptation = adapter.adapt_crossing_times(analysis)
            avg_adj = np.mean([a["total_adjustment"] for a in adaptation["intersection_adaptations"].values()])
            results.append(
                {
                    "period": period_name,
                    "avg_adjustment": float(avg_adj),
                    "satisfaction": adaptation["satisfaction_prediction"]["predicted_satisfaction"],
                }
            )
        print("✅ 時段適應性測試成功")
        for r in results:
            print(f"   {r['period']}: 平均調整 {r['avg_adjustment']:.1f}s, 滿意度 {r['satisfaction']:.2f}")
        return True
    except Exception as e:
        print(f"❌ 時段適應性測試失敗: {e}")
        return False


def test_special_needs_priority():
    print("\n5️⃣ 測試特殊需求優先級")
    try:
        adapter = PedestrianAdapter()
        emergency_scenario = {
            "pedestrians": {
                "elderly_1": {"position": [50, 0], "waiting": True, "waiting_time": 150, "age_group": "elderly"},
                "elderly_2": {"position": [55, 0], "waiting": True, "waiting_time": 140, "age_group": "elderly"},
                "wheelchair_1": {"position": [60, 0], "waiting": True, "waiting_time": 100, "mobility": "wheelchair"},
                "visual_1": {"position": [65, 0], "waiting": True, "waiting_time": 90, "mobility": "visual_impaired"},
                "child_1": {"position": [70, 0], "waiting": True, "waiting_time": 80, "age_group": "child"},
                "child_2": {"position": [75, 0], "waiting": True, "waiting_time": 75, "age_group": "child"},
            }
        }
        analysis = adapter.analyze_pedestrian_demand(emergency_scenario)
        adaptation = adapter.adapt_crossing_times(analysis)
        print("✅ 特殊需求優先級測試成功")
        high_priority_count = sum(1 for a in adaptation["intersection_adaptations"].values() if a["priority_level"] == "HIGH")
        print(f"   高優先級路口: {high_priority_count}")
        print(f"   系統優先級: {adaptation['global_adjustments']['system_wide_priority']}")
        for a in adaptation["intersection_adaptations"].values():
            br = a["adjustment_breakdown"]
            if br["elderly_adjustment"] > 0 or br["mobility_adjustment"] > 0:
                print(f"   {a['intersection_id']}: 長者+{br['elderly_adjustment']:.0f}s, 行動+{br['mobility_adjustment']:.0f}s, 總+{a['total_adjustment']:.0f}s")
        return True
    except Exception as e:
        print(f"❌ 特殊需求優先級測試失敗: {e}")
        return False


def main():
    print("🚶 智能行人適配算法全面測試")
    print("=" * 60)
    tests = [
        test_pedestrian_adapter_basic,
        test_pedestrian_analysis,
        test_time_adaptation,
        test_time_period_adaptation,
        test_special_needs_priority,
    ]
    results = []
    for t in tests:
        try:
            results.append(t())
        except Exception as e:
            print(f"❌ 測試失敗: {e}")
            results.append(False)

    print("\n📊 測試結果總結")
    print("-" * 40)
    passed = sum(results)
    total = len(results)
    print(f"通過測試: {passed}/{total}")
    return passed == total


if __name__ == "__main__":
    ok = main()
    raise SystemExit(0 if ok else 1)
