# 数据模型：媒体战略优化

## 1. 配置参数 (`src/core/params.py`)

用于整合 T4 研究常量的新类 `MediaParameters`。

```python
@dataclass
class MediaParameters:
    # 流媒体
    base_streaming_rev: float = 15.0  # M$ (基础潜力)
    streaming_elasticity: float = 0.5 # 对投资的敏感度
    streaming_cost_factor: float = 2.0 # 二次成本系数: Cost = factor * r^2
    
    # 赞助
    base_sponsor_rev_per_unit: float = 1.0 # M$ 每赞助单元
    sponsor_cost_per_unit: float = 0.2    # M$ 每单元服务成本
    max_sponsors: int = 20
    
    # 品牌反馈
    brand_media_lift: float = 0.05        # Gamma: r_stream 对 FanBase 的影响
```

## 2. 决策变量 (`src/core/types.py`)

改进现有的 `MerchDecision`（已定义 `r_stream` 和 `n_spon`）。

- `r_stream` (流媒体投资乘数): $\in [0.5, 2.0]$。连续变量。
- `n_spon` (赞助商数量): $\in [0, 20]$。整数变量。

## 3. 财务模型逻辑

### 收入 (`src/models/finance/revenue.py`)

**流媒体收入 ($R_{stream}$)**:
$$ R_{stream,t} = \text{Base} \times (r_{stream})^\alpha \times (1 + \epsilon_{win} \times \text{Wins}) $$
*注意: $\epsilon_{win}$ 很小 (< 0.01) 根据 T4 "低敏感度"的要求。*

**赞助收入 ($R_{spon}$)**:
$$ R_{spon,t} = n_{spon} \times \text{BasePerUnit} \times (1 + \epsilon_{win} \times \text{Wins}) $$

### 成本 (`src/models/finance/cost.py`)

**媒体成本 ($C_{media}$)**:
$$ C_{media,t} = (\text{CostFactor}_{stream} \times (r_{stream})^2) + (\text{Cost}_{unit} \times n_{spon}) $$

## 4. 动力学模型逻辑 (`src/models/dynamics/market.py`)

**FanBase 更新**:
$$ S_{sat, t+1} = \text{Decay}(S_{sat, t}) + \text{PerfImpact}(Wins_t) + \gamma \times (r_{stream, t} - 1.0) $$
*媒体项在 投资 > 1.0 (基线) 时增加提升力。*
