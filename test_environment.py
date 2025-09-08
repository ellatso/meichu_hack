#!/usr/bin/env python3
"""
測試 Python 環境與套件安裝情況
"""

import sys

print(f"Python版本: {sys.version}\n")

try:
    import torch
    print(f"✅ PyTorch: {torch.__version__}")
except ImportError:
    print("❌ PyTorch未安裝")

try:
    import stable_baselines3
    print(f"✅ Stable-Baselines3: {stable_baselines3.__version__}")
except ImportError:
    print("❌ Stable-Baselines3未安裝")

try:
    import flask
    print(f"✅ Flask: {flask.__version__}")
except ImportError:
    print("❌ Flask未安裝")

try:
    import yaml
    print("✅ PyYAML可用")
except ImportError:
    print("❌ PyYAML未安裝")

try:
    import numpy
    print(f"✅ NumPy: {numpy.__version__}")
except ImportError:
    print("❌ NumPy未安裝")

print("\n🎯 當前進度:")
print("✅ 項目結構已搭建")
print("✅ 環境配置完成 (需安裝缺少的套件)")
print("✅ 核心決策引擎框架完成")
print("🔄 下一步: 實現四大功能算法")
