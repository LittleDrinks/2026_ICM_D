# API Contract: 收入链路

**Date**: 2026-02-01  
**Module**: `src/models/finance.py`  
**Equations**: Eq. 22-25  

---

## compute_saturation

**Purpose**: 计算胜场饱和度 S_{sat}

**Signature**:
```python
def compute_saturation(
    wins: float,
    *,
    K: float = 1.0,
    r: float = 0.15,
    W_0: float = 41.0,
) -> float:
```

**LaTeX Notation**:
$$S_{sat}(Wins_t) = \frac{K}{1 + \exp(-r \cdot (Wins_t - W_0))}$$

**Parameters**:
| Name | Type | Default | Range | Description |
|------|------|---------|-------|-------------|
| `wins` | `float` | required | [0, 82] | 胜场数 |
| `K` | `float` | 1.0 | (0, ∞) | 最大饱和度 |
| `r` | `float` | 0.15 | (0, ∞) | Logistic 斜率 |
| `W_0` | `float` | 41.0 | [0, 82] | 中点胜场数 |

**Returns**:
| Type | Range | Description |
|------|-------|-------------|
| `float` | [0, K] | 饱和度值 |

**Behavior**:
- `wins = W_0` → `S_sat = K/2`
- `wins >> W_0` → `S_sat → K`
- `wins << W_0` → `S_sat → 0`

---

## compute_total_revenue (修复后)

**Purpose**: 计算总收入，使用完整链路

**Signature** (修复后):
```python
def compute_total_revenue(
    state: State,
    decision: Decision,
    wins: float,  # 变为必需参数
    *,
    m_macro: float = 1.0,
    include_extensions: bool = False,
) -> float:
```

**LaTeX Notation** (Eq. 25):
$$Rev_t = M_{macro,t} \cdot S_{sat}(Wins_t) \cdot (TV_t + Gate_t + Merc_t) + R_{star,t}$$

**Parameters**:
| Name | Type | Default | Description |
|------|------|---------|-------------|
| `state` | `State` | required | 当前状态 |
| `decision` | `Decision` | required | 当前决策 |
| `wins` | `float` | required | 胜场数 (用于计算 S_{sat}) |
| `m_macro` | `float` | 1.0 | 宏观乘数 M_{macro,t} |
| `include_extensions` | `bool` | False | 是否包含非论文扩展项 |

**Returns**:
| Type | Unit | Description |
|------|------|-------------|
| `float` | $M/月 | 总收入 |

**Internal Logic** (修复):
```python
# 链路修复：从 wins 计算饱和度
s_sat = compute_saturation(wins)

# 计算基础收入组件
gate = compute_gate_revenue(...)
merch = compute_merch_revenue(...)
tv_monthly = state.market.tv_revenue / 12

# 明星收入（不受 M_macro * S_sat 调制）
r_star = compute_star_revenue(state.roster)

# Eq. 25
base_revenue = tv_monthly + gate + merch
modulated_revenue = m_macro * s_sat * base_revenue
return modulated_revenue + r_star
```

---

## 调用链路

```
                    ┌────────────────────┐
                    │   Engine / Solver  │
                    └─────────┬──────────┘
                              │
                              │ wins = wins_from_strength(ts_adj)
                              ▼
                    ┌────────────────────┐
                    │compute_total_revenue│
                    │   (wins: float)    │
                    └─────────┬──────────┘
                              │
                              │ s_sat = compute_saturation(wins)
                              ▼
                    ┌────────────────────┐
                    │ compute_saturation │
                    │  (Eq. 22)          │
                    └─────────┬──────────┘
                              │
                              ▼
                    ┌────────────────────┐
                    │ Modulated Revenue  │
                    │  (Eq. 25)          │
                    └────────────────────┘
```

---

## Breaking Changes

| Change | Migration |
|--------|-----------|
| `wins` 从可选变为必需 | 所有调用方需显式传入 `wins` |
| `s_sat` 参数移除 | 内部自动计算，无需外部传入 |

---

## Test Cases

### TC-REV-001: 饱和度中点

```python
def test_saturation_midpoint():
    s_sat = compute_saturation(wins=41.0, K=1.0, r=0.15, W_0=41.0)
    assert abs(s_sat - 0.5) < 0.01
```

### TC-REV-002: 收入单调递增

```python
def test_revenue_monotonic():
    revenues = []
    for wins in [40, 50, 60, 70]:
        rev = compute_total_revenue(state, decision, wins)
        revenues.append(rev)
    assert all(revenues[i] < revenues[i+1] for i in range(len(revenues)-1))
```

### TC-REV-003: 链路完整性

```python
def test_revenue_chain_uses_saturation():
    wins1, wins2 = 30, 60
    rev1 = compute_total_revenue(state, decision, wins1)
    rev2 = compute_total_revenue(state, decision, wins2)
    
    # 验证不同胜场产生不同收入
    assert rev1 != rev2
    
    # 验证高胜场=高收入
    assert rev2 > rev1
```
