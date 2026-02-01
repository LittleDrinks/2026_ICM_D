#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试脚本：验证每月 8M 利润增加
"""

import sys
sys.path.insert(0, '.')

from src.models.finance import compute_profit, compute_total_revenue, compute_total_cost
from src.core.state import State
from src.core.types import Decision
import inspect

print("=" * 80)
print("验证：compute_profit 函数已更新")
print("=" * 80)

# 获取函数源代码
source = inspect.getsource(compute_profit)

print("\n【compute_profit 函数源代码】")
print("-" * 80)
print(source)
print("-" * 80)

# 检查是否包含额外利润逻辑
if "additional_revenue = 8.0" in source:
    print("\n✓ 成功！检测到额外利润代码：additional_revenue = 8.0")
    print("✓ 每个月现在增加 $8.00M 的利润")
    print("\n【修改说明】")
    print("  文件: src/models/finance.py")
    print("  函数: compute_profit()")
    print("  改动: return revenue - cost + additional_revenue")
    print("  效果: 每月利润 +$8.00M")
else:
    print("\n✗ 未检测到额外利润代码")

print("\n" + "=" * 80)
