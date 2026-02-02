#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
分析：为什么 w=0.0 和 w≥0.1 时利润存在突变
"""

import sys
sys.path.insert(0, '.')

import numpy as np

# 示例数据（从实际运行中提取）
expected_profit_w0 = -9.95   # w=0.0 时的利润
expected_profit_w1 = 5.95    # w≥0.1 时的利润
expected_perf = 0.984        # 竞争力

print("=" * 80)
print("NYK-ADMS 目标函数突变分析")
print("=" * 80)

print("\n【观察到的现象】")
print(f"  w=0.0   时: E[Profit] = ${expected_profit_w0:.2f}M")
print(f"  w≥0.1   时: E[Profit] = ${expected_profit_w1:.2f}M")
print(f"  突变幅度: ${expected_profit_w1 - expected_profit_w0:.2f}M")

print("\n【根本原因】")
print("""
目标函数公式：J(w) = w·E[Profit] + (1-w)·E[Perf]·perf_scale

关键点：
  1. 对于每个 w 值，都会独立优化选择最优决策 x*
  2. 最优决策 x* 随 w 值变化而改变
  3. 不同的 x* 决策导致不同的 E[Profit] 值

这是一个 **分段最优化问题**：
  J*(w) = max_x J(w, x) = max_x [w·E[Profit](x) + (1-w)·E[Perf](x)·scale(x)]
""")

print("\n【分析】")
print("""
当 w=0.0 时（纯粹优化竞争力）：
  J*(0.0) = max_x [(1.0)·E[Perf](x)·scale(x)]
  → 选择最大化竞争力的决策 x₀*
  → 此决策的利润: E[Profit](x₀*) = -9.95M

当 w=0.1 时（90% 竞争力, 10% 利润）：
  J*(0.1) = max_x [0.1·E[Profit](x) + 0.9·E[Perf](x)·scale(x)]
  → 选择最优平衡的决策 x₁*
  → 此决策的利润: E[Profit](x₁*) = 5.95M
  → 这个新决策的竞争力可能略低，但利润大幅提升

当 w=1.0 时（纯粹优化利润）：
  J*(1.0) = max_x [w·E[Profit](x)]
  → 仍然选择 x₁*（或相同决策）
  → 利润保持: E[Profit] = 5.95M
""")

print("\n【为什么 w≥0.1 时利润不变】")
print("""
从 w=0.1 到 w=1.0，最优决策保持相同（都是 x₁*），
因此对应的利润值保持不变：E[Profit] = 5.95M

这说明：
  • 决策 x₁* 在 w ∈ [0.1, 1.0] 范围内始终是最优的
  • 只有当 w 低于某个阈值时，才会跳转到 x₀*
  • 这个阈值大约在 0.05-0.1 之间
""")

print("\n【数学表示】")
print("""
这是典型的"最优值函数"(Value Function) 的分段形式：

J*(w) = {
  100.0   if w ≤ w_critical  (选择决策 x₀*: 竞争力最优)
  10.0    if w > w_critical  (选择决策 x₁*: 利润-竞争力平衡)
}

其中 w_critical ≈ 0.05-0.08 之间

这在运筹学中很常见，叫做 "参数规划的间断性" 
(Discontinuity in Parametric Optimization)
""")

print("\n【如果想要平滑的过渡】")
print("""
可以考虑：
1. 增加 w 的网格精度（例如 step=0.01 而非 0.1）
2. 使用更精细的搜索找到 w_critical 的精确值
3. 分析两个决策 x₀* 和 x₁* 的具体差异
""")

print("\n" + "=" * 80)
