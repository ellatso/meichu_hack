#!/usr/bin/env python3
"""
測試核心決策引擎
"""

import sys
import os

# 把專案根目錄加入路徑，確保可以找到 core 模組
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core.decision_engine import TrafficAIDecisionEngine


def test_decision_engine():
    """測試決策引擎基本功能"""

    print("🧪 測試智慧交通AI決策引擎")
    print("=" * 50)

    # 1. 初始化測試
    print("1️⃣ 初始化決策引擎...")
    try:
        engine = TrafficAIDecisionEngine()
        print("✅ 初始化成功")
    except Exception as e:
        print(f"❌ 初始化失敗: {e}")
        return False

    # 2. 啟動系統測試
    print("\n2️⃣ 啟動系統...")
    try:
        status = engine.start_system()
        print(f"✅ 系統啟動: {status['status']}")
    except Exception as e:
        print(f"❌ 啟動失敗: {e}")
        return False

    # 3. 決策制定測試
    print("\n3️⃣ 測試決策制定...")
    test_data = {
        "intersections": {
            "intersection_1": {"traffic_light": "red", "waiting_vehicles": 8}
        },
        "vehicles": {
            "vehicle_1": {"position": (100, 200), "speed": 25},
            "vehicle_2": {"position": (150, 200), "speed": 0},
        },
        "pedestrians": {
            "ped_1": {"position": (120, 180), "waiting": True}
        },
        "weather": {"condition": "rain", "visibility": 5.0},
    }

    try:
        decision = engine.make_decision(test_data)
        print(f"✅ 決策生成成功")
        print(f"   決策時間: {decision.get('timestamp')}")
        print(f"   優先級: {decision.get('priority_level')}")
    except Exception as e:
        print(f"❌ 決策制定失敗: {e}")
        return False

    # 4. 系統狀態測試
    print("\n4️⃣ 查看系統狀態...")
    try:
        status = engine.get_system_status()
        print(f"✅ 系統運行正常")
        print(f"   決策次數: {status['performance_metrics']['total_decisions']}")
        print(
            f"   平均處理時間: {status['performance_metrics']['average_processing_time']:.3f}秒"
        )
    except Exception as e:
        print(f"❌ 狀態查詢失敗: {e}")
        return False

    print("\n🎉 所有測試通過！核心引擎運行正常")
    return True


if __name__ == "__main__":
    success = test_decision_engine()
    sys.exit(0 if success else 1)
