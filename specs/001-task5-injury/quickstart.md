# Quickstart: Task 5 - Player Injury Impact Analysis

**版本**: 1.0  
**日期**: 2026-02-02

## 场景概述

您是纽约尼克斯队的管理层，刚刚收到通知：核心球员 Jalen Brunson 在训练中轻伤 (delta=0.2)，预计恢复期 1 个月。您需要快速了解这对球队业绩和收入的影响。

## 快速开始

### 1. 安装依赖

```bash
# 激活 conda 环境
conda activate mcm

# 确保在项目根目录
cd solve/src
```

### 2. 运行轻伤分析

```python
from src.modules.injury_analysis import (
    InjuryAnalysisEngine,
    InjuryAnalysisInput,
)
from src.scenarios.injury import InjurySeverity

# 创建分析引擎
engine = InjuryAnalysisEngine()

# 配置输入: Jalen Brunson 轻伤
input_data = InjuryAnalysisInput(
    player_id="jalen_brunson",
    player_name="Jalen Brunson",
    severity=InjurySeverity.LIGHT,  # 轻伤: delta=0.2
    onset_month=0,                   # 当前月
    original_pps=100.0,              # 原始 PPS
    original_pot=80.0,               # 原始潜力
    contribution_weight=0.3,         # 贡献权重 30%
)

# 执行分析
output = engine.analyze(input_data)

# 查看管理层摘要
print(output.executive_summary.to_text())
```

### 3. 示例输出

#### 管理层摘要

```
=== 伤病影响分析: 轻伤场景 ===

受伤球员: Jalen Brunson
恢复期: 1 个月

【收入影响】
预计损失 $3.0M
收入变化: -3.0%
胜率变化: -6.0%

【建议】
  1. 维持当前运营策略，轻伤影响有限
  2. 考虑临时调整票价策略以弥补收入损失

【行动项】
  - 监控恢复进度
```

#### 技术细节

```json
{
  "scenario": {
    "severity": "light",
    "delta": 0.2,
    "phi_PPS": 0.9,
    "phi_Pot": 1.0,
    "recovery_months": 1
  },
  "monthly_revenues": [97.0],
  "monthly_win_probs": [0.47],
  "baseline_comparison": {
    "baseline_revenue": 100.0,
    "injury_revenue": 97.0,
    "revenue_change_pct": -3.0
  }
}
```

## 理解结果

### 关键指标

| 指标 | 含义 |
|------|------|
| `phi_PPS=0.9` | 球员 PPS 保留率 90%，性能下降 10% |
| `phi_Pot=1.0` | 轻伤不影响长期潜力 |
| `recovery_months=1` | 1 个月后完全恢复 |
| `star_revenue_multiplier=1.0` | 轻伤不影响星光收入 |

### 公式映射

1. **PPS 调整** (Eq. pps_inj):
   - `PPS^inj = 0.9 × 100 = 90`

2. **团队实力下降** (Eq. ts_inj):
   - `TS^inj = 100 - 0.3 × 0.1 × 100 = 97`

3. **门票收入下降** (Eq. ticket_rule):
   - 与胜率成比例下降

4. **星光收入不变** (Eq. star_rule):
   - 轻伤场景保持 100%

## 分析所有场景

```python
# 对同一球员分析全部三种场景
results = engine.analyze_all_scenarios(
    player_id="jalen_brunson",
    player_name="Jalen Brunson",
    original_pps=100.0,
    original_pot=80.0,
    contribution_weight=0.3,
)

# 轻伤结果
print("轻伤:", results[InjurySeverity.LIGHT].adjustment_result.revenue_change_pct)

# 中/重伤 (Phase 2+ 实现)
# print("中伤:", results[InjurySeverity.MODERATE])
# print("重伤:", results[InjurySeverity.SEVERE])
```

## 下一步

- 查看 [data-model.md](data-model.md) 了解完整数据模型
- 查看 [contracts/engine_interface.md](contracts/engine_interface.md) 了解 API 详情
- 查看 [spec.md](spec.md) 了解完整功能规格

## 常见问题

**Q: 如何指定未来月份的伤病?**

```python
input_data = InjuryAnalysisInput(
    ...
    onset_month=2,  # 2 个月后发生
)
```

**Q: 如何获取 JSON 格式的技术细节?**

```python
json_output = output.technical_detail.to_json()
```

**Q: 中度/重度伤病场景何时可用?**

Phase 2 将实现完整的中度 (delta=0.5) 和重度 (delta=0.8) 伤病分析。
