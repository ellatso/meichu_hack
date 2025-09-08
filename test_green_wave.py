#!/usr/bin/env python3
"""
綠波優化算法測試
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import numpy as np
from algorithms.green_wave import GreenWaveOptimizer


def test_green_wave_basic():
    """基礎功能測試"""
    print("1️⃣ 測試綠波優化器基礎功能")
    try:
        optimizer = GreenWaveOptimizer()
        print("✅ 綠波優化器初始化成功")
        return True
    except Exception as e:
        print(f"❌ 初始化失敗: {e}")
        return False


def test_traffic_analysis():
    """交通分析測試"""
    print("\n2️⃣ 測試交通狀況分析")
    try:
        optimizer = GreenWaveOptimizer()

        # 測試數據
        test_data = {
            "intersections": {
                "intersection_0": {"traffic_light": "red", "waiting_vehicles": 8},
                "intersection_1": {"traffic_light": "green", "waiting_vehicles": 3},
                "intersection_2": {"traffic_light": "red", "waiting_vehicles": 12},
            },
            "vehicles": {
                "car_1": {"position": [500, 0], "speed": 25},
                "car_2": {"position": [1200, 0], "speed": 35},
                "car_3": {"position": [800, 0], "speed": 0},
                "car_4": {"position": [2000, 0], "speed": 45},
            },
        }

        analysis = optimizer.analyze_corridor_traffic(test_data)

        print("✅ 交通分析成功")
        print(f"   優化潛力: {analysis['optimization_potential']:.2f}")
        print(f"   平均速度: {analysis['speed_distribution']['mean_speed']:.1f} km/h")
        print(f"   瓶頸檢測: {analysis['bottleneck_detection']['bottlenecks_detected']}")
        return True

    except Exception as e:
        print(f"❌ 交通分析失敗: {e}")
        return False


def test_green_wave_optimization():
    """綠波優化測試"""
    print("\n3️⃣ 測試綠波優化")
    try:
        optimizer = GreenWaveOptimizer()

        # 模擬擁堵場景
        congested_data = {
            "intersections": {
                f"intersection_{i}": {
                    "traffic_light": "red",
                    "waiting_vehicles": np.random.randint(8, 20),
                }
                for i in range(5)
            },
            "vehicles": {
                f"vehicle_{i}": {
                    "position": [np.random.randint(0, 5000), 0],
                    "speed": np.random.randint(0, 30),
                }
                for i in range(50)
            },
        }

        weather_data = {
            "visibility": 6.0,
            "precipitation": 5.0,
            "temperature": 15.0,
        }

        analysis = optimizer.analyze_corridor_traffic(congested_data)
        result = optimizer.optimize_green_wave(analysis, weather_data)

        print("✅ 綠波優化成功")
        print(f"   調整後目標速度: {result['target_speed']:.1f} km/h")
        print(f"   綠燈時間配置: {len(result['green_times'])} 個路口")
        print(f"   實施指令: {len(result['implementation_commands'])} 條")

        improvement = result["expected_improvement"]
        print("\n📈 預期改善效果:")
        print(f"   行程時間: -{improvement['travel_time_reduction']:.1f}%")
        print(f"   停車次數: -{improvement['stop_frequency_reduction']:.1f}%")
        print(f"   燃油消耗: -{improvement['fuel_saving']:.1f}%")
        return True

    except Exception as e:
        print(f"❌ 綠波優化失敗: {e}")
        return False


def test_weather_adaptation():
    """天氣適應性測試"""
    print("\n4️⃣ 測試天氣適應性")
    try:
        optimizer = GreenWaveOptimizer()

        base_data = {
            "intersections": {f"intersection_{i}": {"waiting_vehicles": 5} for i in range(3)},
            "vehicles": {
                f"vehicle_{i}": {"position": [i * 500, 0], "speed": 40} for i in range(10)
            },
        }

        weather_conditions = [
            {"name": "晴天", "visibility": 15.0, "precipitation": 0.0},
            {"name": "小雨", "visibility": 8.0, "precipitation": 2.0},
            {"name": "大雨", "visibility": 3.0, "precipitation": 10.0},
        ]

        results = []
        for condition in weather_conditions:
            analysis = optimizer.analyze_corridor_traffic(base_data)
            weather_data = {k: v for k, v in condition.items() if k != "name"}
            result = optimizer.optimize_green_wave(analysis, weather_data)
            results.append(
                {
                    "condition": condition["name"],
                    "target_speed": result["target_speed"],
                    "improvement": result["expected_improvement"]["travel_time_reduction"],
                }
            )

        print("✅ 天氣適應性測試成功")
        for r in results:
            print(f"   {r['condition']}: 目標速度 {r['target_speed']:.1f} km/h, 改善 {r['improvement']:.1f}%")
        return True

    except Exception as e:
        print(f"❌ 天氣適應性測試失敗: {e}")
        return False


def main():
    """主測試函數"""
    print("🌊 綠波優化算法全面測試")
    print("=" * 60)

    tests = [
        test_green_wave_basic,
        test_traffic_analysis,
        test_green_wave_optimization,
        test_weather_adaptation,
    ]

    results = []
    for test in tests:
        try:
            results.append(test())
        except Exception as e:
            print(f"❌ 測試失敗: {e}")
            results.append(False)

    print("\n📊 測試結果總結")
    print("-" * 40)
    passed = sum(results)
    total = len(results)
    print(f"通過測試: {passed}/{total}")

    if passed == total:
        print("🎉 綠波優化算法所有測試通過！")
        print("✅ 準備集成到核心決策引擎")
    else:
        print("⚠️ 部分測試失敗，需要檢查問題")

    return passed == total


if __name__ == "__main__":
    success = main()
    raise SystemExit(0 if success else 1)
